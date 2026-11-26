"""Extract the ALES-only package. Runtime secrets are never part of this archive."""
import hashlib
import os
from pathlib import Path
import runpy
import sys
import zipfile

if __name__ == '__main__':
    archive = Path(__file__).resolve().with_name('ales-app.zip')
    root = archive.parent / ('_ales_' + hashlib.sha256(archive.read_bytes()).hexdigest()[:16])
    root.mkdir(exist_ok=True)
    with zipfile.ZipFile(archive) as bundle:
        for entry in bundle.infolist():
            if not (root / entry.filename).resolve().is_relative_to(root.resolve()):
                raise ValueError('Unsafe archive path')
        bundle.extractall(root)
    os.environ['PYTHON_DOTENV_DISABLED'] = '1'
    os.chdir(root)
    sys.path.insert(0, str(root))
    runpy.run_path(str(root / 'ales_app.py'), run_name='__main__')
