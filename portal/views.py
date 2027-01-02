from contextlib import nullcontext
from uuid import UUID

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from core.russian_study import LEVELS
from core.news_sprint import SCENES
from core.session import SessionFlowError
from . import practice as engine, drills, integrity, personal_listening, inbox, benchmark, listening_stats, weekly_review
from .ales import DIRECTORY
from .vocabulary_stats import summary as vocabulary_summary
from .models import Activity, SavedDrill, Article
from .editorial import CATEGORIES
from .progress import overview, timeline, NEWS_SKILLS, retry_ids


def asset(request,name):
    if name not in ('portal.css','portal.js'):
        raise Http404
    return FileResponse((settings.ROOT/'portal/assets'/name).open('rb'),
                        content_type='text/css' if name.endswith('css') else 'text/javascript')


@login_required
def home(request):
    with transaction.atomic():
        benchmark.expire_pending(request.user)
    active = Activity.objects.filter(user=request.user,finished=False).defer('state').order_by('-updated')
    unread = (Article.objects.filter(user=request.user, completed=None, archived=False).count()
              if settings.PRIVATE_TRAINING else None)
    linked = inbox.configured(request.user)
    listening = linked or bool(personal_listening.library(request.user)) or (
        inbox.enabled(request.user) and inbox.entries(request.user).exists())
    return render(request,'home.html',dict(overview(request.user),active=active[:5], unread=unread,
                                           has_listening=listening, inbox_enabled=linked,
                                           vocab=vocabulary_summary(request.user)))


@login_required
def progress(request):
    rows = timeline(request.user)
    page = Paginator(rows,20).get_page(request.GET.get('page'))
    decisions=integrity.rulings()
    for row in page.object_list:
        current=[] if row.activity.classification=='interrupted' else integrity.valid_results(row,decisions)
        row.invalidated=len(current)!=len(row.results)
        row.results=current
    return render(request,'progress.html',dict(overview(request.user,trend_filters=request.GET),
                                               page=page, filters=request.GET,
                                               vocab=vocabulary_summary(request.user, charts=True),
                                               exposure=listening_stats.exposure(request.user),
                                               measured=benchmark.performance(request.user)))


@login_required
@require_http_methods(['POST'])
@transaction.atomic
def move_to_practice(request, pk):
    a = get_object_or_404(Activity.objects.select_for_update(), pk=pk, user=request.user,
                          mode='assessment', skill='listening', language='ru')
    if not ((a.classification=='benchmark' and a.submitted) or
            (a.classification=='historical' and a.finished)):
        raise Http404
    a.state['previous_classification'] = a.classification
    a.classification = 'practice'
    a.context = listening_stats.context(request.POST)
    a.save(update_fields=['classification','context','state'])
    messages.success(request,'Moved to practice. Original answers and history were preserved.')
    return redirect('progress')


def start_drill(user,data):
    # Keep selection and assignment together across tabs in the single worker.
    # Provider calls must stay outside the activity transaction.
    with drills.generation_lock:
        if 'saved' in data:
            saved = get_object_or_404(SavedDrill,user=user,pk=UUID(data['saved']))
            exercise,skill,ai,size = saved.exercise,'listening',saved.ai,1
            if not drills.approved(exercise):
                raise engine.Invalid('This recording awaits independent review.')
        else:
            if data.get('size','1') not in ('1',str(drills.BLOCK_SIZE)):
                raise engine.Invalid('Choose one or five passages.')
            size = int(data.get('size','1'))
            skill,ai = data.get('skill'),bool(data.get('ai'))
            exercise = drills.generate(user,data.get('target'),data.get('level'),
                                       skill,ai,bool(data.get('spend')),previous=[] if size>1 else None)
        with transaction.atomic():
            a = engine.start_drill(user,exercise,skill,ai,size)
            a.save()
        return redirect('practice',pk=a.pk)


