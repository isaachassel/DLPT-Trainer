"""Learner reports are separate from notes. Only staff can append decisions."""
import base64
import json
import time

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST, require_http_methods

from . import integrity as I, practice
from .models import PassageLog, Problem, Ruling, SourceVersion, Validation

CATEGORIES=('Incorrect answer key','No correct answer','Multiple correct answers',
    'Incorrect explanation','Incorrect translation','Audio and transcript mismatch',
    'Ambiguous wording','Incorrect proficiency classification','Incorrect supporting evidence',
    'Poor distractor quality','Other')
STATUSES=('PENDING_REVIEW','CONFIRMED_VALID','CONFIRMED_DEFECTIVE','CORRECTED','RETIRED')


def reviewable(log):
    a=log.activity
    if a.mode == 'ales':
        return False
    return a.classification!='interrupted' and log.completed and (a.finished or
        (a.state.get('phase')=='review' and a.state.get('current')==log.pk))


def original(log):
    a=log.activity
    if a.mode=='simulation' and 'versions' not in a.state:
        return practice.legacy_material(a,log)
    practice.review_at(a,a.state['queue'].index(log.passage))
    return practice.source_record(a)


@login_required
@require_POST
@transaction.atomic
def event(request,pk):
    log=get_object_or_404(PassageLog,pk=pk,activity__user=request.user)
    a=log.activity
    kind=request.POST.get('kind')
    if kind=='second_play' and a.state.get('current')==pk and a.state.get('phase')=='playing' and not a.finished:
        if a.classification=='benchmark' and time.time() < a.state['until'] - a.state['duration'] - .35:
            raise Http404
        if not I.Exposure.objects.filter(attempt=a,content=log.passage,kind=kind).exists():
            I.track(a,log,kind,1)
    elif reviewable(log) and kind in ('review_play','transcript'):
        I.track(a,log,kind,int(kind=='review_play'))
    else:
        raise Http404
    return HttpResponse(status=204)


@login_required
@require_POST
@transaction.atomic
def report(request,pk,index):
    log=get_object_or_404(PassageLog,pk=pk,activity__user=request.user)
    category=request.POST.get('category')
    comment=request.POST.get('comment','').strip()
    if (not reviewable(log) or index>=len(log.results) or category not in CATEGORIES
            or len(comment)>1000):
        raise Http404
    score=log.results[index]
    version=I.version_for(log)
    record,_=original(log)
    q=next(q for q in record['questions'] if q['id']==score['question'])
    snapshot=dict(passage=log.passage,family=log.family,source=record.get('source'),
        question=q,selected=score['selected'],order=score.get('order'),level=log.level,
        history=list(Validation.objects.filter(version=version,question=q['id']).values('status','detail')))
    Problem.objects.get_or_create(log=log,version=version,question=q['id'],category=category,
        comment=comment,defaults={'snapshot':snapshot})
    if request.headers.get('X-Report')=='inline':
        return HttpResponse(status=204)
    messages.success(request,'Report received. Your answers and score have not changed.')
    url='/practice/'+str(log.activity_id)+'/'
    if log.activity.finished:
        url+='?review='+str(log.activity.passages.filter(completed__isnull=False,pk__lt=pk).count())
    return redirect(url)


@login_required
@require_http_methods(['GET','POST'])
@transaction.atomic
def queue(request,pk=None):
    if not request.user.is_staff or not settings.PRIVATE_TRAINING:
        raise Http404
    if pk is None:
        groups={}
        decisions=I.rulings()
        for issue in Problem.objects.order_by('-pk'):
            key=(issue.version,issue.question)
            entry=groups.setdefault(key,dict(issue=issue,count=0,status=decisions.get(key,STATUSES[0])))
            entry['count']+=1
        return render(request,'editorial.html',dict(groups=groups.values()))
    issue=get_object_or_404(Problem,pk=pk)
    key=dict(version=issue.version,question=issue.question)
    history=Ruling.objects.filter(**key).order_by('pk')
    last=history.last()
    if request.method=='POST':
        status=request.POST.get('status')
        note=request.POST.get('note','').strip()
        if status not in STATUSES or not 0<len(note)<=1000:
            raise Http404
        if last and last.status in I.EXCLUDED and status not in I.EXCLUDED:
            messages.error(request,'An invalid version cannot be reinstated. Submit a reviewed replacement.')
        elif status=='CORRECTED' and not SourceVersion.objects.filter(content=issue.log.passage,
                role__in=('drill','assessment'),active=True,status='passed').exclude(pk=issue.version).exists():
            messages.error(request,'Import and approve the corrected internal version first.')
        elif not last or last.status!=status:
            Ruling.objects.create(**key,status=status,reviewer=request.user,note=note)
        return redirect('issue',pk=pk)
    record,raw=original(issue.log)
    I.observe(request.user,issue.log.passage,issue.log.family,'staff_review',version=issue.version,
              links=I.tokens(record))
    return render(request,'editorial.html',dict(issue=issue,reports=Problem.objects.filter(**key),
        transcript=I.body(record),translation=record.get('english_translation'),history=history,statuses=STATUSES,
        audio=base64.b64encode(raw).decode() if raw else '',
        snapshot=json.dumps(issue.snapshot,ensure_ascii=False,indent=2)))
