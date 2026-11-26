"""Build an allowlisted standalone ALES Space and WordPress plugin; never upload."""
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

from core.ales import ales_id
from core.vocabulary import term_variants

ROOT = Path(__file__).resolve().parents[1]
README = '''---
title: ALES Study
emoji: 📚
colorFrom: blue
colorTo: green
sdk: gradio
sdk_version: "6.5.1"
python_version: "3.12"
app_file: launch_ales.py
pinned: false
license: mit
---
# ALES Study

Russian vocabulary study with 119 original dialogues and 474 target entries.
Choose reading or listening, check comprehension, and review weaker words.
Independent practice; not an official DLI/DLPT product or validated score.
Original synthetic materials remain provisional pending instructor review.

Email accounts and progress are stored privately by isaachassel.com, separately
from the adaptive demo. Email codes expire after 30 minutes. This Space requires
ALES_BRIDGE_URL and ALES_BRIDGE_SECRET, configured as runtime secrets.
No generation credentials, local profiles, source course files or raw glossary
imports are included. Paid-plan audio provenance is retained inside the bundle.
'''


def build_package(root=ROOT):
    output = root / 'storage/exports/ales-online'
    output.mkdir(parents=True, exist_ok=True)
    paths = [root / 'ales_app.py']
    for name in ('study_online', 'study_content', 'study_store', 'study_scheduler', 'vocabulary_check',
                 'lesson_study', 'vocabulary', 'ales', 'storage', 'models', 'constants', 'languages'):
        paths.append(root / f'core/{name}.py')
    paths += [root / 'ui/study.py', root / 'ui/vocabulary_check.py',
              root / 'data/study/ales/passages.json', root / 'data/study/ales/audio.json']
    passages = json.loads((root / 'data/study/ales/passages.json').read_text(encoding='utf-8'))['passages']
    records = json.loads((root / 'data/study/ales/audio.json').read_text(encoding='utf-8'))['recordings']
    items = {}
    for p in passages:
        r = records[p['id']]
        path = root / r['path']
        fingerprint = hashlib.sha256(json.dumps([p['turns'], r['model'], r['voice_ids']], ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        if (not path.resolve().is_relative_to((root / 'data/study/audio').resolve())
            or r.get('script_fingerprint') != fingerprint or r.get('commercial_use') is not True
            or r.get('attribution_required') is not False or r.get('model_status') != 'generally_available'
            or hashlib.sha256(path.read_bytes()).hexdigest() != r['sha256']):
            raise ValueError('Invalid audio in online package')
        paths.append(path)
        for t in p['targets']:
            if ales_id(t['term'], t['sense_hints'][0]) != t['word_id'] or t['word_id'] in items:
                raise ValueError('Invalid or duplicate ALES sense')
            items[t['word_id']] = dict(id=t['word_id'], russian=t['term'], english=t['sense_hints'][0],
                variants=term_variants(t['term']), collection='ales',
                sources=[dict(group='ALES glossary', lesson='ALES study', row=len(items)+1)])
    if len(items) != 474 or len(passages) != 119:
        raise ValueError('Incomplete bank')
    generated = {'data/online/ales.json': dict(version=1, items=list(items.values())),
                 'data/online/empty-vocabulary.json': dict(version=1, items=[]),
                 'data/online/empty-contexts.json': [], 'data/online/empty-bank.json': dict(items=[])}
    with zipfile.ZipFile(output / 'ales-app.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(set(paths)):
            if not path.resolve().is_relative_to(root.resolve()) or not path.is_file():
                raise ValueError('Unsafe deployment path')
            archive.write(path, path.relative_to(root).as_posix())
        for name, value in generated.items():
            archive.writestr(name, json.dumps(value, ensure_ascii=False))
    shutil.copyfile(root / 'scripts/launch_ales.py', output / 'launch_ales.py')
    (output / 'requirements.txt').write_text('gradio==6.5.1\npydantic==2.12.5\nhttpx==0.28.1\npython-dotenv==1.2.2\n', encoding='utf-8')
    (output / 'README.md').write_text(README, encoding='utf-8')
    shutil.copyfile(root / 'LICENSE', output / 'LICENSE')
    with zipfile.ZipFile(output / 'ales-study-bridge.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
        archive.write(root / 'wordpress/ales-study-bridge/ales-study-bridge.php', 'ales-study-bridge/ales-study-bridge.php')
    return output


if __name__ == '__main__':
    print(build_package())