@login_required
@require_http_methods(['GET','POST'])
def setup(request,mode):
    if mode not in ('simulation','assessment','drill'):
        raise Http404
    if mode=='assessment':
        with transaction.atomic():
            benchmark.expire_pending(request.user)
    if request.method=='POST':
        data = request.POST
        try:
            if mode=='drill':
                return start_drill(request.user,data)
            if mode=='simulation' and 'heard_number' in data:
                with transaction.atomic():
                    number=data['heard_number'].strip()
                    item=next((v for v in integrity.available(request.user,'simulation')
                               if v.collection==integrity.SLS and str(v.record['source']['exercise_number'])==number),None)
                    if not item:
                        raise engine.Invalid('That number is already excluded or unavailable.')
                    integrity.observe(request.user,item.content,item.family,'self_report',version=item.pk,links=item.tokens)
                messages.success(request,'Excluded that recording and related material from your future simulations.')
                return redirect('setup',mode='simulation')
            with transaction.atomic():
                if mode=='simulation':
                    a = engine.start_simulation(request.user,data)
                elif 'benchmark' in data:
                    a = benchmark.start(request.user,data)
                elif mode=='assessment' and 'after' in data:
                    block = get_object_or_404(Activity,user=request.user,pk=UUID(data['after']),mode='drill')
                    a = engine.followup(block)
                else:
                    a = engine.focused(request.user,data)
                    if a.skill=='listening':
                        a.context = listening_stats.context(data)
                a.save()
            return redirect('practice',pk=a.pk)
        except (engine.Invalid,drills.Unavailable) as exc:
            messages.error(request,str(exc))
        except (KeyError,ValueError,OSError,SessionFlowError):
            messages.error(request,'This activity is unavailable. Check the local content installation.')
    recommended = overview(request.user)['recommended'] or {}
    initial = request.POST if request.method=='POST' else request.GET
    library = {}
    if mode=='drill':
        saved = [s for s in SavedDrill.objects.filter(user=request.user).order_by('-created') if drills.approved(s.exercise)]
        library = dict(saved=Paginator(saved,10).get_page(request.GET.get('page')),
                       single=initial.get('size')=='1',**drills.budget())
    if mode=='simulation':
        counts=[row for row in integrity.inventory(request.user) if row['role']=='simulation']
        library=dict(inventory=counts,capacity=sum(row['questions'] for row in counts)//12,
                     migrated=integrity.Exposure.objects.filter(user=request.user,kind='assignment',version='').count(),
                     reading=sum(row['reading'] for row in counts),listening=sum(row['listening'] for row in counts))
    if mode=='assessment':
        pool=integrity.available(request.user,'assessment',repeat=True)
        fresh=engine.daily_candidates(engine.ready_pool(request.user,integrity.available(request.user,'assessment')))
        pool=weekly_review.practice_pool(pool)
        library=dict(available=bool(pool),news_ready=any(v.collection=='independent_news' for v in pool),
                     inbox_enabled=inbox.configured(request.user),
                     daily=engine.daily_summary(request.user,pool,fresh),
                     benchmark=benchmark.availability(request.user,fresh),
                     ales=any(v.collection=='ales' for v in pool))
        weekly=library['benchmark']
        needed=sum(weekly['missing'].values()) or (0 if weekly['items'] else len(benchmark.ORDER))
        weekly['request_count']=library['daily']['shortage']+needed
    return render(request,'setup.html',dict(mode=mode,levels=LEVELS,targets=drills.TARGETS,scenes=SCENES,
        news_skills=drills.TARGETS,recommended=recommended,
        retries=len(retry_ids(request.user)),focus=initial.get('focus',''),source=initial.get('source','news'),
        target=initial.get('target',recommended.get('target',drills.TARGETS[0])),
        band=initial.get('level',recommended.get('level','2') if mode=='drill' else ''),
        skill=initial.get('skill','listening' if mode=='drill' else 'reading'), **library, **drills.capabilities()))


def advance(request,pk,action):
    # Serialize Next across devices in the single-process portal. Never hold a
    # database transaction while waiting for writing, speech or a checkpoint.
    with drills.generation_lock if action=='next' else nullcontext():
        exercise = None
        if action=='next':
            block = get_object_or_404(Activity,pk=pk,user=request.user)
            if request.POST.get('version')==str(block.version) and engine.needs_passage(block):
                st = block.state
                exercise = drills.generate(request.user,st['focus'],block.level,block.skill,
                    st['ai'],block.skill=='listening',previous=list(st['exercises'].values()))
        with transaction.atomic():
            a = get_object_or_404(Activity.objects.select_for_update(),pk=pk,user=request.user)
            if a.mode in ('assessment','simulation') and not settings.PRIVATE_TRAINING:
                raise Http404
            if benchmark.active(a) and (action=='interrupt' or
                    (request.method=='GET' and a.state.get('phase')=='playing')):
                benchmark.interrupt(a, 'The benchmark was interrupted.')
                a.version += 1
                a.save()
            elif engine.expire(a) or engine.close_outdated(a):
                messages.info(request,a.state.get('stop','Activity closed. Submitted answers are saved.'))
                a.version += 1
                a.save()
            elif request.method=='POST':
                if a.finished or request.POST.get('version')!=str(a.version):
                    return a,False
                engine.act(a,action,request.POST,next_exercise=exercise)
                a.version += 1
                a.save()
                return a,action=='play'
            return a,False


@login_required
@require_http_methods(['GET','POST'])
def practice(request,pk):
    if Activity.objects.filter(pk=pk, user=request.user, mode='ales').exists():
        return redirect('ales_session', pk=pk)
    try:
        a,deliver = advance(request,pk,request.POST.get('action'))
        if request.method=='POST' and not deliver:
            return redirect('practice',pk=pk)
        if a.finished:
            if a.classification=='interrupted':
                return render(request,'interrupted.html',dict(activity=a))
            if 'review' in request.GET:
                index = request.GET['review']
                if (not index.isascii() or not index.isdigit() or len(index)>2
                        or int(index)>=a.passages.filter(completed__isnull=False).count()):
                    raise Http404
                if a.mode=='simulation' and 'versions' not in a.state:
                    return render(request,'practice.html',dict(categories=CATEGORIES,activity=a,archived=True,**engine.legacy_review(a,int(index))))
                engine.review_at(a,int(index))
                return render(request,'practice.html',dict(categories=CATEGORIES,activity=a,archived=True,**engine.display(a)))
            return render(request,'report.html',dict(activity=a,**engine.report(a),**overview(request.user)))
        return render(request,'practice.html',dict(categories=CATEGORIES,activity=a,**engine.display(a,deliver)))
    except (engine.Invalid,drills.Unavailable,SessionFlowError) as exc:
        messages.error(request,str(exc))
        if request.method=='GET':
            return redirect('home')
        return redirect('practice',pk=pk)
    except (KeyError,ValueError,OSError):
        messages.error(request,'This recording or passage is unavailable. Your submitted answers are saved.')
        return redirect('home')
