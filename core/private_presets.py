"""Opt-in, local-only restricted presets; never a public deployment source."""
import os
from pathlib import Path
from .demo_hosting import is_hosted_demo

PRIVATE_DIR = Path('storage/private_content')
SLS_MANIFEST = PRIVATE_DIR / 'sls/package.json'
SLS_AUDIO = Path('data/assessment/audio/private_sls')


def training_only(passage):
    return (passage.provenance.get('pack_id') == 'ru-sls-langnet-qhrwp4' or
            passage.id.startswith('ru-sls-qhrwp4-'))


def retired_form(state):
    return state.status == 'active' and any(
        pid and pid.startswith('ru-sls-qhrwp4-')
        for pid in [state.current_passage_id, *state.completed_passage_ids,
                    *(r.passage_id for r in state.responses)])


def configured_manifest(root):
    if is_hosted_demo() or os.getenv('DLPT_LOCAL_SLS', '').lower() not in {'1', 'true', 'yes'}:
        return None
    return root / SLS_MANIFEST
