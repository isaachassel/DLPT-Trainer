"""Run the local language demo with Russian study, separate from the public bank."""
import argparse
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--port', type=int, default=7873)
    p.add_argument('--open-browser', action='store_true')
    p.add_argument('--profile', default='local', help='Local progress and exposure profile')
    p.add_argument('--enable-drills', action='store_true', help='Allow configured AI for opt-in drills')
    p.add_argument('--pilot', action='store_true', help='Require local sign-in for approved evaluations')
    args = p.parse_args()
    from core.demo_hosting import is_hosted_demo
    from core.russian_catalog import connect
    if is_hosted_demo() or not args.profile.strip():
        p.error('A local profile is required.')
    os.environ.update(DLPT_LOCAL_SLS='1', GRADIO_SERVER_NAME='127.0.0.1',
                      GRADIO_SERVER_PORT=str(args.port), DLPT_STUDY_PROFILE=args.profile,
                      PYTHON_DOTENV_DISABLED='1', GRADIO_ANALYTICS_ENABLED='False')
    from core import news_sprint
    if not news_sprint.available():
        with connect():
            pass
    if args.enable_drills:
        os.environ['DLPT_DRILL_PROVIDER'] = os.getenv('GENERATION_PROVIDER','gemini_then_groq')
    else:
        os.environ.pop('DLPT_DRILL_PROVIDER',None)
    os.environ['GENERATION_PROVIDER']='disabled'
    auth = None
    if args.pilot:
        from getpass import getpass
        if not sys.stdin.isatty():
            p.error('Start a pilot from a private terminal.')
        password = getpass('Choose a temporary learner password (12 or more characters): ')
        if len(password)<12:
            p.error('Password too short.')
        auth = ('learner',password)
        print('Sign in as learner with the password just entered.')
    from app import demo, launch_kwargs
    demo.launch(auth=auth,inbrowser=args.open_browser, **launch_kwargs())


if __name__=='__main__':
    main()
