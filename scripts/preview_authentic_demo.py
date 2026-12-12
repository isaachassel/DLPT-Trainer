"""Loopback-only technical QA using temporary approvals, never the real scored bank."""
import argparse
import os
from pathlib import Path
import shutil
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
for key in ('AUTO_PROVISION_DATASET_BANK','SYNC_GENERATED_BANK_ON_STARTUP','SYNC_GENERATED_BANK_ON_WRITE'):
    os.environ[key]='false'
os.environ['GENERATION_PROVIDER']='disabled'
os.environ['PYTHON_DOTENV_DISABLED']='1'
os.environ['GRADIO_ANALYTICS_ENABLED']='False'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port',type=int,default=7876)
    args=parser.parse_args()
    from core.preset_bank import read_package,write_package,PresetBank,Review,local_asset
    from core.storage import LocalStorage
    from ui import demo
    source=ROOT/'data/content_packs/ru-authentic-revision-2026-12-04'
    with tempfile.TemporaryDirectory(prefix='authentic-qa-') as directory:
        root=Path(directory);package=read_package(source/'package.json')
        for item in package.items:
            item.review=Review(status='approved_diagnostic',reviewer='TECHNICAL TEST FIXTURE ONLY',
                reviewed_at='2026-12-12',notes='Temporary local test fixture. NOT teacher approval.',
                reuse_attested=True,measurement_attested=True)
            item.passage.provenance['diagnostic_eligible']='true'
            if item.audio:
                original=local_asset(source,item.audio.path)
                item.audio.path='audio/'+item.audio_sha256+'.mp3'
                dest=root/item.audio.path;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(original,dest)
        write_package(root/'bank.json',package)
        demo.cb.PRESET_BANK=PresetBank(root/'bank.json',root).load()
        demo.cb.STORAGE=LocalStorage(root/'sessions',root/'history')
        demo.cb.EXPORT_DIR=root/'exports';demo.cb.EXPORT_DIR.mkdir()
        original_start=demo.start_demo
        def start(*a,**kw):
            result=original_start(*a,**kw)
            result[0].max_questions_per_skill=3
            return result
        demo.start_demo=start
        banner='**TECHNICAL QA ONLY — draft passages, one complete passage per test. Choose Russian and starting level 2. These temporary fixtures do not approve content or publish changes.**'
        app=demo.build_app(qa_banner=banner)
        app.launch(server_name='127.0.0.1',server_port=args.port,css=demo.CUSTOM_CSS,
            allowed_paths=[str(root/'audio'),str(ROOT/'data/teacher_preview/audio')],
            blocked_paths=[str(root/'bank.json'),str(root/'sessions'),str(root/'history'),str(root/'exports'),
                str(ROOT/'data/content_packs'),str(ROOT/'.env'),str(ROOT/'.git')],ssr_mode=False,footer_links=[])


if __name__=='__main__':main()
