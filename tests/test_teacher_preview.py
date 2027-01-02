"""Public draft review must not promote drafts or ship private source archives."""
import hashlib
import json
import shutil
import zipfile

import pytest

from core.preset_bank import ROOT, MANIFEST, read_package
from core.teacher_preview import CATALOG, REVIEW_DIR, SOURCE_PACKS, load_catalog, review_html, select_review
from scripts.prepare_teacher_preview import prepare
from scripts.package_demo import build_package


@pytest.fixture
def catalog():
    prepare()
    return load_catalog()


def test_complete_public_catalog_does_not_change_scored_bank(catalog):
    assert len(catalog) == 24
    assert sum(i.passage.skill == 'reading' for i in catalog.values()) == 12
    assert sum(len(i.questions) for i in catalog.values()) == 71
    assert {i.review.status for i in catalog.values()} == {'draft'}
    active = read_package(MANIFEST).items
    assert len(active) == 66
    assert not set(catalog).intersection(i.id for i in active)
    for name in SOURCE_PACKS:
        expected = 'retired' if name in SOURCE_PACKS[:2] else 'draft'
        assert {i.review.status for i in read_package(ROOT / 'data/content_packs' / name / 'package.json').items} == {expected}


def test_every_review_renders_answers_evidence_and_licensed_audio(catalog):
    for item in catalog.values():
        html, audio, family = select_review(item.id, catalog)
        assert 'Teacher-review draft' in html
        assert 'Evidence' in html and 'Distractor reasoning' in html
        assert item.id in html and family == item.passage.family_id
        for q in item.questions:
            assert f'Answer: {q.correct_key}.' in html
        if item.audio:
            from pathlib import Path
            assert hashlib.sha256(Path(audio).read_bytes()).hexdigest() == item.audio_sha256
            if item.passage.language == 'ru':
                assert 'creativecommons.org/licenses/by/3.0/' in html
                assert 'creativecommons.org/licenses/by-sa/4.0/' in html
            else:
                assert 'creativecommons.org/licenses/by/4.0/' in html
        else:
            assert audio is None
            assert 'Source' in html or 'source' in html


def test_review_escapes_text_and_rejects_unknown_selection(catalog):
    item = next(iter(catalog.values())).model_copy(deep=True)
    item.passage.orientation_en = '<script>alert(1)</script>'
    assert '<script>' not in review_html(item)
    assert '&lt;script&gt;' in review_html(item)
    with pytest.raises(ValueError, match='Choose an available'):
        select_review('../../.env', catalog)


def test_corrupt_audio_prevents_snapshot(tmp_path):
    name = 'chinese-authentic-pilot-01'
    dest = tmp_path / 'data/content_packs' / name
    shutil.copytree(ROOT / 'data/content_packs' / name, dest,
                    ignore=shutil.ignore_patterns('versions', '*.html', '*.md'))
    next((dest / 'audio').glob('*.mp3')).write_bytes(b'bad recording')
    with pytest.raises(ValueError, match='checksum'):
        prepare(tmp_path)
    assert not (tmp_path / CATALOG).exists()


def test_deployment_separates_public_reviews_from_assessment(catalog):
    with zipfile.ZipFile(build_package()) as bundle:
        names = bundle.namelist()
        assert CATALOG.as_posix() not in names
        assert len([n for n in names if n.startswith(f'{REVIEW_DIR.as_posix()}/audio/')]) == 0
        assert not any(n.startswith(('storage/', 'data/content_packs/', '.env')) for n in names)
        bank = json.loads(bundle.read('data/public_test/bank.json'))
        assert len(bank['items']) == 48
        allocated = json.loads(bundle.read('data/specs/public_allocations.json'))
        assert all(i['id'] in allocated for i in bank['items'])
        assert all(i['review']['status'] == 'approved_practice' for i in bank['items'])
        assert all(not i.get('authoring_record') for i in bank['items'])
        credits = bundle.read('SOURCE_CREDITS.html').decode()
        assert credits.count('AI-generated everyday scenario') == 12
        assert credits.count('The voices are synthetic.') == 6
        assert 'Public teacher-review drafts' not in credits and 'Voice of America' in credits and 'creativecommons.org' in credits
