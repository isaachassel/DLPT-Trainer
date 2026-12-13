"""Run the local demo with restricted SLS presets. Optional isolated one-passage QA."""
import argparse
import os
from pathlib import Path
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--port',type=int,default=7873)
    p.add_argument('--open-browser', action='store_true', help='Open the local trainer when ready')
    p.add_argument('--qa-one-passage',action='store_true',help='Temporary test sessions, one original level-2 testlet')
    args=p.parse_args()
    os.environ.update(DLPT_LOCAL_SLS='1',GRADIO_SERVER_NAME='127.0.0.1',
        GRADIO_SERVER_PORT=str(args.port),PYTHON_DOTENV_DISABLED='1',GENERATION_PROVIDER='disabled')
    from app import demo, launch_kwargs
    if not args.qa_one_passage:
        demo.launch(inbrowser=args.open_browser, **launch_kwargs())
        return
    from ui import demo as ui
    from core.preset_bank import PresetBank, ContentPackage, write_package
    from core.private_presets import SLS_MANIFEST
    from core.storage import LocalStorage
    source=PresetBank(ROOT/SLS_MANIFEST,ROOT).load()
    item=min((i for i in source.reviewed_items.values() if i.passage.target_ilr=='2'),key=lambda i:i.audio.duration_seconds)
    with tempfile.TemporaryDirectory(prefix='sls-qa-') as folder:
        root=Path(folder);manifest=root/'bank.json'
        write_package(manifest,ContentPackage(items=[item]))
        ui.cb.PRESET_BANK=PresetBank(manifest,ROOT).load()
        ui.cb.STORAGE=LocalStorage(root/'sessions',root/'history')
        ui.cb.EXPORT_DIR=root/'exports';ui.cb.EXPORT_DIR.mkdir()
        original=ui.start_demo
        def start(*a,**kw):
            # This isolated port is a repeatable technical fixture, not a fresh
            # diagnostic. Real app starts continue to honor exposure history.
            result=original(*a[:3],seen_family_ids=[]);result[0].max_questions_per_skill=3
            return result
        ui.start_demo=start
        app=ui.build_app(qa_banner='Local technical check: one original approved SLS passage. Select Russian / Listening / Level 2. Temporary progress only.')
        opts=launch_kwargs();opts['blocked_paths'].append(str(root))
        app.launch(**opts)


if __name__=='__main__':main()
