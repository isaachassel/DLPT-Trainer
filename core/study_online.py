"""Small-cohort online study: durable WordPress snapshots and verified email accounts.

Every transaction reads the latest snapshot and uses a revision-checked write.
No study database or password is written to Space disk. This deliberately favors
correctness over throughput; migrate to a database service before large cohorts.
"""
from contextlib import contextmanager
import base64
import hashlib
import hmac
import json
from pathlib import Path
import re
import secrets
import sqlite3
import threading
import time

import httpx

from .study_store import StudyStore, StudyError
from .study_scheduler import day_key


class WordPressBridge:
    def __init__(self, url, secret, client=None):
        if not url.startswith('https://') or len(secret) < 40:
            raise ValueError('Configure an HTTPS study bridge and a strong shared secret.')
        self.url, self.secret = url.rstrip('/'), secret
        self.client = client or httpx.Client(timeout=30, follow_redirects=False)

    def request(self, route, payload):
        body = json.dumps(payload, separators=(',', ':')).encode()
        stamp, nonce = str(int(time.time())), secrets.token_hex(16)
        message = stamp + '\n' + nonce + '\n' + route + '\n' + hashlib.sha256(body).hexdigest()
        signature = hmac.new(self.secret.encode(), message.encode(), hashlib.sha256).hexdigest()
        try:
            response = self.client.post(self.url + '/' + route, content=body,
                headers={'Content-Type': 'application/json', 'X-ALES-Time': stamp,
                         'X-ALES-Nonce': nonce, 'X-ALES-Signature': signature})
            if response.status_code == 409:
                raise StudyError('Your profile changed in another window. Please retry this action.')
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError):
            raise StudyError('Online storage or email is unavailable. Please retry shortly; no success has been confirmed.') from None

    def read(self):
        result = self.request('state', {})
        raw = base64.b64decode(result['state'], validate=True) if result['state'] else None
        if raw and (len(raw) > 8_000_000 or not raw.startswith(b'SQLite format 3\0')):
            raise StudyError('The saved study database needs administrator attention.')
        return result['revision'], raw

    def write(self, revision, raw):
        if len(raw) > 8_000_000:
            raise StudyError('Study storage is full. Please contact the site owner.')
        self.request('save', {'revision': revision, 'state': base64.b64encode(raw).decode()})

    def send_code(self, email, code, purpose):
        self.request('mail', {'email': email, 'code': code, 'purpose': purpose})


