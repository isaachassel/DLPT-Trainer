"""Synthetic fixtures exercise private practice even on machines without the delivery."""
from base64 import b64decode
import copy
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from core import news_sprint as news, russian_catalog as cat, russian_study as study
from ui import news_sprint as ui


@pytest.fixture
def bank(tmp_path, monkeypatch):
    source = tmp_path / 'delivery'
    source.mkdir()
    records = []
    for i in range(20):
        parent = f'original-{i%17}'
        text = f'Скрытый текст {i}'
        raw = text.encode()
        clip = f'fixture-{i:02}'
        audio = ('clip bytes ' + clip).encode()
        (source / (clip+'.txt')).write_bytes(raw)
        (source / (clip+'.mp3')).write_bytes(audio)
        qs = [dict(id=clip+str(j), stem=f'Question {j}', skill='Focus '+str(j), skill_code=str(j),
                   options=[dict(id=k, text=f'Choice {j}-{k}') for k in 'ABCD'],
                   correct_option_id='AB'[j], rationale='Private key',
                   option_rationales={k:f'Explanation {j}-{k}' for k in 'ABCD'},
                   evidence_ru=text, evidence=[dict(start_seconds=j+1,end_seconds=j+2,quote=text)])
              for j in range(2)]
        records.append(dict(id=clip, tier='training', training_eligible=False, diagnostic_eligible=False,
            generation_eligible=False, practice_eligible=False, practice_preview_available=True,
            review_status='draft_teacher_review', language='ru', skill='listening',
            source_passage_id=parent, exposure_family_id=parent, source_package_id='fixture-source',
            source=dict(title='Secret source',exercise_number=i+1,source_level='2+',url='https://example.org',
                        attribution='Hidden attribution',publisher='Fixture'),
            transcript=dict(text=text, path=clip+'.txt', sha256=cat.digest(raw)),
            audio=dict(path=clip+'.mp3', sha256=cat.digest(audio), parent_sha256=cat.digest(parent.encode()),
                       duration_seconds=30, clip_start_in_released_file_seconds=50,
                       clip_end_in_released_file_seconds=80), session=i//5+1,
            training_target='1+' if i<9 else '2', estimated_wpm=137+i, ambient_category='field' if i<12 else 'relay',
            title='Private headline', english_translation='Hidden translation',listening_conditions='Room',
            questions=qs))
    feed = cat.packed(dict(package_id=news.PACKAGE,items=records)).encode()
    (source/'bank.json').write_bytes(feed)
    monkeypatch.setattr(news,'BANK_HASH',cat.digest(feed))
    monkeypatch.delenv('SPACE_ID',raising=False)
    monkeypatch.setenv('DEMO_HOSTED','0')
    monkeypatch.setenv('DLPT_LOCAL_SLS','1')
    assert news.install(source,tmp_path)['added']==20
    return records


def test_inventory_conflict_and_isolation(bank,tmp_path,monkeypatch):
    source = tmp_path/'delivery'
    assert news.available(tmp_path)
    assert news.install(source,tmp_path)==dict(added=0,skipped=20,questions=40,families=17,
                                              matched_parents=0,quarantined=0)
    with cat.connect(tmp_path,news_only=True) as db:
        db.execute("INSERT INTO installation VALUES('base',1)")
        db.execute("INSERT INTO attempts VALUES('old','test','original','Training','2','listening','[]','earlier')")
        db.execute("INSERT INTO decisions(item,revision,status) VALUES('test',1,'pending')")
    assert study.assign(study.Run(study.EVAL,'listening','2'),'test',tmp_path) is None
    assert study.assign(study.Run(study.TRAIN,'listening','2'),'test',tmp_path) is None
    (source/bank[-1]['audio']['path']).write_bytes(b'conflicting')
    with pytest.raises(ValueError, match='quarantined'):
        news.install(source,tmp_path)
    with cat.connect(tmp_path) as db:
        assert db.execute('SELECT count(*) FROM quarantine').fetchone()[0]==1
        assert db.execute('SELECT count(*) FROM news_clips').fetchone()[0]==20
        assert db.execute('SELECT created FROM attempts').fetchone()[0]=='earlier'
        assert db.execute('SELECT status FROM decisions').fetchone()[0]=='pending'
        assert db.execute('SELECT count(*) FROM items').fetchone()[0]==0
        assert news.record(db,bank[-1]['id'],tmp_path)[1]!=b'conflicting'
    monkeypatch.setenv('DEMO_HOSTED','1')
    assert not news.available(tmp_path)
    with pytest.raises(ValueError):news.install(source,tmp_path)


