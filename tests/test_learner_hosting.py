from io import BytesIO
from zipfile import BadZipFile

import pytest

from portal.hosted import Checkpoints


def test_latest_snapshot_restores_both_databases_and_skips_unchanged(tmp_path, monkeypatch):
    monkeypatch.setenv('PORTAL_SECRET', 'fixture')
    work = tmp_path / 'live'
    (work / 'teacher').mkdir(parents=True)
    store = Checkpoints(tmp_path, work)
    (work / 'portal.sqlite3').write_bytes(b'first')
    store.checkpoint()
    store.checkpoint()
    assert store.generation == 1
    (work / 'portal.sqlite3').write_bytes(b'second')
    (work / 'teacher/feedback.sqlite3').write_bytes(b'review')
    store.checkpoint()
    restored = Checkpoints(tmp_path, tmp_path / 'restore')
    assert restored.restore() == 'fixture'
    assert restored.generation == 2
    assert (restored.work / 'portal.sqlite3').read_bytes() == b'second'
    assert (restored.work / 'teacher/feedback.sqlite3').read_bytes() == b'review'
    store.files[0].write_bytes(b'incomplete upload')
    with pytest.raises(BadZipFile):
        restored.restore()


def test_failed_save_never_acknowledges_or_processes_another_request(tmp_path, monkeypatch):
    work = tmp_path
    store = Checkpoints(tmp_path, work)
    events = []

    def application(environ, send):
        events.append('request')
        send('200 OK', [])
        return BytesIO(b'ok')

    def fail():
        raise IOError('fixture')

    monkeypatch.setattr(store, 'checkpoint', fail)
    wrapped = store.wrap(application)
    for _ in range(2):
        wrapped({}, lambda status, headers: events.append(status))
    assert events == ['request', '503 Service Unavailable', '503 Service Unavailable']
