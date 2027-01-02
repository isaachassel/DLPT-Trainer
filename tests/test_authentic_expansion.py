import copy
import json
from pathlib import Path
import random
import time
from zipfile import ZipFile
import pytest
from core import assessment
from core.content_review import revision, save_decision
from core.item_bank import ItemBank, shuffle_question, shuffle_question_to_key
from core.models import SessionState, UserHistory
from core.passage_review import completed_review
from core.passage_specs import measure, english_words, estimated_testlet_seconds, ContentTimeBudgetError
from core.preset_bank import ROOT, ContentPackage, PresetBank, read_package, write_package, validate_item
from core.session import activate_bundle, submit_current_bundle, select_next_bundle, update_history
from scripts.import_authentic_package import convert, import_file, load_archive, source_identity

PACK=ROOT/'data/content_packs/ru-authentic-revision-2026-12-04'
ARCHIVE=PACK/'versions/v1'

@pytest.fixture
def items():
    return read_package(PACK/'package.json').items

@pytest.fixture
def source_zip(tmp_path):
    dest=tmp_path/'source.zip'
    manifest=json.loads((ARCHIVE/'MANIFEST.json').read_text('utf-8'))
    with ZipFile(dest,'w') as z:
        for name in ['MANIFEST.json',*[f['path'] for f in manifest['files']]]:
            z.write(ARCHIVE/name,arcname='package/'+name)
    return dest

def state(skill='reading',mode='assessment'):
    return SessionState(mode=mode,selected_skills=[skill],session_started_at_epoch=time.time(),
        reading_ability=assessment.initialize('reading'),listening_ability=assessment.initialize('listening'))

def bank_for(items):
    b=ItemBank(Path('unused'));b.passages={i.id:i.passage for i in items}
    b.audio_assets={i.audio.id:i.audio.model_copy(update={'path':str(PACK/i.audio.path)}) for i in items if i.audio}
    b.questions={q.id:q for i in items for q in i.questions};b._reindex();b._loaded=True
    return b

def test_complete_import_native_validation(items):
    assert len(items)==12 and sum(i.passage.skill=='reading' for i in items)==6
    assert sum(len(i.questions) for i in items)==36
    for i in items:
        validate_item(i,PACK)
        assert i.review.status=='draft' and i.passage.provenance['diagnostic_eligible']=='false'
        assert i.passage.calibrated_difficulty is None and i.passage.english_translation
        for q in i.questions:
            assert set(q.option_rationales)==set('ABCD')
            assert all(e['quote'] in i.passage.passage_ru for e in q.supporting_evidence)
    assert not PresetBank(PACK/'package.json',PACK).load().passages

def test_import_idempotence_keeps_human_decisions(source_zip,tmp_path):
    output=tmp_path/'pack/package.json'
    first=import_file(source_zip,output,root=tmp_path);i=first.items[0]
    save_decision(output,i.id,revision(i),'Fixture reviewer','pending_review','2','Review pending')
    before=output.read_bytes()
    assert len(import_file(source_zip,output,root=tmp_path).items)==12
    assert output.read_bytes()==before
    assert (output.parent/'versions/v1/audio/ru-rev26-l-baunov.original.oga').exists()

def test_changed_source_requires_new_version(source_zip,tmp_path):
    output=tmp_path/'pack/package.json';import_file(source_zip,output,root=tmp_path)
    files=load_archive(source_zip);data=json.loads(files['bank.json']);data['title']+=' revised'
    files['bank.json']=json.dumps(data).encode()
    from hashlib import sha256
    manifest=json.loads(files['MANIFEST.json'])
    for f in manifest['files']:
        if f['path']=='bank.json': f.update(bytes=len(files['bank.json']),sha256=sha256(files['bank.json']).hexdigest())
    files['MANIFEST.json']=json.dumps(manifest).encode()
    with ZipFile(source_zip,'w') as z:
        for name,raw in files.items(): z.writestr('package/'+name,raw)
    with pytest.raises(ValueError,match='increase'):import_file(source_zip,output,root=tmp_path)

