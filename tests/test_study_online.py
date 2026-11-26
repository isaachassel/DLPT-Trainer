import copy
import hashlib
import hmac
import json
import sqlite3
import zipfile

import httpx
import pytest

from core.study_online import OnlineStudyStore, WordPressBridge
from core.study_store import StudyError


class MemoryBridge:
    def __init__(self):
        self.revision, self.raw, self.mail = 0, None, []
        self.fail = False

    def read(self):
        return self.revision, self.raw

    def write(self, revision, raw):
        if self.fail or revision != self.revision:
            raise StudyError('Storage unavailable or revision conflict')
        self.revision += 1
        self.raw = raw

    def send_code(self, email, code, purpose):
        self.mail.append((email, code, purpose))


@pytest.fixture
def online():
    backend = MemoryBridge()
    clock = [1800000000.0]
    store = OnlineStudyStore(backend, clock=lambda: clock[0])
    return store, backend, clock


def register(store, backend, email='learner@example.com'):
    store.register('Learner', 'a strong password', email, 'UTC')
    code = backend.mail[-1][1]
    store.redeem_code(code, 'a strong password', 'a strong password', 'verify')
    return store.login(email, 'a strong password')


def test_fresh_verified_accounts_persist_across_instances(online):
    store, backend, clock = online
    store.register('Learner', 'a strong password', 'Learner@Example.com', 'UTC')
    with pytest.raises(StudyError): store.login('learner@example.com', 'a strong password')
    code = backend.mail[-1][1]
    assert code.encode() not in backend.raw and b'a strong password' not in backend.raw
    store.redeem_code(code, 'a strong password', 'a strong password', 'verify')
    token = store.login('learner@example.com', 'a strong password')
    store.set_new_limit(token, 23)
    other = OnlineStudyStore(backend, clock=lambda: clock[0])
    token2 = other.login('learner@example.com', 'a strong password')
    assert other.profile(token2)['new_limit'] == 23
    assert other.profile(token2)['id'] == store.profile(token)['id']
    assert not other.export(token2)['cards']
    other.update_profile(token2, 'New name', 'America/Los_Angeles')
    assert store.profile(token)['name'] == 'New name'


def test_reset_one_use_expiry_and_session_revocation(online):
    store, backend, clock = online
    token = register(store, backend)
    second = store.login('learner@example.com', 'a strong password')
    store.request_reset('learner@example.com')
    code = backend.mail[-1][1]
    with pytest.raises(StudyError): store.redeem_code(code, 'replacement password', 'replacement password', 'verify')
    store.redeem_code(code, 'replacement password', 'replacement password', 'reset')
    for old in (token, second):
        with pytest.raises(StudyError): store.profile(old)
    with pytest.raises(StudyError): store.login('learner@example.com', 'a strong password')
    assert store.login('learner@example.com', 'replacement password')
    with pytest.raises(StudyError): store.redeem_code(code, 'replacement password', 'replacement password', 'reset')
    store.request_reset('learner@example.com')
    clock[0] += 1801
    with pytest.raises(StudyError): store.redeem_code(backend.mail[-1][1], 'another password', 'another password', 'reset')


def test_generic_reset_rate_limits_and_password_validation(online):
    store, backend, clock = online
    register(store, backend)
    known = store.request_reset('learner@example.com')
    before = len(backend.mail)
    assert store.request_reset('absent@example.com') == known
    assert len(backend.mail) == before
    for _ in range(10):
        with pytest.raises(StudyError): store.login('absent@example.com', 'wrong password')
    with pytest.raises(StudyError, match='Too many'): store.login('absent@example.com', 'wrong password')
    for invalid in ('x\r\nBcc: other@example.com', 'no-at-sign', ''):
        with pytest.raises(StudyError): store.request_reset(invalid)
    with pytest.raises(StudyError): store.register('Name', 'short', 'x@example.com', 'UTC')


def test_unverified_pre_registration_cannot_choose_owners_password(online):
    store, backend, clock = online
    store.register('Someone', 'attacker password', 'owner@example.com', 'UTC')
    store.register('Owner', 'owner chosen password', 'owner@example.com', 'UTC')
    store.redeem_code(backend.mail[-1][1], 'owner final password', 'owner final password', 'verify')
    with pytest.raises(StudyError): store.login('owner@example.com', 'attacker password')
    assert store.login('owner@example.com', 'owner final password')


def test_storage_failure_does_not_report_success_or_overwrite(online):
    store, backend, clock = online
    token = register(store, backend)
    before = backend.raw
    backend.fail = True
    with pytest.raises(StudyError): store.set_new_limit(token, 99)
    assert backend.raw == before
    backend.fail = False
    assert store.profile(token)['new_limit'] == 10


def test_profile_isolation_and_concurrent_revision_conflict(online):
    store, backend, clock = online
    a = register(store, backend)
    b = register(store, backend, 'other@example.com')
    assert store.profile(a)['id'] != store.profile(b)['id']
    with pytest.raises(StudyError):
        with store.connect() as db:
            db.execute('UPDATE profiles SET new_limit=77 WHERE id=?', (store.profile(a)['id'],))
            store.set_new_limit(b, 25)  # independent committed transaction
    assert store.profile(a)['new_limit'] == 10
    assert store.profile(b)['new_limit'] == 25


def test_bridge_hmac_and_safe_errors():
    key = 'a'*64
    def handler(request):
        headers = request.headers
        message = headers['x-ales-time'] + '\n' + headers['x-ales-nonce'] + '\nstate\n' + hashlib.sha256(request.content).hexdigest()
        assert hmac.compare_digest(headers['x-ales-signature'], hmac.new(key.encode(), message.encode(), hashlib.sha256).hexdigest())
        assert key not in str(request.url)
        return httpx.Response(200, json={'revision': 0, 'state': ''})
    bridge = WordPressBridge('https://example.com/wp-json/ales-study/v1', key, httpx.Client(transport=httpx.MockTransport(handler)))
    assert bridge.read() == (0, None)
    bridge.client = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(500, text='SECRET DEBUG VALUE')))
    with pytest.raises(StudyError, match='unavailable') as exc: bridge.read()
    assert 'SECRET DEBUG VALUE' not in str(exc.value)
    with pytest.raises(ValueError): WordPressBridge('http://example.com', key)


def test_package_only_authored_ales_and_ui_build(online, tmp_path, monkeypatch):
    from scripts.package_ales_online import build_package
    import ales_app
    output = build_package()
    with zipfile.ZipFile(output / 'ales-app.zip') as z:
        names = z.namelist()
        assert not any(n.startswith('storage/') or '.env' in n or n.startswith('data/assessment') for n in names)
        assert len([n for n in names if n.endswith('.mp3')]) == 119
        z.extractall(tmp_path)
    monkeypatch.setattr(ales_app, 'ROOT', tmp_path)
    # StudyCatalog resolves verified audio against its module root.
    import core.study_content as content
    monkeypatch.setattr(content, 'ROOT', tmp_path)
    catalog = ales_app.catalog()
    assert len(catalog.words) == 474
    assert len(catalog.eligible('listening', 'ALES glossary')) == 474
    app = ales_app.build_app(store=online[0], content=catalog)
    labels = [c.get('props', {}).get('value') for c in app.config['components']]
    assert 'Complete registration' in labels and 'Reset password' in labels
    assert 'Start ALES assessment' in labels
    assert 'Begin test' not in labels
    assert all(d['api_visibility'] == 'private' for d in app.config['dependencies'])
