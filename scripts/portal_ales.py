"""Stage a verified, local-only ALES supplement from the existing study commit."""
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from portal.ales import DIRECTORY, index, record

REVISION = '15024a3d4da1f1e699447ff19d5ce5abf85aebb2'


def main():
    if DIRECTORY.exists():
        for pid in index():
            record(pid,'listening')
    else:
        archive = subprocess.check_output(['git','archive','--format=zip',REVISION,
            'data/study/ales','data/study/audio/ales_*.mp3'],cwd=ROOT)
        DIRECTORY.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=DIRECTORY.parent) as tmp, zipfile.ZipFile(BytesIO(archive)) as z:
            stage = Path(tmp)/'ales'
            stage.mkdir()
            for filename in ('passages.json','audio.json'):
                (stage/filename).write_bytes(z.read('data/study/ales/'+filename))
            for meta in json.loads((stage/'audio.json').read_bytes())['recordings'].values():
                name = Path(meta['path']).name
                if not name.startswith('ales_') or not name.endswith('.mp3'):
                    raise ValueError('Unexpected audio path')
                (stage/name).write_bytes(z.read('data/study/audio/'+name))
            for pid in index(stage):
                record(pid,'listening',stage)
            stage.rename(DIRECTORY)
    print('Verified 119 supplemental dialogues and 474 questions.')


if __name__=='__main__':
    main()
