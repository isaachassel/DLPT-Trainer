"""Synthetic independent recordings, for local tests only."""
from django.conf import settings
from portal import integrity as I, quality as Q, weekly_review
from portal.models import Validation


def weekly_checks(version):
    return dict(ticket=I.fingerprint([weekly_review.POLICY, version]),
        cold=dict(reviewer='no-audio', unfamiliar_event=True, no_cross_clues=True,
            questions=[dict(needs_audio=True, reason='No clue about '+str(i), choices={
                k:dict(plausible=True, reason='Fixture alternative '+k) for k in 'ABCD'}) for i in range(2)]),
        editor=dict(reviewer='test-editor', obscure_news=True, familiarity_reason='Local event',
            questions=[dict(realistic_alternatives=True, requires_recording=True,
                deciding_detail='Recording detail '+str(i)) for i in range(2)]))


def news_set(*, controlled=False, prefix='synthetic-', reviewed=True):
    for i in range(10):
        pid=prefix+str(i)
        sound=b'ID3'+pid.encode()*1000
        sha=I.cat.digest(sound)
        (settings.RECORDING_DIR/('source-'+sha+'.mp3')).write_bytes(sound)
        focus='Scope and qualifiers' if i<4 else 'Direction'
        r=dict(id=pid,exposure_family_id=pid,skill='listening',provisional_ilr='1+' if i<4 else '2',
               session=1 if i<5 else 2,estimated_wpm=155,ambient_category='wind',
               audio=dict(duration_seconds=1,sha256=sha),body='В среду открыли только два музея. Гости поехали в центр. '+str(i),
               questions=[])
        for j,target in enumerate((focus,'Chronology')):
            r['questions'].append(dict(id=pid+str(j),stem='Fixture question '+str(j),skill=target,
                evidence=[dict(start_seconds=0,end_seconds=.5)],rationale='Synthetic fixture',
                options=[dict(id=k,text='Choice '+k) for k in 'ABCD'],correct_option_id='C',
                question_type='focused_detail'))
        if controlled:
            r['questions'][0]['question_type']='distributed_factual'
            r['audio']['duration_seconds']=40 if i<4 else 55
            r['english_translation']='Only two museums opened on Wednesday. The visitors went downtown.'
            r['topic']='Transport'
            r['body']+=prefix
        v=I.snapshot(r,'independent_news','assessment',status='passed',active=True)
        for q in r['questions']:
            Validation.objects.create(version=v.pk,question=q['id'],status='passed',detail=dict(policy=Q.STANDARD))
            if controlled:
                Validation.objects.create(version=v.pk,question=q['id'],status='signoff',
                    detail=dict(solver='test-solver',editor='test-editor'))
        if controlled and reviewed:
            weekly_review.record(v,weekly_checks(v.pk))


def responses():
    text='В городе уже открыли стадион.'
    draft=dict(passage=text,stem='What happened?',choices=['Opened','Planned','Canceled','In progress'],
        correct_index=0,explanation='The past perfective signals completion.',
        classifications=['supported']+['action_status']*3,fact_ids=['F']*4,
        facts=[dict(id='F',category='status',quote_ru=text,interpretation='Already opened',
                    numbers_units='',qualifiers='already',related=[])])
    blind=dict(outcome='ONE_CORRECT_ANSWER',key='A',findings=[
        dict(id=k,verdict='SUPPORTED' if k=='A' else 'CONTRADICTED',quote=text,reason='Already open') for k in 'ABCD'])
    editor={k:True for k in Q.Editorial.model_fields}
    editor['notes']='Checked completed action'
    return draft,blind,editor
