"""The public app serves only the dedicated Russian practice bank."""
import json
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

import pytest

from core.adaptive import initialize_ability, nearest_ilr, update_ability
from core.storage import LocalStorage
from core.preset_bank import PUBLIC_INTROS, PresetBank
from core.source_credits import source_snapshot, credits_html
from ui import demo


def test_public_home_and_eligibility():
    from app import demo as public
    values = json.dumps(public.get_config_file()['components'], default=str)
    assert 'Choose your test' in values
    assert not any(term in values for term in ('Teacher preview', 'Choose your language', 'Chinese',
                                               'Choose your starting difficulty'))
    bank = demo.cb.public_bank()
    assert not bank.load_warnings and not bank.pending_count
    assert len(bank.questions) == 96
    assert Counter((p.skill,p.target_ilr) for p in bank.passages.values()) == {
        (s,l):6 if l in ('1+', '2') else 3
        for s in ('listening','reading') for l in ('0+','1','1+','2','2+','3')}
    assert len({p.family_id for p in bank.passages.values()}) == 48
    for item in bank.reviewed_items.values():
        p = item.passage
        beginner = p.target_ilr in ('0+', '1')
        assert p.family_id and len(item.questions)==2
        assert p.source_type == ('synthetic' if beginner else 'authentic/open-licensed')
        if beginner:
            assert p.genre not in ('news', 'interview')
            assert p.word_count <= (16 if p.target_ilr == '0+' else 45)
            assert not PresetBank().eligible(item)
            assert all(q.evidence_ru in p.passage_ru for q in item.questions)
            credit = credits_html({p.id:source_snapshot(p)})
            assert 'AI-generated everyday scenario' in credit and 'href=' not in credit
            assert ('voices are synthetic' in credit) == bool(item.audio)
        else:
            assert not bank.eligible(item.model_copy(update={'passage':
                p.model_copy(update={'source_type':'synthetic'})}))
        if item.audio:
            assert p.orientation_en == PUBLIC_INTROS[p.genre]
            assert item.audio.synthetic_tts == beginner
            if beginner:
                assert 0 < item.audio.duration_seconds <= (10 if p.target_ilr == '0+' else 30)


def test_generated_public_material_is_restricted_to_reviewed_beginner_items():
    bank = demo.cb.public_bank()
    item = next(i for i in bank.reviewed_items.values() if i.audio and i.audio.synthetic_tts)
    for changes in ({'target_ilr':'1+'}, {'genre':'news'}, {'content_hash':'stale'},
                    {'orientation_en':'This is a message from a relative.'}, {'provenance':{}}):
        assert not bank.eligible(item.model_copy(update={'passage':item.passage.model_copy(update=changes)}))
    for changes in ({'license_review': None}, {'account_tier': 'free'}, {'model':'beta'}):
        assert not bank.eligible(item.model_copy(update={'recording':item.recording.model_copy(update=changes)}))
    for changes in ({'audio_sha256':'wrong'}, {'commercial_use':False}, {'model_status':'beta'}):
        review = item.recording.license_review.model_copy(update=changes)
        recording = item.recording.model_copy(update={'license_review':review})
        assert not bank.eligible(item.model_copy(update={'recording':recording}))


@pytest.mark.parametrize('skill',['Listening','Reading'])
def test_public_sessions(skill, tmp_path, monkeypatch):
    monkeypatch.setattr(demo.cb,'STORAGE',LocalStorage(tmp_path/'sessions',tmp_path/'history'))
    monkeypatch.setattr(demo.cb,'EXPORT_DIR',tmp_path/'exports')
    seen=set()
    for level, perfect in [('1+', True), ('2', False)]:
        levels=[]
        result=demo.start_demo('Russian',skill,level,sorted(seen),public=True)
        while result[0].status=='active':
            state,bundle,nonce=result[:3]
            assert state.public_test
            passage=bundle['passage']
            levels.append(passage['target_ilr'])
            assert passage['family_id'] not in seen
            seen.add(passage['family_id'])
            assert (passage['source_type']=='synthetic') == (levels[-1] in ('0+', '1'))
            assert not result[-3]['visible']
            if skill=='Listening':
                assert f"intro-{passage['genre']}.mp3" in result[7]['value']
                url = result[7]['value'].split('src="/gradio_api/file=', 1)[1].split('"', 1)[0]
                path = Path(unquote(url))
                assert path.is_file() and path.parent == Path('data/public_test/audio').resolve()
                assert passage['passage_ru'] not in result[6].get('value','')
                for phase in ('start1','end1','start2','end2'):
                    demo.audio_event(state,f'{state.session_id}|{state.current_passage_id}|{phase}')
            choices=[q['correct_key'] if perfect else next(k for k in q['choices'] if k != q['correct_key'])
                     for q in bundle['questions']]
            result=demo.submit_demo(state,bundle,nonce,*choices,None,None,None)
        assert len(result[0].responses)==12
        expected = ['2', '2', '2+', '2+', '3', '3'] if perfect else ['2', '1+', '1', '0+', '0+', '0+']
        assert levels == expected
        assert result[0].ability_for(skill.lower()).routing_ilr == expected[-1]
        assert ('12 of 12 correct' if perfect else '0 of 12 correct') in result[-3]['value']
        assert 'ILR 0+ through 3' in result[-3]['value']
        assert ('Around ILR 3' if perfect else 'Below ILR 0+') in result[-3]['value']
        assert ('Voice of America' if skill=='Listening' else 'CC BY-SA 4.0') in result[-3]['value']
        assert ('AI-generated everyday scenario' in result[-3]['value']) == (not perfect)
    assert len(seen)==12


