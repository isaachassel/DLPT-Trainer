"""No private source text or answer keys. Real-release checks run only when installed."""
from base64 import b64decode
import json
from pathlib import Path
import shutil
import sqlite3

import pytest

from core import russian_catalog as cat, russian_study as st, russian_drills as drills
from ui.russian_study import player, answer_details, summary, display


def candidate(key='one',role='evaluation',body='Первая учебная фраза.',family=None,skill='reading',level='1+'):
    q = dict(id=key+'-q',stem='What is discussed?',skill='Explicit detail',
             options=[dict(id=k,text='Option '+k) for k in 'ABCD'],correct_option_id='D',
             rationale='Private explanation', evidence_ru=body)
    r = dict(id=key,language='ru',tier='evaluation' if role=='evaluation' else 'training',
             provisional_ilr=level,skill=skill,source={'title':'Secret title','url':'https://example.invalid/'+key},
             genre='article',exposure_family_id=family or key,training_eligible=role=='training',
             english_translation='One short translation.',questions=[q])
    if skill=='listening':
        r.update(audio=dict(sha256=cat.digest(b'fixture'),format='monologue',duration_seconds=180),
                 transcript={'text':body})
    return r


def seed(root,r,role='evaluation',body='Первая учебная фраза.'):
    raw=cat.packed(r)
    with cat.connect(root,install=True) as db:
        db.execute("INSERT OR IGNORE INTO installation VALUES('test',1)")
        media = r.get('audio',{}).get('sha256')
        if media:
            db.execute('INSERT OR IGNORE INTO media VALUES(?,NULL,?)',(media,b'fixture'))
        db.execute('''INSERT INTO items(id,package,role,modality,level,raw,body,media,digest,status)
                   VALUES(?,?,?,?,?,?,?,?,?,?)''',(r['id'],'unit',role,r['skill'],r['provisional_ilr'],raw,body,
                   media,cat.digest((raw+body).encode()),'approved' if role=='training' else 'pending'))
        db.executemany('INSERT INTO identities VALUES(?,?)',[(r['id'],x) for x in cat.identities(r,body)])


def approve(root,r,seconds=None):
    row,*_ = st.review_item('reviewer',r['id'],root)
    st.decide('reviewer',r['id'],row['revision'],'reviewer','approved','Fixture only',st.checks_for(r),seconds,root)


def test_exposure_review_abandon_cross_modal_and_profile(tmp_path):
    one=candidate()
    two=candidate('two',skill='listening')
    three=candidate('three',family='two')
    for r in (one,two,three):
        seed(tmp_path,r,body='Другая фраза' if r==three else 'Первая УЧЕБНАЯ фраза!')
    def fresh(who,skill='reading'):
        return st.assign(st.Run(st.EVAL,skill,'1+'),who,tmp_path)
    assert fresh('student') is None
    approve(tmp_path,one)
    assert fresh('reviewer') is None
    assert fresh('student')
    approve(tmp_path,two,35)
    approve(tmp_path,three)
    assert fresh('student','listening') is None
    assert fresh('student') is None
    assert fresh('other','listening')
    assert st.assign(st.Run(st.TRAIN,'listening','1+'),'student',tmp_path) is None


@pytest.mark.parametrize('level,limit',[('0+',None),('1',30),('1+',45),('2',60),('2+',80),('3',100)])
def test_timing_and_approval_gates(tmp_path,level,limit):
    r=candidate(skill='listening',level=level)
    seed(tmp_path,r)
    assert cat.measure(r)['maximum']==limit and cat.measure(r)['original_seconds']==180
    with pytest.raises(ValueError):approve(tmp_path,r)
    with pytest.raises(ValueError):approve(tmp_path,r,float('nan'))
    if limit:
        with pytest.raises(ValueError):approve(tmp_path,r,limit+.2)
    approve(tmp_path,r,limit or 20)
    with pytest.raises(ValueError,match='changed'):
        st.decide('reviewer','one',0,'A','rejected','Old edit',[],root=tmp_path)
    row,*_=st.review_item('reviewer','one',tmp_path)
    assert row['revision']==1
    st.decide('reviewer','one',1,'A','needs_revision','Fix timing',[],root=tmp_path)
    assert not st.assign(st.Run(st.EVAL,'listening',level),'student',tmp_path)


def test_training_can_repeat_without_exposing_answers_or_grading_twice(tmp_path):
    r=candidate(role='training',skill='listening')
    seed(tmp_path,r,'training')
    for _ in range(2):
        run=st.Run(st.TRAIN,'listening','1+')
        prompt=st.assign(run,'student',tmp_path)
        assert not prompt['text'] and prompt['audio']==b'fixture'
        visible=json.dumps(display(run,prompt)[1:],ensure_ascii=False)
        for secret in ('Первая','Secret title','Private explanation','example.invalid','correct_option_id'):
            assert secret not in visible
        with pytest.raises(ValueError):st.grade(run,'student',[None],tmp_path)
        assert st.grade(run,'student',['D'],tmp_path)[1][0]['correct']
        with pytest.raises(ValueError):st.grade(run,'student',['D'],tmp_path)
    assert sum(x[True] for x in st.progress('student',tmp_path).values())==2
    assert not st.assign(st.Run(st.EVAL,'listening','1+'),'other',tmp_path)