def test_parent_reconciliation_preserves_history_and_blocks_conflicts(bank,tmp_path):
    parent = bank[0]['source_passage_id']
    key = cat.digest(parent.encode())
    source = tmp_path/'delivery'
    with cat.connect(tmp_path,news_only=True) as db:
        db.execute("INSERT INTO installation VALUES('base',1)")
        db.execute("INSERT INTO media VALUES (?,NULL,?)",(key,parent.encode()))
        db.execute("""INSERT INTO items(id,package,role,media,status)
                      VALUES (?,'fixture-source','training',?,'approved')""",(parent,key))
        db.execute("INSERT INTO identities VALUES (?,'another-family-token')",(parent,))
    assert news.install(source,tmp_path)['matched_parents']==1
    news.play(news.start(tmp_path),'listener',tmp_path)
    with cat.connect(tmp_path) as db:
        assert 'another-family-token' in study.seen(db,'listener')
        db.execute("UPDATE media SET bytes=? WHERE hash=?",(b'conflict',key))
    with pytest.raises(ValueError,match='quarantined'):
        news.install(source,tmp_path)
    with pytest.raises(ValueError,match='integrity'):
        news.start(tmp_path)
    with cat.connect(tmp_path) as db:
        assert db.execute('SELECT count(*) FROM news_plays').fetchone()[0]==1
        assert db.execute('SELECT bytes FROM media WHERE hash=?',(key,)).fetchone()[0]==b'conflict'
    cat.rollback(tmp_path)
    assert not news.available(tmp_path)


def test_filters_and_exposure(bank,tmp_path):
    for group in '1234':
        assert len(news.start(tmp_path,group=group).clips)==5
    assert len(news.start(tmp_path,group='',speed='fast').clips)==7
    assert len(news.start(tmp_path,group='',scene='field',level='1+').clips)==9
    with pytest.raises(ValueError):news.start(tmp_path,group='1',scene='relay')
    run = news.start(tmp_path)
    with pytest.raises(ValueError):news.choices(run,tmp_path)
    assert news.play(run,'student',tmp_path)==b'clip bytes fixture-00'
    with pytest.raises(ValueError):news.play(run,'student',tmp_path)
    with pytest.raises(ValueError):news.finish_listen(run)
    with pytest.raises(ValueError):news.submit(run,'student',['A','B'],tmp_path)
    assert not news.history('student',tmp_path)
    with cat.connect(tmp_path,news_only=True) as db:
        assert {'original-0',run.clip,'mp3:'+bank[0]['audio']['parent_sha256']} <= study.seen(db,'student')
        assert not study.seen(db,'other')
    second = news.start(tmp_path)
    news.play(second,'student',tmp_path)
    second.earliest=0
    news.finish_listen(second)
    news.submit(second,'student',['A','B'],tmp_path)
    assert news.history('student',tmp_path)[0]['repeated']
    assert not news.history('other',tmp_path)


