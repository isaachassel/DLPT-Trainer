"""Invented source fixtures only. No private instructor questions or keys in Git."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random
import time

import pytest

from core.item_bank import shuffle_question, shuffle_question_to_key
from core.models import SessionState, UserHistory
from core.passage_review import completed_review
from core.passage_specs import estimated_testlet_seconds, measure
from core.preset_bank import ContentPackage, PresetBank, read_package, write_package
from core.private_presets import SLS_MANIFEST, configured_manifest
from core.session import SessionFlowError, activate_bundle, submit_current_bundle, update_history
from scripts import import_sls_package as importer


def row(n=1, level='2'):
    pid = f'ru-sls-qhrwp4-fixture{n}'
    choices = ['The meeting starts tomorrow.', 'The meeting starts today.',
               'The meeting starts next week.', 'The meeting has been cancelled.']
    questions = []
    for j in range(1, 4):
        key = 'B'
        reasons = {k:('Correct. ' if k==key else 'Incorrect. ')+'This is invented fixture reasoning.' for k in 'ABCD'}
        questions.append(dict(id=f'{pid}-q{j}', source_position=j, source_stem=f'{j}. Fixture question?',
            stem=f'In fixture question {j}, when is the meeting?',
            options=[dict(id=k,text=t) for k,t in zip('ABCD',choices)], correct_option_id=key,
            source_marked_option_id=None if (n,j)==(65,3) else key,
            key_basis='written source feedback' if (n,j)==(65,3) else 'widget marker and feedback',
            rationale=reasons[key], option_rationales=reasons,
            source_feedback='Original fixture feedback: '+key+'. '+reasons[key],
            skill='listening_comprehension', evidence=[], evidence_status='source_explanations_only_no_cue_alignment',
            scoring_enabled=True, review_status='source_approved'))
    return dict(id=pid, language='ru', skill='listening', provisional_ilr=level,
        level_basis='Fixture instructor level', review_status='approved', source_approval=importer.APPROVAL,
        diagnostic_eligible=True, practice_eligible=True,
        source=dict(widget_code=f'FIXTURE{n}', source_level=level, exercise_number=n,
            license='permission_reported_by_project_owner', retrieved_on='2026-12-12',
            title='Private source title sentinel', publisher='Invented fixture publisher',
            url=f'https://example.org/source/{n}', collection_url='https://example.org/collection', attribution='Fixture attribution'),
        audio=dict(path=f'audio/{pid}.mp3',sha256=sha256(bytes([n])*700).hexdigest(),
            original_duration_seconds=65., origin='source_recording', technical_decode_status='pass',format='unclassified'),
        transcript=dict(text=('Сотрудники собрались сегодня утром, чтобы обсудить планы на следующую неделю. '
            'Начальник объяснил, что встреча с клиентами состоится сегодня после обеда. '
            'Все документы уже готовы, поэтому менять расписание не требуется.'),
            path=f'transcripts/{pid}.txt',cues=[]),
        english_translation=None, english_word_count=None, questions=questions)


@pytest.fixture
def source(tmp_path_factory, monkeypatch):
    src=tmp_path_factory.mktemp('sls')/'input';src.mkdir()
    records=[row(n, '2' if n<=30 else '2+' if n<=60 else '3') for n in range(1,91) if n!=22]
    for r in records:
        for key,raw in [('audio',bytes([r['source']['exercise_number']])*700),('transcript',r['transcript']['text'].encode())]:
            p=src/r[key]['path'];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
    (src/'bank.json').write_text(json.dumps(dict(schema_version='1.1.0',package_id='ru-sls-langnet-qhrwp4',
        approval_basis='Invented test approval',items=records)),encoding='utf-8')
    checksums={p.relative_to(src).as_posix():sha256(p.read_bytes()).hexdigest() for p in src.rglob('*') if p.is_file()}
    (src/'checksums.json').write_text(json.dumps(checksums),encoding='utf-8')
    # No decoder or external API needed for deterministic unit fixtures.
    monkeypatch.setattr(importer,'decode_duration',lambda _:65.)
    return src


def test_import_is_additive_idempotent_and_preserves_reviews(source,tmp_path):
    root=source.parent/'app'
    history=root/'storage/history/person.json';history.parent.mkdir(parents=True);history.write_text('{"legacy":true}')
    public=root/'data/assessment/bank.json';write_package(public,ContentPackage())
    before=public.read_bytes(),history.read_bytes()
    package,changed=importer.import_package(source,root)
    assert changed and len(package.items)==89
    assert sum(len(i.questions) for i in package.items)==267
    package.items[0].review.status='needs_revision'
    package.items[0].review.notes='Local reviewer correction must survive.'
    write_package(root/SLS_MANIFEST,package)
    original=(root/SLS_MANIFEST).read_bytes()
    # An unrelated JSON file, even malformed, must not become an item feed.
    (source/'held_022.json').write_text('not an active feed')
    repeat,changed=importer.import_package(source,root)
    assert not changed and (root/SLS_MANIFEST).read_bytes()==original
    assert (public.read_bytes(),history.read_bytes())==before
    bank=PresetBank(public,root,private_manifest=root/SLS_MANIFEST).load()
    assert not bank.passages and not bank.questions  # SLS is training only
    assert not bank.load_warnings


def test_corrupt_source_never_installs_bank(source,tmp_path):
    (source/'audio/ru-sls-qhrwp4-fixture1.mp3').write_bytes(b'wrong')
    with pytest.raises(ValueError,match='checksum'):
        importer.import_package(source,tmp_path/'app')
    assert not (tmp_path/'app'/SLS_MANIFEST).exists()


@pytest.mark.parametrize('mutate',[
    lambda r:r['source'].update(exercise_number=22),
    lambda r:r['source'].update(source_level='3'),
    lambda r:r['questions'][0].update(correct_option_id='A'),
    lambda r:r['questions'][0].update(evidence=[{'quote':'fabricated'}]),
])
def test_invalid_source_is_rejected(mutate):
    r=row();mutate(r)
    with pytest.raises(ValueError):importer.convert_item(r)


def test_65_key_and_source_order_survive_every_shuffle():
    fixture=row(65,'3')
    item=importer.convert_item(fixture);q=item.questions[2]
    assert q.correct_key==fixture['questions'][2]['correct_option_id']
    assert q.answer_position_metadata['source_marked_option_id'] is None
    for seed in range(4):
        assert shuffle_question(q,random.Random(seed))==q
        assert shuffle_question_to_key(q,'A',random.Random(seed))==q
    assert item.passage.listening_format=='unknown'
    assert measure(item.passage)['status']=='unresolved_measurement'
    assert not item.passage.english_translation and not q.evidence_ru
    assert estimated_testlet_seconds(item.passage,3,plays=2)==245


def test_missing_marker_still_requires_agreement_with_explanation():
    fixture=row(65,'3')
    fixture['questions'][2]['correct_option_id']='A'
    with pytest.raises(ValueError,match='reasoning conflicts'):
        importer.convert_item(fixture)


@pytest.mark.parametrize('level',['2','2+','3'])
def test_complete_testlet_scoring_feedback_and_exposure(level):
    item=importer.convert_item(row(level=level))
    from core.assessment import initialize
    state=SessionState(mode='training',selected_skills=['listening'],language='ru',
        session_started_at_epoch=time.time(), reading_ability=initialize('reading'),
        listening_ability=initialize('listening'))
    activate_bundle(state,item.passage,item.questions)
    state.current_listening_plays=1
    answers={q.id:q.correct_key for q in item.questions}
    with pytest.raises(SessionFlowError,match='every question'):
        submit_current_bundle(state,item.passage,item.questions,{item.questions[0].id:'B'},'partial')
    assert not completed_review(state) and not state.responses
    records=submit_current_bundle(state,item.passage,item.questions,answers,'complete')
    assert len(records)==3 and all(r.is_correct for r in records)
    assert len(state.completed_passage_ids)==1
    assert not completed_review(state) # assessment feedback stays withheld until the test ends
    state.status='completed'
    review=completed_review(state)
    assert 'Original instructor feedback' in review and item.questions[0].source_feedback in review
    assert item.passage.provenance['source_original_url'] in review
    assert item.passage.passage_ru in review
    history=update_history(UserHistory(profile_id='fixture'),state)
    assert item.passage.id in history.seen_passage_ids


def test_private_bank_is_opt_in_and_never_hosted(monkeypatch,tmp_path):
    monkeypatch.delenv('SPACE_ID',raising=False);monkeypatch.delenv('DEMO_HOSTED',raising=False)
    monkeypatch.delenv('DLPT_LOCAL_SLS',raising=False)
    assert configured_manifest(tmp_path) is None
    monkeypatch.setenv('DLPT_LOCAL_SLS','1')
    assert configured_manifest(tmp_path)==tmp_path/SLS_MANIFEST
    monkeypatch.setenv('SPACE_ID','owner/public-demo')
    assert configured_manifest(tmp_path) is None


def test_private_files_not_packaged_and_manifest_injection_rejected(tmp_path):
    from scripts.package_demo import legacy_files, package_files
    from core.preset_bank import ROOT
    assert not any('private_sls' in str(p) or 'private_content' in str(p) for p in package_files())
    write_package(tmp_path/'data/assessment/bank.json',ContentPackage(items=[importer.convert_item(row())]))
    with pytest.raises(ValueError,match='Restricted instructor'):
        legacy_files(tmp_path)
    write_package(tmp_path/'data/public_test/bank.json',ContentPackage(items=[importer.convert_item(row())]))
    (tmp_path/'data/specs').mkdir(exist_ok=True)
    (tmp_path/'data/specs/public_allocations.json').write_text('{}')
    with pytest.raises(ValueError,match='Invalid public test bank'):
        package_files(tmp_path)


def test_real_local_collection_if_available():
    from core.preset_bank import ROOT
    path=ROOT/SLS_MANIFEST
    if not path.exists():pytest.skip('Private SLS content is intentionally not stored in Git')
    package=read_package(path)
    assert len(package.items)==89 and sum(len(i.questions) for i in package.items)==267
    assert Counter(i.passage.target_ilr for i in package.items)=={'2':29,'2+':30,'3':30}
    assert len({i.audio_sha256 for i in package.items})==89
    exercises=[int(i.passage.provenance['source_exercise_number']) for i in package.items]
    assert 22 not in exercises and exercises.count(35)==1
    special=next(i for i in package.items if i.passage.provenance['source_exercise_number']=='65')
    original=special.authoring_record['questions'][2]
    assert original['source_marked_option_id'] is None
    assert original['option_rationales'][special.questions[2].correct_key].lower().startswith('correct')
    bank=PresetBank(path,ROOT).load()
    assert not bank.passages and not bank.load_warnings
    assert not bank.active_passages('listening','ru')
    for i in package.items:
        r=i.authoring_record
        assert i.passage.passage_ru==r['transcript']['text']
        for q,original in zip(i.questions,r['questions']):
            assert q.stem_en==original['stem'] and q.correct_key==original['correct_option_id']
            assert q.choices=={o['id']:o['text'] for o in original['options']}
            assert q.option_rationales==original['option_rationales']
            assert q.source_feedback==original['source_feedback'] and q.rationale_en==original['rationale']


@pytest.mark.parametrize('level',['2','2+','3'])
def test_real_simulation_excludes_training(level):
    from core.preset_bank import ROOT
    from core.adaptive import initialize_ability
    from core.session import select_next_bundle
    if not (ROOT/SLS_MANIFEST).exists():pytest.skip('Restricted collection is local only')
    bank=PresetBank(ROOT/'data/assessment/bank.json',ROOT,private_manifest=ROOT/SLS_MANIFEST).load()
    state=SessionState(mode='simulation', selected_skills=['listening'],language='ru',start_level=level,
        adaptive_start_policy='selected',session_started_at_epoch=time.time(),
        reading_ability=initialize_ability('reading'), listening_ability=initialize_ability('listening',level))
    bundle=select_next_bundle(state,bank)
    assert not bundle.passage.id.startswith('ru-sls-')
    assert all(not pid.startswith('ru-sls-') for pid in bank.passages)


def test_local_launch_blocks_private_metadata(monkeypatch):
    from app import ROOT, launch_kwargs
    monkeypatch.delenv('SPACE_ID',raising=False);monkeypatch.delenv('DEMO_HOSTED',raising=False)
    monkeypatch.setenv('DLPT_LOCAL_SLS','1')
    opts=launch_kwargs()
    assert opts['server_name']=='127.0.0.1' and opts['share'] is False
    assert str(ROOT/'storage/private_content') in opts['blocked_paths']
    monkeypatch.setenv('DEMO_HOSTED','true')
    assert str(ROOT/'data/assessment/audio/private_sls') in launch_kwargs()['blocked_paths']


def test_private_demo_cannot_start_sls_diagnostic(source, monkeypatch):
    from ui import demo
    from core.storage import LocalStorage
    root = source.parent / 'app'
    importer.import_package(source, root)
    bank = PresetBank(root/SLS_MANIFEST, root).load()
    monkeypatch.setattr(demo.cb, 'PRESET_BANK', bank)
    monkeypatch.setattr(demo.cb, 'STORAGE', LocalStorage(root/'sessions', root/'history'))
    monkeypatch.setattr(demo.cb, 'EXPORT_DIR', root/'exports')
    import gradio as gr
    with pytest.raises(gr.Error):
        demo.start_demo('Russian','Listening','2')


@pytest.mark.parametrize('mode', ['diagnostic', 'simulation', 'assessment'])
def test_legacy_form_cannot_be_reactivated(mode):
    from core.assessment import initialize
    from core.private_presets import retired_form
    item=importer.convert_item(row())
    state=SessionState(mode=mode,selected_skills=['listening'],language='ru',
        session_started_at_epoch=time.time(),reading_ability=initialize('reading'),
        listening_ability=initialize('listening'))
    with pytest.raises(SessionFlowError,match='training'):
        activate_bundle(state,item.passage,item.questions)
    state.current_passage_id=item.id
    assert retired_form(state)
    with pytest.raises(SessionFlowError,match='retired'):
        submit_current_bundle(state,item.passage,item.questions,{},'cached')
    assert not state.responses
    state.status='completed'
    assert not retired_form(state)
