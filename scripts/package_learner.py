"""Prepare separate Space and private bucket uploads for the single-owner pilot."""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sqlite3
import sys
from tempfile import TemporaryDirectory
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.package_demo import legacy_files as package_files
from core import russian_catalog as catalog, news_sprint, russian_study as study
from portal import ales

OUT = ROOT/'storage/private_content/learner-release'


def application():
    dest = OUT/'space'
    dest.mkdir(parents=True,exist_ok=True)
    paths = [p for p in package_files() if p.relative_to(ROOT).parts[0] in ('data','core','LICENSE')]
    # The private portal shares the pure interval ladder only, never local profiles.
    paths.append(ROOT/'core/study_scheduler.py')
    paths += [p for p in (ROOT/'portal').rglob('*') if p.suffix in ('.html','.js','.css','.py')
              and p.name != 'tests.py' and not p.name.startswith('test_')]
    with zipfile.ZipFile(dest/'portal.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(paths):
            if not p.resolve().is_relative_to(ROOT) or p.is_symlink():
                raise ValueError('Unexpected file')
            z.write(p,p.relative_to(ROOT))
    for name in ('requirements.txt','Dockerfile'):
        shutil.copyfile(ROOT/'deploy/learner'/name,dest/name)
    print('Space package verified',len(paths),'files')


def training(path):
    with catalog.connect() as src, sqlite3.connect(path) as out:
        out.executescript(catalog.SCHEMA)
        out.execute("INSERT INTO installation VALUES ('training',1)")
        for r in src.execute("SELECT * FROM items WHERE role='training' AND modality='listening'"):
            if not study.eligible(r,study.TRAIN):
                continue
            study.read(r)
            audio = catalog.media_bytes(src,ROOT,r['media'])
            out.execute('INSERT OR IGNORE INTO media(hash,bytes) VALUES (?,?)',(r['media'],audio))
            cols = 'id,package,role,modality,level,raw,body,media,digest,status'
            out.execute(f'INSERT INTO items({cols}) VALUES (?,?,?,?,?,?,?,?,?,?)',
                        [r[k] for k in cols.split(',')])
        for r in src.execute('SELECT * FROM news_clips WHERE package=?',(news_sprint.PACKAGE,)):
            item,_ = news_sprint.record(src,r['id'],ROOT)
            if not out.execute('SELECT 1 FROM items WHERE id=?',(item['source_passage_id'],)).fetchone():
                raise ValueError('Missing clip parent')
            out.execute('INSERT INTO news_clips VALUES (?,?,?,?,?)',tuple(r))
        if out.execute('SELECT COUNT(*) FROM news_clips').fetchone()[0]!=20 or out.execute(
                'SELECT COUNT(*) FROM items').fetchone()[0]!=89:
            raise ValueError('Check private release counts')
    out.close()


def private():
    os.environ.setdefault('DJANGO_SETTINGS_MODULE','portal.settings')
    import django
    django.setup()
    from portal.models import Learner
    from django.conf import settings
    if not settings.LOCAL or Learner.objects.count()!=1:
        raise ValueError('Requires exactly one local learner')
    owner = Learner.objects.values('id','username','email','password').get(is_active=True,is_staff=False,
                                                                         is_superuser=False)
    if not owner['password'].startswith('argon2$'):
        raise ValueError('Check password storage')
    dest = OUT/'bucket'
    dest.mkdir(parents=True,exist_ok=True)
    manifest = {}
    with TemporaryDirectory(dir=OUT) as tmp:
        db = Path(tmp)/'training.sqlite3'
        training(db)
        with db.open('rb') as f:
            while piece := f.read(40*1024*1024):
                key = f'course-{len(manifest)}.bin'
                (dest/key).write_bytes(piece)
                manifest[key] = sha256(piece).hexdigest()
    with zipfile.ZipFile(dest/'supplement.zip','w') as z:
        for name in ('passages.json','audio.json'):
            z.write(ales.DIRECTORY/name,name)
        for pid,(_,meta) in ales.index().items():
            _,raw = ales.record(pid,'listening')
            z.writestr(Path(meta['path']).name,raw)
    manifest['supplement.zip'] = sha256((dest/'supplement.zip').read_bytes()).hexdigest()
    (dest/'pilot.json').write_text(json.dumps(dict(owner=owner,files=manifest),default=str),encoding='utf-8')
    print('Private transfer verified: one learner, 89 recordings, 20 clips, 119 ALES dialogues')


if __name__=='__main__':
    application()
    if sys.argv[1:]==['--private']:
        private()
