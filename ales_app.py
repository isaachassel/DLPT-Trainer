"""Separate online ALES app. No adaptive-demo imports, local profiles or API generation."""
import os
from pathlib import Path

os.environ['GRADIO_ANALYTICS_ENABLED'] = 'False'
os.environ['PYTHON_DOTENV_DISABLED'] = '1'

import gradio as gr
from core.study_content import StudyCatalog
from core.study_online import OnlineStudyStore, WordPressBridge
from ui.study import build_study_ui, STUDY_CSS

ROOT = Path(__file__).resolve().parent


def catalog():
    data = ROOT / 'data/online'
    result = StudyCatalog(vocabulary_path=data / 'empty-vocabulary.json',
        contexts_path=data / 'empty-contexts.json', bank_path=data / 'empty-bank.json',
        ales_path=data / 'ales.json', ales_passages_path=ROOT / 'data/study/ales/passages.json')
    if len(result.words) != 474 or any(len(result.checks(s, 'ALES glossary')) != 119 for s in ('reading', 'listening')):
        raise RuntimeError('Incomplete ALES deployment bank.')
    return result


def build_app(store=None, content=None):
    store = store or OnlineStudyStore(WordPressBridge(os.environ['ALES_BRIDGE_URL'], os.environ['ALES_BRIDGE_SECRET']))
    with gr.Blocks(title='ALES Study', analytics_enabled=False, delete_cache=(3600, 3600)) as app:
        build_study_ui(content or catalog(), store, online=True)
    app.queue(default_concurrency_limit=1, max_size=24)
    return app


def launch_kwargs():
    return dict(server_name='0.0.0.0' if os.getenv('SPACE_ID') else '127.0.0.1',
        server_port=int(os.getenv('PORT', '7865')), share=False, ssr_mode=False,
        css=STUDY_CSS, footer_links=[], show_error=False,
        allowed_paths=[str(ROOT / 'data/study/audio')],
        blocked_paths=[str(ROOT / 'storage'), str(ROOT / '.env'), str(ROOT / '.git'),
                       str(ROOT / 'data/online'), str(ROOT / 'data/study/ales')],
        app_kwargs={'docs_url': None, 'redoc_url': None})


if __name__ == '__main__':
    if os.getenv('SPACE_ID'):
        os.environ['PORT'] = '7860'
    build_app().launch(**launch_kwargs())