@pytest.mark.parametrize('mutate',[
    lambda r:r['questions'][0]['evidence'][0].update(quote='not in this passage'),
    lambda r:r['questions'][0].update(correct_option_id='Z'),
    lambda r:r.update(english_word_count=999),
    lambda r:r.update(diagnostic_eligible=True),
])
def test_invalid_source_rejected(source_zip,mutate):
    files=load_archive(source_zip);data=json.loads(files['bank.json']);mutate(data['items'][0])
    with pytest.raises(Exception): convert(data,files,decode=False)

def test_archive_traversal_is_rejected(tmp_path):
    path=tmp_path/'unsafe.zip'
    with ZipFile(path,'w') as z:z.writestr('../outside.txt','bad')
    with pytest.raises(ValueError,match='Unsafe'):load_archive(path)

def test_shuffle_preserves_original_ids_and_all_reasons(items):
    for item in items:
        for q in item.questions:
            for seed in range(10):
                s=shuffle_question(q,random.Random(seed));s=shuffle_question_to_key(s,'D',random.Random(seed))
                assert s.correct_key=='D'
                for displayed,original in s.answer_position_metadata['shuffle_map'].items():
                    assert s.choices[displayed]==q.choices[original]
                    assert s.option_rationales[displayed]==q.option_rationales[original]
                assert s.answer_position_metadata['shuffle_map']['D']==q.correct_key

def test_lengths_english_basis_and_unknown_listening(items):
    reading=items[0].passage
    assert measure(reading)['english_words']==121 and measure(reading)['maximum']==250
    assert measure(reading)['short_context_review'] and measure(reading)['status']=='within_maximum'
    listening=next(i.passage for i in items if 'pochinok' in i.id)
    assert measure(listening)['status']=='unresolved_measurement'
    assert measure(listening)['source_duration_advisory']=='above_numeric_maximum'
    assert measure(listening)['english_rendition_seconds'] is None
    zh=reading.model_copy(update={'language':'zh-CN','passage_ru':'中文测试','english_translation':' '.join(['word']*251)})
    assert measure(zh)['original_count']==4 and measure(zh)['status']=='over_maximum'
    assert measure(zh.model_copy(update={'target_ilr':'0+'}))['status']=='legacy_specification'
    assert english_words('AI-drafted 2.8 don’t stop')==5

def test_testlet_evidence_withheld_until_whole_test_ends(items):
    item=items[6];s=state('listening');activate_bundle(s,item.passage,item.questions)
    assert completed_review(s)==''
    s.current_listening_plays=1
    submit_current_bundle(s,item.passage,item.questions,{q.id:q.correct_key for q in item.questions},'once')
    assert completed_review(s)==''
    assert s.reading_ability.items_answered==0 and s.listening_ability.items_answered==3
    s.status='completed';html=completed_review(s)
    from html import escape
    assert escape(item.passage.english_translation) in html
    assert '<mark>' in html and 'data-review-seek' in html and 'creativecommons.org' in html

def test_time_budget_counts_two_plays_and_whole_questions(items):
    item=items[6];s=state('listening','simulation');s.demo_mode=True
    b=bank_for([item]);needed=estimated_testlet_seconds(item.passage,3,2)
    s.skill_deadline_epoch=time.time()+needed-10
    with pytest.raises(ContentTimeBudgetError): select_next_bundle(s,b)
    s.skill_deadline_epoch=time.time()+needed+10
    assert len(select_next_bundle(s,b).questions)==3

def test_authentic_preference_and_no_family_repeats(items):
    authentic=items[0];generated=copy.deepcopy(authentic)
    generated.id='fixture-generated';generated.passage.id=generated.id;generated.passage.family_id='fixture-other'
    generated.passage.authenticity='generated_reading';generated.passage.source_type='synthetic'
    generated.passage.content_hash='different-fixture-text-hash'
    for q in generated.questions:
        q.id+='-generated';q.passage_id=generated.id
        q.evidence_ru=' '.join(q.evidence_ru.split()[:15])
    generated.passage.question_ids=[q.id for q in generated.questions]
    b=bank_for([generated,authentic]);s=state(mode='simulation')
    assert select_next_bundle(s,b).passage.id==authentic.id
    history=UserHistory(profile_id='fixture',seen_family_ids=[authentic.passage.family_id])
    assert select_next_bundle(state(),b,history).passage.id==generated.id

