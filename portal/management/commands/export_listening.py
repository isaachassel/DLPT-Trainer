import json
from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from portal import integrity, listening_release


class Command(BaseCommand):
    help='Build a new content-only private batch from already approved local practice-1 records.'

    def add_arguments(self,parser):
        parser.add_argument('package',type=Path)
        parser.add_argument('directory',type=Path)

    def handle(self,package,directory,**options):
        try:
            integrity.sync_private()
            data=json.loads(package.read_bytes())
            if data['schema']!='practice-1':
                raise ValueError('Expected practice-1')
            self.stdout.write(listening_release.export_batch(data['items'],directory))
        except (ValueError,KeyError,OSError) as exc:
            raise CommandError(str(exc)) from None