def test_server_flow_and_precision_review(bank,tmp_path,monkeypatch):
    monkeypatch.setattr(news.random.SystemRandom,'shuffle',lambda _,arr: arr.reverse())
    run = None

    def step(action,**kwargs):
        nonlocal run
        run,html=ui.step(run,dict(action=action,ticket=run.ticket if run else '',**kwargs),'p',tmp_path)
        return html

    def safe(html):
        for private in ('Secret source','Private headline','Hidden translation','Скрытый текст',
                        'fixture-','Explanation','correct_option_id','example.org','.mp3'):
            assert private not in html

    safe(step('start',group='1',level='',scene='',speed=''))
    for i in range(5):
        html=step('play')
        safe(html)
        assert 'Choice 0-' not in html
        run.earliest=0
        html=step('ended')
        safe(html)
        assert html.index('Choice 0-D')<html.index('Choice 0-A')
        with pytest.raises(ValueError):step('submit',q0='A')
        with pytest.raises(ValueError):step('submit',q0='A',q1='fake')
        stale=copy.deepcopy(run)
        review=step('submit',q0='D',q1='C' if i else 'A')
        assert 'Explanation 0-A' in review and 'Explanation 1-B' in review
        assert 'data-from="1" data-to="2"' in review and 'data-from="2" data-to="3"' in review
        assert 'Скрытый текст' in review and 'Hidden translation' in review
        assert 'A. Choice 1-D</b><br>Explanation 1-D' in review
        with pytest.raises(ValueError):news.submit(stale,'p',['A','B'],tmp_path)
        html=step('next')
    assert '9 of 10 correct' in html and 'Round summary' in html and 'Focus 1 (1)' in html
    data = json.loads(b64decode(re.search('application/json;base64,([^"]+)',html)[1]))
    assert len(data['attempts'])==5 and 'Explanation' not in str(data)
    assert len(news.history('p',tmp_path))==5
    assert 'Clip 1 of 1' in step('retry',focus='1')
    assert run.clip==bank[0]['id']
    step('play')
    run.earliest=0
    step('ended')
    step('submit',q0='D',q1='C')
    assert 'Repeat listens' in step('next')
    assert 'Retry misses' not in step('home')
    assert len(news.history('p',tmp_path))==6
    preview=step('start',group='2',level='',scene='',speed='',preview='on')
    safe(preview)
    assert 'Choice 0-D' in preview and 'type="radio"' not in preview
    assert 'Choice 0-D' in step('play')
    assert 'My practice history' in step('end')
    assert news.install(tmp_path/'delivery',tmp_path)['skipped']==20
    assert len(news.history('p',tmp_path))==6


@pytest.mark.skipif(not (cat.ROOT/news.SOURCE/'bank.json').exists(), reason='Private delivery unavailable')
def test_delivered_bank(monkeypatch):
    monkeypatch.delenv('SPACE_ID',raising=False)
    monkeypatch.setenv('DEMO_HOSTED','0')
    # Read real recordings in place, but keep the temporary database private.
    with TemporaryDirectory(dir=cat.ROOT/cat.PRIVATE_DIR) as folder:
        monkeypatch.setattr(cat,'DATABASE',Path(folder)/'news.sqlite3')
        check_delivery(cat.ROOT)


def check_delivery(tmp_path):
    source=cat.ROOT/news.SOURCE
    report=news.install(source,tmp_path)
    assert report['added']==20 and report['families']==17
    if (tmp_path/cat.SLS_MANIFEST).is_file():
        assert report['matched_parents']==17
    assert news.install(source,tmp_path)['skipped']==20
    assert len(news.start(tmp_path,group='',speed='fast').clips)==13
    assert len(news.start(tmp_path,group='',scene='live_label').clips)==1
    assert len(news.start(tmp_path,group='',scene='field').clips)==12
    run=news.start(tmp_path,group='')
    for r in json.loads((source/'bank.json').read_bytes())['items']:
        assert run.clip==r['id']
        audio=news.play(run,'qa',tmp_path)
        assert cat.digest(audio)==r['audio']['sha256']
        run.earliest=0
        news.finish_listen(run)
        picks=[]
        for q,(stem,options) in zip(r['questions'],news.choices(run,tmp_path)):
            assert q['stem']==stem
            key=next(o['text'] for o in q['options'] if o['id']==q['correct_option_id'])
            picks.append(next(k for k,text in options if text==key))
        assert news.submit(run,'qa',picks,tmp_path)==(r,audio)
        assert all(s['correct'] for s in run.attempts[-1]['results'])
        news.advance(run,tmp_path)
    assert run.phase=='done' and len(run.attempts)==20
