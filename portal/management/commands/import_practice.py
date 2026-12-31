import json
from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from portal import intake,integrity,weekly_review


class Command(BaseCommand):
    help='Stage one private JSON package. Optional separate offline reviews release validated items.'

    def add_arguments(self,p):
        p.add_argument('path',type=Path)
        p.add_argument('--blind',type=Path)
        p.add_argument('--answers',type=Path)
        p.add_argument('--edits',type=Path)
        weekly=p.add_mutually_exclusive_group()
        weekly.add_argument('--weekly-packet',type=Path,help='New folder for separate no-audio and editorial reviews')
        weekly.add_argument('--weekly-results',type=Path,help='Completed review folder for approved news')

    def handle(self,path,**opts):
        try:
            if not settings.PRIVATE_TRAINING:
                raise ValueError('Private installation required')
            integrity.sync_private()
            data=json.loads(path.read_bytes())
            if data['schema']!='practice-1' or not data['items']:
                raise ValueError('Expected practice-1')
            staged=[intake.stage(r,path.parent) for r in data['items']]
            if opts['blind']:
                with opts['blind'].open('x',encoding='utf8') as f:
                    json.dump([t for v in staged for t in intake.blind_export(v)],f,ensure_ascii=False,indent=2)
            if opts['answers'] or opts['edits']:
                answers,edits=[json.loads(opts[key].read_bytes()) for key in ('answers','edits')]
                for v in staged:
                    intake.approve(v,answers,edits)
            if opts['weekly_packet']:
                weekly_review.packets(staged,opts['weekly_packet'])
            if opts['weekly_results']:
                passed=weekly_review.collect(staged,opts['weekly_results'])
                self.stdout.write(f'{passed} passed weekly review. {len(staged)-passed} practice only.')
            self.stdout.write(f'{len(staged)} staged. {sum(v.active for v in staged)} active.')
        except (AttributeError,ValueError,TypeError,KeyError,IndexError,OSError) as e:
            raise CommandError(str(e)) from None