@pytest.mark.parametrize('skill, scores, expected', [
    ('Reading', [1, 2, 2, 1, 0, 1], ['2', '2', '2+', '2+', '3', '2+']),
    ('Listening', [2, 1, 1, 2, 0, 1], ['2', '2', '2+', '2+', '3', '2+']),
    # Recheck the latest pair after a hold. A level change starts a new pair.
    ('Reading', [1, 1, 2, 0, 2, 1], ['2', '2', '2', '2+', '2', '2']),
    ('Reading', [0, 1, 2, 2, 2, 1], ['2', '1+', '1+', '2', '2', '2+']),
])
def test_public_routing_preserves_bayesian_report(skill, scores, expected, tmp_path, monkeypatch):
    monkeypatch.setattr(demo.cb, 'STORAGE', LocalStorage(tmp_path/'sessions', tmp_path/'history'))
    monkeypatch.setattr(demo.cb, 'EXPORT_DIR', tmp_path/'exports')
    result = demo.start_demo('Russian', skill, public=True)
    reference = initialize_ability(skill.lower(), '1+', routing_level='2')
    for score, level in zip(scores, expected, strict=True):
        state, bundle, nonce = result[:3]
        assert bundle['passage']['target_ilr'] == level
        if skill == 'Listening':
            for phase in ('start1', 'end1', 'start2', 'end2'):
                demo.audio_event(state, f'{state.session_id}|{state.current_passage_id}|{phase}')
        choices = [q['correct_key'] if i < score else next(k for k in q['choices'] if k != q['correct_key'])
                   for i, q in enumerate(bundle['questions'])]
        result = demo.submit_demo(state, bundle, nonce, *choices, None, None, None)
        # Score the same observations independently, without any routing updates.
        reference = update_ability(reference, result[0].responses[-2:])
        estimate = result[0].ability_for(skill.lower())
        assert estimate.posterior_weights == reference.posterior_weights
        assert estimate.standard_error == reference.standard_error
    assert len(result[0].responses) == 12
    assert f'Around ILR {nearest_ilr(reference.theta)}' in result[-3]['value']
    assert [e['to_ilr'] for e in estimate.routing_history[:-1]] == expected[1:]


@pytest.mark.parametrize('phases, plays', [
    (['start1'], 1),
    (['start1', 'end1'], 1),
    (['start1', 'end1', 'start2'], 2),
])
def test_public_early_listening_submit(tmp_path, monkeypatch, phases, plays):
    monkeypatch.setattr(demo.cb, 'STORAGE', LocalStorage(tmp_path/'sessions', tmp_path/'history'))
    result = demo.start_demo('Russian', 'Listening', public=True)
    state, bundle, nonce = result[:3]
    prefix = f'{state.session_id}|{state.current_passage_id}|'
    answers = [q['correct_key'] for q in bundle['questions']]
    assert 'Submit both answers during playback' in result[7]['value']
    assert not result[-4]['interactive']
    blocked = demo.submit_demo(state, bundle, nonce, *answers, None, None, None)
    assert not state.responses and not blocked[-4]['interactive']
    for phase in phases:
        assert demo.audio_event(state, prefix + phase)[1]['interactive']
    incomplete = demo.submit_demo(state, bundle, nonce, answers[0], None, None, None, None)
    assert not state.responses and incomplete[-4]['interactive']
    assert incomplete[7] == {'__type__': 'update'}
    advanced = demo.submit_demo(state, bundle, nonce, *answers, None, None, None)
    assert state.current_passage_id != bundle['passage']['id']
    assert [r.listening_play_count for r in state.responses] == [plays, plays]
    assert not advanced[-4]['interactive']
    for phase in ('end1', 'start2', 'end2'):
        demo.audio_event(state, prefix + phase)
    assert state.current_listening_plays == state.current_listening_completed == 0
    saved = demo.cb.STORAGE.load_checkpoint(state.session_id)
    assert saved.current_passage_id == state.current_passage_id
    assert len(saved.responses) == 2


def test_public_requires_an_unseen_level_two_start():
    seen = [p.family_id for p in demo.cb.public_bank().passages.values() if p.target_ilr == '2']
    with pytest.raises(demo.gr.Error, match='No approved Level 2'):
        demo.start_demo('Russian', 'Reading', '1+', seen, public=True)
