"""Build the explicitly public review snapshot, never the assessment bank."""
from pathlib import Path
import shutil
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core.preset_bank import ROOT, ContentPackage, read_package, validate_item, local_asset, write_package
from core.teacher_preview import SOURCE_PACKS, REVIEW_DIR


def prepare(root=ROOT):
    destination=root/REVIEW_DIR
    items=[]
    assets=[]
    for name in SOURCE_PACKS:
        source=root/'data/content_packs'/name/'package.json'
        # Small test roots may not have the optional public-review packs.
        if not source.exists():
            continue
        for original in read_package(source).items:
            if original.review.status == 'retired':
                continue
            validate_item(original,source.parent)
            if original.review.status not in ('draft','approved','pending_review','approved_practice','approved_diagnostic','needs_revision') or original.passage.source_type != 'authentic/open-licensed':
                raise ValueError('Only the selected authentic review packs can be published for teachers')
            item=original.model_copy(deep=True)
            if item.audio:
                chinese = name == 'chinese-authentic-pilot-01'
                audio_license = 'CC BY 4.0' if chinese else 'CC BY 3.0'
                caption_license = 'CC BY 4.0' if chinese else 'CC BY-SA 4.0'
                if (item.audio.synthetic_tts or item.audio.source_type != 'authentic/open-licensed' or
                    item.audio.license != audio_license or item.passage.provenance.get('caption_license') != caption_license):
                    raise ValueError('Teacher preview audio requires the separate authentic-source licenses')
                asset=local_asset(source.parent,item.audio.path)
                item.audio.path=f'audio/{item.audio_sha256}.mp3'
                assets.append((asset,destination/item.audio.path))
            items.append(item)
    package=ContentPackage(items=items)
    # All validation completes before materialization. Paths contain no secrets
    # or learner records; the original reviewer status remains untouched.
    for source,dest in assets:
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,dest)
    write_package(destination/'catalog.json',package)
    return [destination/'catalog.json',*[dest for _,dest in assets]]


if __name__=='__main__':
    print(f'Prepared {len(prepare())} public teacher-preview files; no approval or deployment.')
