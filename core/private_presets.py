"""Opt-in, local-only restricted presets; never a public deployment source."""
import os
from pathlib import Path
from .demo_hosting import is_hosted_demo

PRIVATE_DIR = Path('storage/private_content')
SLS_MANIFEST = PRIVATE_DIR / 'sls/package.json'
SLS_AUDIO = Path('data/assessment/audio/private_sls')


def configured_manifest(root):
    if is_hosted_demo() or os.getenv('DLPT_LOCAL_SLS', '').lower() not in {'1', 'true', 'yes'}:
        return None
    return root / SLS_MANIFEST
