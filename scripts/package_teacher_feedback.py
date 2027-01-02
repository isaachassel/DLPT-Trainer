"""Build the WordPress feedback plugin with an exact allowed review inventory."""
import json
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.teacher_feedback import CATEGORIES, RECOMMENDATIONS, descriptor
from core.teacher_preview import load_catalog
from scripts.prepare_teacher_preview import prepare


def build():
    prepare()
    catalog = load_catalog()
    manifest = {'items': {key: descriptor(item) for key, item in catalog.items()},
                'categories': CATEGORIES, 'recommendations': RECOMMENDATIONS}
    output = ROOT / 'storage/exports/deployment/dlpt-teacher-feedback.zip'
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as archive:
        archive.write(ROOT / 'integrations/wordpress/dlpt-teacher-feedback.php',
                      'dlpt-teacher-feedback/dlpt-teacher-feedback.php')
        archive.writestr('dlpt-teacher-feedback/catalog.json', json.dumps(manifest, ensure_ascii=False, indent=2))
    return output


if __name__ == '__main__':
    print(build())