def test_ad_clearance_and_shuffle_and_no_keys_in_results(tmp_path,monkeypatch):
    r=candidate()
    r['genre']='Newspaper advertisement'
    seed(tmp_path,r)
    st.review_item('reviewer','one',tmp_path)
    with pytest.raises(ValueError,match='checks'):
        st.decide('reviewer','one',0,'A','approved','Clear',st.COMMON,root=tmp_path)
    approve(tmp_path,r)
    monkeypatch.setattr(st.random.SystemRandom,'shuffle',lambda self,x:x.reverse())
    run=st.Run(st.EVAL,'reading','1+')
    prompt=st.assign(run,'student',tmp_path)
    assert prompt['questions'][0][1][0]==('Option D','A')
    assert st.grade(run,'student',['A'],tmp_path) is None
    assert run.estimate.correct==1
    report=summary(run,'student',tmp_path)
    assert 'Private explanation' not in report and 'Option D' not in report
    assert 'Source credits' in report and 'Secret title' in report


def test_local_history_and_asset_failure(tmp_path):
    r=candidate(skill='listening')
    seed(tmp_path,r)
    approve(tmp_path,r,30)
    folder=tmp_path/'storage/sessions'
    folder.mkdir()
    original=json.dumps(dict(session_payload=dict(current_passage_id='one')))
    (folder/'previous.json').write_text(original)
    assert not st.assign(st.Run(st.EVAL,'listening','1+'),'local',tmp_path)
    with cat.connect(tmp_path) as db:
        db.execute("UPDATE media SET bytes=?",(b'changed',))
    with pytest.raises(ValueError,match='integrity'):
        st.assign(st.Run(st.EVAL,'listening','1+'),'new',tmp_path)
    assert (folder/'previous.json').read_text()==original


def test_manual_family_link_blocks_prior_view_and_revocation_blocks_grading(tmp_path):
    first=candidate()
    second=candidate('two')
    seed(tmp_path,first)
    seed(tmp_path,second,body='Совсем новая история про театр.')
    approve(tmp_path,first)
    run=st.Run(st.EVAL,'reading','1')
    assert st.assign(run,'learner',tmp_path)
    st.review_item('reviewer','two',tmp_path)
    st.decide('reviewer','two',0,'A','approved','Linked source',st.COMMON,
              root=tmp_path,related=['one'])
    assert not st.assign(st.Run(st.EVAL,'reading','1'),'learner',tmp_path)
    st.decide('reviewer','one',1,'A','rejected','Retracted',[],root=tmp_path)
    with pytest.raises(ValueError,match='withdrawn'):
        st.grade(run,'learner',['B'],tmp_path)
    assert not st.progress('learner',tmp_path)


def test_missing_delivery_is_quarantined(tmp_path):
    source=tmp_path/'delivery'
    source.mkdir()
    with pytest.raises(ValueError,match='quarantined'):
        cat.install(source,tmp_path)
    with cat.connect(tmp_path,install=True) as db:
        assert db.execute('SELECT COUNT(*) FROM quarantine').fetchone()[0]==1
        assert not db.execute('SELECT 1 FROM installation').fetchone()


def test_drill_provider_only_sees_enumerated_targets(tmp_path):
    r=candidate()
    seed(tmp_path,r)
    class Spy:
        def generate_json(self,system,prompt,schema,**kwargs):
            assert prompt=='Practice level 2. Skill: Inference.'
            assert 'Первая' not in system and 'explanation from source' not in system
            return schema(passage='Новый текст для проверки.',stem='What happened?',
                          choices=list('abcd'),correct_index=3,explanation='An original reason.')
    for skill in st.TARGETS:
        draft=drills.create(skill,'2')
        st.guard_drill(draft,tmp_path)
        assert draft['questions'][0]['skill']==skill
    draft=drills.create('Inference','2',Spy())
    st.guard_drill(draft,tmp_path)
    with pytest.raises(ValueError):drills.create('protected text','2',Spy())
    with pytest.raises(ValueError):drills.create('Intent','protected text',Spy())
    with pytest.raises(ValueError):st.guard_drill({'body':'Первая учебная фраза!'},tmp_path)


@pytest.mark.skipif(not (cat.ROOT/cat.SOURCE).exists(),reason='Optional private release')
def test_release_roundtrip(tmp_path):
    from tempfile import TemporaryDirectory
    with TemporaryDirectory(dir=cat.ROOT/cat.PRIVATE_DIR) as folder:
        check_release(Path(folder))