class OnlineStudyStore(StudyStore):
    def __init__(self, bridge, clock=time.time):
        self.bridge, self.clock, self.lock = bridge, clock, threading.RLock()
        # Parent only uses this for mkdir; all connections below are in memory.
        super().__init__(Path('.'), clock)
        with self.connect() as db:
            db.executescript('''
                CREATE TABLE IF NOT EXISTS online_accounts (
                    profile_id TEXT PRIMARY KEY REFERENCES profiles(id), email TEXT UNIQUE NOT NULL,
                    verified INTEGER NOT NULL DEFAULT 0);
                CREATE TABLE IF NOT EXISTS email_codes (
                    digest TEXT PRIMARY KEY, profile_id TEXT NOT NULL, purpose TEXT NOT NULL, expires REAL NOT NULL);
                CREATE TABLE IF NOT EXISTS auth_limits (bucket TEXT PRIMARY KEY, count INTEGER NOT NULL, expires REAL NOT NULL);
            ''')

    @contextmanager
    def connect(self):
        with self.lock:
            revision, raw = self.bridge.read()
            db = sqlite3.connect(':memory:')
            db.row_factory = sqlite3.Row
            try:
                if raw:
                    db.deserialize(raw)
                db.execute('PRAGMA foreign_keys=ON')
                schema = db.execute('PRAGMA schema_version').fetchone()[0]
                yield db
                db.commit()
                if db.total_changes or db.execute('PRAGMA schema_version').fetchone()[0] != schema:
                    self.bridge.write(revision, db.serialize())
            except Exception:
                db.rollback()
                raise
            finally:
                db.close()

    @staticmethod
    def email(value):
        value = (value or '').strip().casefold()
        if len(value) > 254 or not re.fullmatch(r'[a-z0-9.!#$%&\x27*+/=?^_`{|}~-]+@[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?\.[a-z]{2,}', value):
            raise StudyError('Enter a valid email address.')
        return value

    @staticmethod
    def check_password(value):
        if not isinstance(value, str) or not 12 <= len(value) <= 128:
            raise StudyError('Use a password of 12–128 characters.')

    def throttle(self, action, identity, maximum, seconds=900):
        # Persist rate limits independently, including failed attempts.
        key = action + ':' + self.token_hash(identity)
        blocked = False
        with self.connect() as db:
            db.execute('DELETE FROM auth_limits WHERE expires<?', (self.clock(),))
            row = db.execute('SELECT count FROM auth_limits WHERE bucket=?', (key,)).fetchone()
            if row and row['count'] >= maximum:
                blocked = True
            elif row:
                db.execute('UPDATE auth_limits SET count=count+1 WHERE bucket=?', (key,))
            else:
                db.execute('INSERT INTO auth_limits VALUES (?,?,?)', (key, 1, self.clock()+seconds))
        if blocked:
            raise StudyError('Too many attempts. Please wait 15 minutes and try again.')

    def create_profile(self, *args, **kwargs):
        raise StudyError('Use email registration for the online app.')

    def register(self, name, password, email, zone):
        email = self.email(email)
        self.check_password(password)
        name = (name or '').strip()
        if not re.fullmatch(r'[\w .-]{1,40}', name):
            raise StudyError('Use 1–40 letters, numbers, spaces, dots or hyphens for your display name.')
        day_key(self.clock(), zone)
        self.throttle('signup-all', 'global', 20)
        self.throttle('mail', email, 3)
        code, pid = secrets.token_urlsafe(32), secrets.token_hex(16)
        should_send = False
        with self.connect() as db:
            exists = db.execute('SELECT profile_id,verified FROM online_accounts WHERE email=?', (email,)).fetchone()
            if not exists:
                if db.execute('SELECT COUNT(*) FROM online_accounts').fetchone()[0] >= 100:
                    raise StudyError('New registrations are temporarily full. Contact the site owner.')
                salt = secrets.token_hex(16)
                db.execute('INSERT INTO profiles VALUES (?,?,?,?,?,?,?)',
                           (pid, name, pid, salt, self.password_hash(password, salt), zone, 10))
                db.execute('INSERT INTO online_accounts VALUES (?,?,0)', (pid, email))
                should_send = True
            elif not exists['verified']:
                pid = exists['profile_id']
                # Ownership code must NOT activate a password chosen by another registrant.
                # Verification below requires a fresh password from the email owner.
                should_send = True
            if should_send:
                db.execute('DELETE FROM email_codes WHERE profile_id=?', (pid,))
                db.execute('INSERT INTO email_codes VALUES (?,?,?,?)',
                           (self.token_hash(code), pid, 'verify', self.clock()+1800))
        if should_send:
            self.bridge.send_code(email, code, 'verify')
        return 'If registration is available, an email code is on its way. Use Complete registration below. Existing users can sign in or reset their password.'

    def login(self, email, password):
        email = self.email(email)
        self.throttle('login-all', 'global', 120)
        self.throttle('login', email, 10)
        if len(password) > 128:
            raise StudyError('Email or password is incorrect, or email verification is incomplete.')
        with self.connect() as db:
            row = db.execute('SELECT p.* FROM profiles p JOIN online_accounts a ON a.profile_id=p.id WHERE a.email=? AND a.verified=1', (email,)).fetchone()
            salt = row['salt'] if row else '00'*16
            digest = self.password_hash(password, salt)
            if not row or not hmac.compare_digest(digest, row['password_hash']):
                raise StudyError('Email or password is incorrect, or email verification is incomplete.')
            token = secrets.token_urlsafe(32)
            db.execute('DELETE FROM sessions WHERE expires<?', (self.clock(),))
            db.execute('INSERT INTO sessions VALUES (?,?,?)', (self.token_hash(token), row['id'], self.clock()+12*3600))
            return token

    def request_reset(self, email):
        email = self.email(email)
        self.throttle('reset-all', 'global', 20)
        self.throttle('mail', email, 3)
        code = secrets.token_urlsafe(32)
        with self.connect() as db:
            row = db.execute('SELECT profile_id FROM online_accounts WHERE email=? AND verified=1', (email,)).fetchone()
            if row:
                db.execute('DELETE FROM email_codes WHERE profile_id=?', (row['profile_id'],))
                db.execute('INSERT INTO email_codes VALUES (?,?,?,?)',
                           (self.token_hash(code), row['profile_id'], 'reset', self.clock()+1800))
        if row:
            self.bridge.send_code(email, code, 'reset')
        return 'If that verified account exists, a reset code is on its way. Check your inbox and spam folder.'

    def redeem_code(self, code, password, confirmation, purpose):
        self.check_password(password)
        if password != confirmation:
            raise StudyError('The passwords do not match.')
        if purpose not in ('verify', 'reset'):
            raise StudyError('Unknown email action.')
        self.throttle('code-all', 'global', 60)
        digest = self.token_hash((code or '').strip())
        with self.connect() as db:
            row = db.execute('SELECT * FROM email_codes WHERE digest=? AND purpose=? AND expires>?',
                             (digest, purpose, self.clock())).fetchone()
            if not row:
                raise StudyError('That email code is invalid or expired. Request a new one.')
            salt = secrets.token_hex(16)
            db.execute('UPDATE profiles SET salt=?,password_hash=? WHERE id=?',
                       (salt, self.password_hash(password, salt), row['profile_id']))
            db.execute('UPDATE online_accounts SET verified=1 WHERE profile_id=?', (row['profile_id'],))
            db.execute('DELETE FROM email_codes WHERE profile_id=?', (row['profile_id'],))
            db.execute('DELETE FROM sessions WHERE profile_id=?', (row['profile_id'],))
            db.execute("UPDATE attempts SET phase='abandoned' WHERE profile_id=? AND phase IN ('question','revealed')", (row['profile_id'],))
        return 'Your password is saved. Sign in with your email and password.'

    def update_profile(self, token, name, zone):
        name = (name or '').strip()
        if not re.fullmatch(r'[\w .-]{1,40}', name):
            raise StudyError('Use a display name of 1–40 letters, numbers, spaces, dots or hyphens.')
        day_key(self.clock(), zone)
        with self.connect() as db:
            p = self._profile(db, token)
            db.execute('UPDATE profiles SET name=?,zone=? WHERE id=?', (name, zone, p['id']))
        return 'Profile saved. Refresh your study dashboard to see the change.'
