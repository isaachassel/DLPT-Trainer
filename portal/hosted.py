"""One owner, one CPU Space replica, one serial WSGI worker.

Use the private bucket for closed files only. SQLite runs on local disk.
Never use an empty database as a fallback for an unreadable snapshot.
"""
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import secrets
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

DATABASES = ('portal.sqlite3','teacher/feedback.sqlite3')
HOST = 'isaachassel-dlpt-trainer.hf.space'


def install(bucket, directory, files):
    directory.mkdir(parents=True,exist_ok=True)
    names = [f'course-{i}.bin' for i in range(4)] + ['supplement.zip']
    if set(files) != set(names):
        raise ValueError('Unexpected course manifest')
    with (directory/'russian-study.sqlite3').open('wb') as db:
        for name in names:
            data = (bucket/name).read_bytes()
            if sha256(data).hexdigest()!=files[name]:
                raise ValueError('Invalid course file')
            if name=='supplement.zip':
                with ZipFile(BytesIO(data)) as archive:
                    if any(Path(n).name!=n or not n.endswith(('.mp3','.json')) for n in archive.namelist()):
                        raise ValueError('Invalid supplement')
                    archive.extractall(directory/'ales-supplement')
            else:
                db.write(data)


class Checkpoints:
    def __init__(self, bucket, work):
        self.files = [bucket/'practice-a.zip', bucket/'practice-b.zip']
        self.work = work
        self.generation = 0
        self.saved = None
        self.failed = False

    def restore(self):
        copies = []
        for path in self.files:
            if path.exists():
                with ZipFile(BytesIO(path.read_bytes())) as z:
                    if z.testzip() is not None:
                        raise ValueError('Invalid checkpoint')
                    copies.append((int(z.read('generation')),path))
        if not copies:
            return secrets.token_urlsafe(64)
        self.generation,path = max(copies)
        self.restored_path=path
        with ZipFile(BytesIO(path.read_bytes())) as z:
            for name in DATABASES:
                if name == DATABASES[0] or name in z.namelist():
                    target = self.work/name
                    target.parent.mkdir(parents=True,exist_ok=True)
                    target.write_bytes(z.read(name))
            return z.read('secret').decode()

    def backup_before_upgrade(self,bucket):
        backup=bucket/'pre-public-test-split-v1.zip'
        if self.generation and not backup.exists():
            original=self.restored_path.read_bytes()
            backup.write_bytes(original)
            if backup.read_bytes()!=original:
                raise IOError('Upgrade backup readback failed')

    def persist_use(self):
        # A paid call must have a durable reservation even on coarse file clocks.
        self.saved = None
        self.checkpoint()

    def checkpoint(self):
        stamp = tuple(p.stat().st_mtime_ns if p.exists() else None
                      for p in (self.work/n for n in DATABASES))
        if stamp == self.saved:
            return
        # All database transactions have returned. There are no other writers.
        buf = BytesIO()
        generation = self.generation+1
        with ZipFile(buf,'w',ZIP_DEFLATED) as z:
            z.writestr('generation',str(generation))
            z.writestr('secret',os.environ['PORTAL_SECRET'])
            for name in DATABASES:
                path = self.work/name
                if name==DATABASES[0] or path.exists():
                    z.write(path,name)
        path = self.files[generation%2]
        path.write_bytes(buf.getvalue())
        if path.read_bytes()!=buf.getvalue():
            raise IOError('Checkpoint readback failed')
        self.saved,self.generation = stamp,generation

    def wrap(self, application):
        def serve(environ, start_response):
            if not self.failed:
                headers = []
                response = application(environ,lambda *args: headers.append(args))
                try:
                    self.checkpoint()
                except Exception:
                    response.close()
                    self.failed = True
                    print('Storage unavailable. Pausing requests until recovery.',flush=True)
                else:
                    start_response(*headers[0])
                    return response
            start_response('503 Service Unavailable',[('Content-Type','text/plain'),('Cache-Control','no-store')])
            return [b'Storage unavailable. Please retry later.']
        return serve


def start(bucket,work):
    from uuid import UUID
    config = json.loads((bucket/'pilot.json').read_bytes())
    owner = config['owner']
    user_id = str(UUID(owner['id']))
    private = Path(__file__).resolve().parents[1]/'storage/private_content'
    install(bucket,private,config['files'])
    store = Checkpoints(bucket,work)
    os.environ.update(PORTAL_ENV='production',PORTAL_HOST=HOST,PORTAL_DATA=str(work),
                      PORTAL_SIGN_IN_ONLY='1',PORTAL_OWNER=user_id,PORTAL_PRIVATE='1',
                      PORTAL_SECRET=store.restore(),PORTAL_RECORDINGS=str(bucket))
    os.environ.setdefault('PORTAL_AI_DAILY','10')
    os.environ.setdefault('PORTAL_VOICE_DAILY','3000')
    # Fixed end to the owner's holiday sprint. Restarts cannot renew the allowance.
    os.environ.setdefault('PORTAL_VOICE_SPRINT_UNTIL','1798916400')
    from .wsgi import application
    from django.conf import settings
    settings.SAVE_PROVIDER_USE = store.persist_use
    from django.core.management import call_command
    from .models import Learner
    from .practice import bank
    from .ales import index
    from core.teacher_preview import load_catalog

    store.backup_before_upgrade(bucket)
    call_command('migrate',interactive=False,verbosity=0)
    if store.generation==0:
        if not owner['password'].startswith('argon2$'):
            raise ValueError('Invalid pilot credentials')
        Learner.objects.create(id=user_id,username=owner['username'],email=owner['email'],
                               password=owner['password'])
    if Learner.objects.count()!=1 or not Learner.objects.filter(
            pk=user_id,is_active=True,is_staff=False,is_superuser=False).exists():
        raise ValueError('Check pilot identity')
    call_command('clearsessions',verbosity=0)
    from .integrity import sync_private
    sync_private()
    from .listening_release import install_pending
    installed = set()
    install_pending(bucket, installed)
    # Recheck the trusted mount from the same serial worker. The checkpoint
    # wrapper saves any new approvals before it returns the refresh response.
    settings.REFRESH_LISTENING = lambda: install_pending(bucket, installed)
    bank()
    index()
    if not load_catalog():
        raise ValueError('Teacher catalog missing')
    store.checkpoint()
    from .drills import capabilities
    print('Drill configuration', capabilities(), flush=True)
    print('Private practice ready. Checkpoint',store.generation,flush=True)
    return store.wrap(application)


if __name__=='__main__':
    from waitress import serve
    with tempfile.TemporaryDirectory() as tmp:
        serve(start(Path('/data'),Path(tmp)),host='0.0.0.0',port=7860,threads=1,
              url_scheme='https',max_request_body_size=65536,expose_tracebacks=False)