def check_release(tmp_path):
    # Use disposable copies. Never assign or approve items in the working catalog.
    source=cat.ROOT/cat.SOURCE
    for rel in (cat.REVISION,Path('data/assessment')):
        shutil.copytree(cat.ROOT/rel,tmp_path/rel)
    if (cat.ROOT/cat.SLS_MANIFEST).exists():
        (tmp_path/cat.SLS_MANIFEST).parent.mkdir(parents=True)
        shutil.copyfile(cat.ROOT/cat.SLS_MANIFEST,tmp_path/cat.SLS_MANIFEST)
    report=cat.install(source,tmp_path)
    assert sum(c['added']+c['updated'] for c in report.values())==161
    with cat.connect(tmp_path) as db:
        groups=st.identities_by_item(db)
        rows=list(db.execute('SELECT * FROM items'))
        assert len({frozenset(groups[x['id']]) for x in rows if x['role']=='evaluation'})==63
        assert not any(st.eligible(x,st.EVAL) for x in rows)
        assert not any(st.eligible(x,st.TRAIN) for x in rows if x['role']!='training')
        assert len({x['media'] for x in rows if x['media']})==143
        for x in rows:
            r=st.read(x)
            assert r['source'].get('exercise_number')!=22
            if x['media']:
                payload=player(cat.media_bytes(db,tmp_path,x['media']))
                assert cat.digest(b64decode(payload.split('base64,')[1].split('"')[0]))==x['media']
            assert answer_details(r)
    from ui.russian_review import description
    from ui import russian_study as ui
    import gradio as gr
    from unittest.mock import patch
    for role in ('evaluation','training','alternate'):
        row=next(x for x in rows if x['role']==role)
        private=st.review_item('example-reviewer',row['id'],tmp_path)
        html=description(*private)
        assert 'Attribution' in html and 'Russian' in html and 'English' in html
    candidate_row = next(x for x in rows if x['role']=='evaluation' and x['media'])
    notes=tmp_path/'notes.json'
    note=dict(id=candidate_row['id'],sha256=candidate_row['media'],recommendation='pilot',
              notes='<b>plain text</b>',english_rendition_seconds=24)
    notes.write_text(json.dumps([note]),encoding='utf8')
    assert st.import_recommendations(notes,'offline',tmp_path,source)==1
    assert st.import_recommendations(notes,'offline',tmp_path,source)==0
    private=st.review_item('offline',note['id'],tmp_path)
    assert private[0]['status']=='pending' and '&lt;b&gt;' in description(*private)
    notes.write_text(json.dumps([{**note,'sha256':'invalid'}]),encoding='utf8')
    with pytest.raises(ValueError,match='hash'):
        st.import_recommendations(notes,'offline',tmp_path,source)
    for band in ('2','2+','3'):
        run=st.Run(st.TRAIN,'listening',band)
        prompt=st.assign(run,'student',tmp_path)
        assert prompt['audio'] and len(prompt['questions'])==3
        r,results=st.grade(run,'student',['A','B','D'],tmp_path)
        assert 'Original instructor feedback' in answer_details(r,results)
        assert st.assign(st.Run(st.TRAIN,'listening',band),'student',tmp_path,repeat=r['id'])==prompt
        st.review_item('reviewer',r['id'],tmp_path)
        st.checks_for(r)
    for skill in ('reading','listening'):
        r=next(st.read(x) for x in rows if x['role']=='evaluation' and x['modality']==skill and x['level']=='1')
        approve(tmp_path,r,25 if skill=='listening' else None)
        run=st.Run(st.EVAL,skill,'1')
        prompt=st.assign(run,'learner',tmp_path)
        assert len(prompt['questions'])==2 and bool(prompt['audio'])==(skill=='listening')
        assert bool(prompt['text'])==(skill=='reading')
        assert st.grade(run,'learner',['A','B'],tmp_path) is None
        assert run.estimate.items_answered==2 and len(run.submitted)==1
    # Verify the UI authentication boundary with an isolated catalog.
    with patch.object(cat,'DATABASE',tmp_path/cat.DATABASE), patch.dict('os.environ',DLPT_STUDY_PROFILE='ui-test'):
        with gr.Blocks(analytics_enabled=False) as blocks:
            ui.build_study(gr.State([]))
        start=next(fn.fn for fn in blocks.fns.values() if fn.fn.__name__=='begin')
        args=(st.EVAL,'1','Reading','Suggested',False,[])
        blocked=start(*args,gr.Request())
        assert blocked[0][0] is None and 'signed-in' in blocked[-2]['value']
        allowed=start(*args,gr.Request(username='learner'))
        assert allowed[0][0].ticket and allowed[3]['value']
        assert 'Source credits' not in str(allowed[1:])
    cat.rollback(tmp_path)
    with pytest.raises(ValueError,match='inactive'):st.progress('learner',tmp_path)
    assert sum(c['skipped'] for c in cat.install(source,tmp_path).values())==161
    assert st.progress('learner',tmp_path)
    assert not st.assign(st.Run(st.EVAL,'reading','1'),'learner',tmp_path)
    with cat.connect(tmp_path) as db:
        assert db.execute('SELECT COUNT(*) FROM decisions').fetchone()[0]==2
        db.execute("UPDATE items SET digest='changed' WHERE rowid=1")
    with pytest.raises(ValueError,match='quarantined'):cat.install(source,tmp_path)
    with cat.connect(tmp_path) as db:
        assert db.execute('SELECT COUNT(*) FROM quarantine').fetchone()[0]==1
        assert db.execute('SELECT COUNT(*) FROM decisions').fetchone()[0]==2
