"""Single host configuration. No files in the data directory are publicly served."""
import os
from pathlib import Path
import secrets

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / '.env')
LOCAL = os.getenv('PORTAL_ENV', 'local') == 'local'
if LOCAL and (os.getenv('SPACE_ID') or os.getenv('PORTAL_HOST')):
    raise ImproperlyConfigured('Set PORTAL_ENV=production for hosting.')
DATA = Path(os.getenv('PORTAL_DATA') or ROOT / 'storage/private_content/accounts').resolve()
DATA.mkdir(parents=True, exist_ok=True)
SECRET_KEY = os.getenv('PORTAL_SECRET', '')
if LOCAL and not SECRET_KEY:
    key = DATA / 'local.secret'
    if not key.exists():
        with key.open('x') as f:
            f.write(secrets.token_urlsafe(64))
    SECRET_KEY = key.read_text().strip()
if len(SECRET_KEY) < 50:
    raise ImproperlyConfigured('Set a private, random PORTAL_SECRET of at least 50 characters.')
if not LOCAL and not os.getenv('PORTAL_DATA'):
    raise ImproperlyConfigured('Set PORTAL_DATA to persistent private storage.')
ALLOWED_HOSTS = ['127.0.0.1', 'localhost'] if LOCAL else [os.environ['PORTAL_HOST']]
DEBUG = False
ROOT_URLCONF = 'portal.urls'
INSTALLED_APPS = ['django.contrib.auth', 'django.contrib.contenttypes', 'django.contrib.sessions',
                  'django.contrib.messages', 'portal']
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware', 'portal.security.PrivatePages',
    'django.contrib.sessions.middleware.SessionMiddleware', 'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware', 'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware', 'django.middleware.clickjacking.XFrameOptionsMiddleware',
]
TEMPLATES = [{'BACKEND':'django.template.backends.django.DjangoTemplates','APP_DIRS':True,
              'OPTIONS':{'context_processors':['django.contrib.auth.context_processors.auth',
                                                'django.contrib.messages.context_processors.messages']}}]
DATABASES = {'default':{'ENGINE':'django.db.backends.sqlite3','NAME':DATA/'portal.sqlite3',
                        'OPTIONS':{'timeout':15,'transaction_mode':'IMMEDIATE'}}}
AUTH_USER_MODEL = 'portal.Learner'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
USE_TZ = True
TIME_ZONE = 'UTC'
LOGIN_URL = '/login/'
SESSION_COOKIE_NAME = 'trainer_session'
CSRF_COOKIE_NAME = 'trainer_csrf'
SESSION_COOKIE_AGE = 86400 * 7
SESSION_COOKIE_HTTPONLY = CSRF_COOKIE_HTTPONLY = True
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = SECURE_SSL_REDIRECT = not LOCAL
SECURE_HSTS_SECONDS = 0 if LOCAL else 86400
SECURE_REFERRER_POLICY = 'same-origin'
DATA_UPLOAD_MAX_MEMORY_SIZE = 64000
PASSWORD_HASHERS = ['django.contrib.auth.hashers.Argon2PasswordHasher']
AUTH_PASSWORD_VALIDATORS = [
    {'NAME':'django.contrib.auth.password_validation.MinimumLengthValidator','OPTIONS':{'min_length':12}},
    {'NAME':'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME':'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME':'django.contrib.auth.password_validation.NumericPasswordValidator'}]
SIGN_IN_ONLY = os.getenv('PORTAL_SIGN_IN_ONLY') == '1'
OWNER = os.getenv('PORTAL_OWNER', '') if SIGN_IN_ONLY else ''
FILE_MAIL = LOCAL and not SIGN_IN_ONLY and not os.getenv('PORTAL_SMTP_HOST')
if SIGN_IN_ONLY:
    EMAIL_BACKEND = 'django.core.mail.backends.dummy.EmailBackend'
elif FILE_MAIL:
    EMAIL_BACKEND = 'django.core.mail.backends.filebased.EmailBackend'
    EMAIL_FILE_PATH = DATA / 'outbox'
    EMAIL_FILE_PATH.mkdir(exist_ok=True)
    DEFAULT_FROM_EMAIL = 'practice@localhost'
else:
    EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
    EMAIL_HOST = os.environ['PORTAL_SMTP_HOST']
    EMAIL_PORT = int(os.getenv('PORTAL_SMTP_PORT','587'))
    EMAIL_USE_SSL = EMAIL_PORT == 465
    EMAIL_USE_TLS = not EMAIL_USE_SSL
    EMAIL_HOST_USER = os.environ['PORTAL_SMTP_USER']
    EMAIL_HOST_PASSWORD = os.environ['PORTAL_SMTP_PASSWORD']
    DEFAULT_FROM_EMAIL = os.environ['PORTAL_FROM']
    EMAIL_TIMEOUT = 10

# A hosted personal pilot requires both a closed account list and an explicit owner.
PRIVATE_TRAINING = ((LOCAL and os.getenv('PORTAL_PRIVATE','1') == '1') or
                    (not LOCAL and bool(OWNER) and os.getenv('PORTAL_PRIVATE') == '1'))
VOICE_ID = os.getenv('PORTAL_VOICE','cgSgspJ2msm6clMCkdW9')
VOICE_DAILY = min(3000, max(0, int(os.getenv('PORTAL_VOICE_DAILY', '3000' if LOCAL else '0'))))
VOICE_SPRINT_UNTIL = int(os.getenv('PORTAL_VOICE_SPRINT_UNTIL','0'))
AI_DAILY = min(10, max(0, int(os.getenv('PORTAL_AI_DAILY', '10' if LOCAL else '0'))))
RECORDING_DIR = Path(os.getenv('PORTAL_RECORDINGS') or DATA/'recordings')
ASSESSMENT_THRESHOLD = float(os.getenv('PORTAL_ASSESSMENT_THRESHOLD','0.80'))
if not 0 < ASSESSMENT_THRESHOLD <= 1:
    raise ImproperlyConfigured('Use a threshold from 0 to 1.')
