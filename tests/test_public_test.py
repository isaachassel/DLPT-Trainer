"""The public app serves only the dedicated Russian practice bank."""
import json
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

import pytest

from core.storage import LocalStorage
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
        assert not bank.eligible(item.model_copy(update={'passage':
            item.passage.model_copy(update={'source_type':'synthetic'})}))
        assert item.passage.family_id and len(item.questions)==2
        if item.audio:
            assert item.passage.orientation_en == {
                'news': 'This passage is a segment from a news report.',
                'interview': 'This passage is taken from an interview.',
            }[item.passage.genre]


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
            assert passage['source_type']=='authentic/open-licensed'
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
    assert len(seen)==12


def test_public_requires_an_unseen_level_two_start():
    seen = [p.family_id for p in demo.cb.public_bank().passages.values() if p.target_ilr == '2']
    with pytest.raises(demo.gr.Error, match='No approved Level 2'):
        demo.start_demo('Russian', 'Reading', '1+', seen, public=True)
