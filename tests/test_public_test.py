"""The public app serves only the dedicated Russian practice bank."""
import json
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

import pytest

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
        assert levels[0]=='2'
        assert (set(('2+','3')) if perfect else set(('1+','1','0+'))) <= set(levels)
        assert ('12 of 12 correct' if perfect else '0 of 12 correct') in result[-3]['value']
        assert 'ILR 0+ through 3' in result[-3]['value']
        assert ('Around ILR 3' if perfect else 'Below ILR 0+') in result[-3]['value']
        assert ('Voice of America' if skill=='Listening' else 'CC BY-SA 4.0') in result[-3]['value']
        assert ('AI-generated everyday scenario' in result[-3]['value']) == (not perfect)
    assert len(seen)==12


def test_public_requires_an_unseen_level_two_start():
    seen = [p.family_id for p in demo.cb.public_bank().passages.values() if p.target_ilr == '2']
    with pytest.raises(demo.gr.Error, match='No approved Level 2'):
        demo.start_demo('Russian', 'Reading', '1+', seen, public=True)
