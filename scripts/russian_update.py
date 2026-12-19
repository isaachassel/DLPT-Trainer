"""Manage the local Russian study catalog. All commands are local-only."""
import argparse
from getpass import getpass
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from core.russian_catalog import install, rollback, SOURCE
from core.demo_hosting import is_hosted_demo


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['import','news','rollback','review','notes'])
    p.add_argument('--notes',type=Path,help='Private JSON export from the offline review page')
    p.add_argument('--source',type=Path)
    p.add_argument('--profile',default='local')
    p.add_argument('--port',type=int,default=7875)
    args = p.parse_args()
    if is_hosted_demo():
        p.error('Local only')
    if args.action=='import':
        print(json.dumps(install(args.source or ROOT/SOURCE),indent=2))
    elif args.action=='news':
        from core import news_sprint
        print(json.dumps(news_sprint.install(args.source or ROOT/news_sprint.SOURCE),indent=2))
    elif args.action=='notes':
        if not args.notes:
            p.error('Provide --notes with the exported JSON path')
        from core.russian_study import import_recommendations
        print(import_recommendations(args.notes,args.profile,source=args.source),'recommendations recorded. No approvals changed.')
    elif args.action=='rollback':
        rollback()
        print('Private catalog disabled. Original content, decisions and history retained.')
    else:
        if not sys.stdin.isatty():
            p.error('Launch from a private terminal.')
        password = getpass('Choose a temporary instructor password (12 or more characters): ')
        if len(password)<12:
            p.error('Password too short.')
        os.environ.update(PYTHON_DOTENV_DISABLED='1',GENERATION_PROVIDER='disabled',
                          GRADIO_ANALYTICS_ENABLED='False')
        from ui.russian_review import build_review
        print('Sign in as instructor with the password just entered.')
        build_review(args.profile).launch(server_name='127.0.0.1',server_port=args.port,
            share=False,auth=('instructor',password),inbrowser=True,blocked_paths=[str(ROOT)],
            show_error=False,ssr_mode=False,footer_links=[])


if __name__=='__main__':
    main()