def test_review_attestations_stale_edits_and_draft_isolation(tmp_path,items):
    p=tmp_path/'package.json';write_package(p,ContentPackage(items=[items[0]]));i=items[0]
    with pytest.raises(ValueError,match='measurement'):
        save_decision(p,i.id,revision(i),'Teacher','approved_diagnostic','2','Reviewed',True)
    changed=save_decision(p,i.id,revision(i),'Teacher','approved_practice','2','Reviewed rights and content',True)
    assert not PresetBank(p,tmp_path).load().passages
    with pytest.raises(ValueError,match='changed'):
        save_decision(p,i.id,revision(i),'Teacher','pending_review','2','Old tab')
    save_decision(p,i.id,revision(changed),'Teacher','approved_diagnostic','2','English maximum checked',True,True)
    assert PresetBank(p,tmp_path).load().passages
    assert len(list((p.parent/'reviews'/i.id).glob('*.json')))==2

def test_new_items_require_new_review_workflow(tmp_path,items):
    from scripts.curate_assessment import promote
    with pytest.raises(ValueError,match='workbench'):
        promote(PACK/'package.json',items[0].id,'Reviewer','Test',True,tmp_path/'bank.json',tmp_path)

def test_old_pilots_retired_and_sources_archived():
    from core.teacher_preview import load_catalog
    from scripts.prepare_teacher_preview import prepare
    prepare();catalog=load_catalog()
    for name in ('ru-authentic-reading-pilot-01','ru-authentic-listening-pilot-01'):
        path=ROOT/'data/content_packs'/name
        for i in read_package(path/'package.json').items:
            assert i.review.status=='retired' and i.id not in catalog
            assert i.passage.provenance['diagnostic_eligible']=='false'
        assert (path/'archive/pre-retirement-2026-12-12.json').exists()

def test_history_compatibility_repeat_schedule_and_idempotence(items):
    s=state();i=items[0];activate_bundle(s,i.passage,i.questions)
    submit_current_bundle(s,i.passage,i.questions,{q.id:next(k for k in q.choices if k!=q.correct_key) for q in i.questions},'missed')
    h=UserHistory.model_validate({'profile_id':'existing','seen_passage_ids':['prior-item']})
    update_history(h,s);update_history(h,s)
    assert len(h.response_records)==3 and 'prior-item' in h.seen_passage_ids
    assert h.practice_review_schedule[0]['interval_days']==1
    assert h.response_records[0].performance_dimensions['authenticity']=='authentic_reading'
    assert h.response_records[0].performance_dimensions['english_words']==121

def test_source_query_ids_are_not_collapsed():
    assert source_identity('https://example.org/program?id=1')!=source_identity('https://example.org/program?id=2')


def test_workbench_grades_complete_three_question_testlet():
    from instructor_app import build_app
    app=build_app('Test fixture')
    start=next(f.fn for f in app.fns.values() if f.fn.__name__=='start')
    grade=next(f.fn for f in app.fns.values() if f.fn.__name__=='grade')
    output=start('ru-rev26-l-baunov');data=output[2]
    assert len(data['questions'])==3
    assert [x['visible'] for x in output[-5:]]==[True,True,True,False,False]
    answers=[q['correct_key'] for q in data['questions']]
    with pytest.raises(Exception,match='every question'):
        grade(data,answers[0],answers[1],None,None,None)
    assert '3/3 correct' in grade(data,*answers,None,None)


def test_local_feedback_is_durable_and_idempotent(tmp_path,items):
    from core.teacher_feedback import make_feedback,save_local_feedback
    from uuid import uuid4
    import sqlite3
    item=items[0]
    payload=make_feedback({item.id:item},item.id,item.questions[0].id,'Question wording',
        'Needs correction','Fixture review comment','QA',str(uuid4()))
    assert save_local_feedback(payload,tmp_path)==payload['submission_id']
    save_local_feedback(payload,tmp_path)
    with sqlite3.connect(tmp_path/'feedback.sqlite3') as connection:
        assert connection.execute('SELECT count(*) FROM feedback').fetchone()[0]==1
    payload['comment']='Different comment with reused receipt'
    with pytest.raises(ValueError,match='changed'):save_local_feedback(payload,tmp_path)
