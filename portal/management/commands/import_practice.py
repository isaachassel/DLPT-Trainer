import json
from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from portal import intake,integrity


class Command(BaseCommand):
    help='Stage one private JSON package. Optional separate offline reviews release validated items.'

    def add_arguments(self,p):
        p.add_argument('path',type=Path)
        p.add_argument('--blind',type=Path)
        p.add_argument('--answers',type=Path)
        p.add_argument('--edits',type=Path)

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
            self.stdout.write(f'{len(staged)} staged. {sum(v.active for v in staged)} active.')
        except (AttributeError,ValueError,TypeError,KeyError,IndexError,OSError) as e:
            raise CommandError(str(e)) from None
