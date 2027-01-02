import copy
import json
from pathlib import Path
import time

from bs4 import BeautifulSoup
import pytest

from core.adaptive import initialize_ability
from core.item_bank import ItemBank
from core.models import SessionState
from core.preset_bank import ROOT, ContentPackage, PresetBank, Review, read_package, write_package
from core.session import activate_bundle, select_next_bundle
from core.teacher_preview import review_html
from core.validation import validate_passage
from scripts.import_chinese_pack import convert
from ui.teacher_preview import review_choices

PACK = ROOT/'data/content_packs/chinese-authentic-pilot-01'


@pytest.fixture
def original():
    return json.loads((PACK/'versions/v1/chinese_bank.json').read_text(encoding='utf-8'))


def assets(data):
    return {i['audio']['path']:(PACK/i['audio']['path']).read_bytes() for i in data['items'] if i.get('audio')}


def test_exact_mapping_and_full_audio_decode(original):
    package,durations=convert(original,assets(original))
    saved=read_package(PACK/'package.json')
    assert len(package.items)==12 and len(durations)==6
    assert sum(len(i.questions) for i in package.items)==35
    for r,item,persisted in zip(original['items'],package.items,saved.items):
        assert item.authoring_record==r==persisted.authoring_record
        assert item.passage.passage_ru==persisted.passage.passage_ru
        assert item.passage.language=='zh-CN' and item.passage.provenance['source_language']=='cmn'
        assert item.passage.family_id==r['family_id']
        assert item.review.status=='draft'
        assert item.passage.provenance['diagnostic_eligible']=='false'
        assert all(q.correct_key==rq['correct_option_id'] for q,rq in zip(item.questions,r['questions']))
        if item.audio:
            assert not item.audio.synthetic_tts and not item.audio.validated
            assert abs(item.audio.duration_seconds-r['audio']['selected_duration_seconds'])<.15


@pytest.mark.parametrize('fault',['key','evidence','cue_offset','audio','eligible','language','license'])
def test_bad_pack_is_rejected(original,fault):
    a=assets(original)
    r=original['items'][0]; listen=original['items'][6]
    if fault=='key':r['questions'][0]['correct_option_id']='E'
    if fault=='evidence':r['questions'][0]['evidence'][0]['quote_zh']='Not in source'
    if fault=='cue_offset':listen['transcript']['cues'][0]['start_seconds']=68.155
    if fault=='audio':a[listen['audio']['path']]=b'corrupt'
    if fault=='eligible':r['diagnostic_eligible']=True
    if fault=='language':r['language']='ru'
    if fault=='license':r['rights']['license']='unknown'
    with pytest.raises(ValueError):convert(original,a,decode=False)


def test_school_table_original_script_and_qualifiers():
    school=next(i for i in read_package(PACK/'package.json').items if i.id=='zh-r-schools')
    soup=BeautifulSoup(review_html(school),'html.parser')
    tables=soup.find_all('table')
    assert len(tables)==2  # simplified presentation and original source
    for table in tables:
        assert len(table.find_all('th'))==4
        assert len(table.find_all('td'))==8
        for phrase in ('不早于','按5月18日准备','尚未发布'):
            assert phrase in table.get_text()
    assert 'Original-script source text' in soup.get_text()
    assert validate_passage(school.passage,school.questions).status=='accepted'
    malformed=school.passage.model_copy(deep=True)
    malformed.passage_ru=malformed.passage_ru.replace(' | ',' | | ',1)
    assert 'no_markup_artifacts' in validate_passage(malformed,school.questions).failure_reasons


def test_authentic_repetitions_preserved_but_generated_padding_rejected():
    item=next(i for i in read_package(PACK/'package.json').items if i.id=='zh-r-flowers')
    assert validate_passage(item.passage,item.questions).status=='accepted'
    synthetic=item.passage.model_copy(update={'source_type':'synthetic'})
    assert 'no_repeated_long_ngram' in validate_passage(synthetic,item.questions).failure_reasons


def test_approval_does_not_override_diagnostic_ineligibility(tmp_path):
    item=read_package(PACK/'package.json').items[0].model_copy(deep=True)
    item.review=Review(status='approved',reviewer='Fixture teacher',reviewed_at='2026-11-28',reuse_attested=True)
    path=tmp_path/'bank.json';write_package(path,ContentPackage(items=[item]))
    assert not PresetBank(path,tmp_path).load().passages
    assert not PresetBank(PACK/'package.json',PACK).load().passages


def test_family_excludes_second_excerpt_without_splitting_testlet():
    items=[i for i in read_package(PACK/'package.json').items if i.passage.family_id=='multicast-mandarin-hml']
    assert len(items)==2
    bank=ItemBank(Path('unused'))
    bank.passages={i.id:i.passage for i in items};bank.questions={q.id:q for i in items for q in i.questions}
    bank._reindex();bank._loaded=True
    state=SessionState(mode='assessment',language='zh-CN',selected_skills=['listening'],
        session_started_at_epoch=time.time(),reading_ability=initialize_ability('reading'),
        listening_ability=initialize_ability('listening'))
    bundle=activate_bundle(state,items[0].passage,items[0].questions)
    assert len(bundle.questions)==3
    with pytest.raises(LookupError):select_next_bundle(state,bank,None)


def test_language_filter_and_transcript_time_rendering():
    from scripts.prepare_teacher_preview import prepare
    from core.teacher_preview import load_catalog
    prepare();catalog=load_catalog()
    ru=review_choices(catalog,'Russian');zh=review_choices(catalog,'Chinese')
    assert len(ru)==len(zh)==12
    assert not {i for _,i in ru}.intersection(i for _,i in zh)
    assert all(catalog[i].passage.language=='zh-CN' for _,i in zh)
    html=review_html(catalog['zh-l-mulan-family'])
    assert '0.000–4.646 s' in html and 'hml_0016' in html
    assert 'Vollmer, Maria.' in html and 'creativecommons.org/licenses/by/4.0/' in html
    assert 'dāngshí' not in html  # no default pinyin beside passages


def test_teacher_decisions_are_versioned_without_promoting(tmp_path):
    from scripts.review_content import record_decision
    from hashlib import sha256
    package_path=tmp_path/'package.json'
    package_path.write_bytes((PACK/'package.json').read_bytes())
    before=package_path.read_bytes()
    one=record_decision(package_path,'zh-r-schools','Teacher fixture','changes_requested','Review date qualifier')
    two=record_decision(package_path,'zh-r-schools','Teacher fixture','approved_for_pilot','Reviewed all criteria')
    assert one.exists() and two.exists()
    assert json.loads(two.read_text())['prior_decision_sha256']==sha256(one.read_bytes()).hexdigest()
    assert package_path.read_bytes()==before
    assert not PresetBank(package_path,tmp_path).load().passages
