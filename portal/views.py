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
from . import practice as engine, drills
from .ales import DIRECTORY
from .models import Activity, SavedDrill
from .progress import overview, timeline, NEWS_SKILLS, retry_ids


def asset(request,name):
    if name not in ('portal.css','portal.js'):
        raise Http404
    return FileResponse((settings.ROOT/'portal/assets'/name).open('rb'),
                        content_type='text/css' if name.endswith('css') else 'text/javascript')


@login_required
def home(request):
    active = Activity.objects.filter(user=request.user,finished=False).defer('state').order_by('-updated')
    return render(request,'home.html',dict(overview(request.user),active=active[:5]))


@login_required
def progress(request):
    rows = timeline(request.user)
    page = Paginator(rows,20).get_page(request.GET.get('page'))
    return render(request,'progress.html',dict(overview(request.user),page=page))


@login_required
@require_http_methods(['GET','POST'])
def setup(request,mode):
    if mode not in ('simulation','assessment','drill'):
        raise Http404
    if request.method=='POST':
        data = request.POST
        try:
            size = 1
            if mode=='drill' and 'saved' in data:
                saved = get_object_or_404(SavedDrill,user=request.user,pk=UUID(data['saved']))
                exercise,skill,ai = saved.exercise,'listening',saved.ai
            elif mode=='drill':
                # Network calls and usage reservations happen outside the activity transaction.
                if data.get('size','1') not in ('1',str(drills.BLOCK_SIZE)):
                    raise engine.Invalid('Choose one or five passages.')
                size = int(data.get('size','1'))
                skill,ai = data.get('skill'),bool(data.get('ai'))
                exercise = drills.generate(request.user,data.get('target'),data.get('level'),
                                           skill,ai,bool(data.get('spend')),previous=[] if size>1 else None)
            with transaction.atomic():
                if mode=='simulation':
                    a = engine.start_simulation(request.user,data)
                elif mode=='assessment' and 'after' in data:
                    block = get_object_or_404(Activity,user=request.user,pk=UUID(data['after']),mode='drill')
                    a = engine.followup(block)
                elif mode=='assessment':
                    a = engine.focused(request.user,data)
                else:
                    a = engine.start_drill(request.user,exercise,skill,ai,size)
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
        saved = SavedDrill.objects.filter(user=request.user).order_by('-created')
        library = dict(saved=Paginator(saved,10).get_page(request.GET.get('page')),
                       single=initial.get('size')=='1',**drills.budget())
    return render(request,'setup.html',dict(mode=mode,levels=LEVELS,targets=drills.TARGETS,scenes=SCENES,
        news_skills=NEWS_SKILLS.values(),available=engine.private_available(),recommended=recommended,
        ales=settings.PRIVATE_TRAINING and DIRECTORY.is_dir(),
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
            if a.mode=='assessment' and not settings.PRIVATE_TRAINING:
                raise Http404
            if engine.expire(a):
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
    try:
        a,deliver = advance(request,pk,request.POST.get('action'))
        if request.method=='POST' and not deliver:
            return redirect('practice',pk=pk)
        if a.finished:
            if (a.mode=='assessment' or 'exercises' in a.state) and 'review' in request.GET:
                index = request.GET['review']
                if (not index.isascii() or not index.isdigit() or len(index)>2
                        or int(index)>=a.passages.filter(completed__isnull=False).count()):
                    raise Http404
                engine.review_at(a,int(index))
                return render(request,'practice.html',dict(activity=a,archived=True,**engine.display(a)))
            return render(request,'report.html',dict(activity=a,**engine.report(a),**overview(request.user)))
        return render(request,'practice.html',dict(activity=a,**engine.display(a,deliver)))
    except (engine.Invalid,drills.Unavailable,SessionFlowError) as exc:
        messages.error(request,str(exc))
        if request.method=='GET':
            return redirect('home')
        return redirect('practice',pk=pk)
    except (KeyError,ValueError,OSError):
        messages.error(request,'This recording or passage is unavailable. Your submitted answers are saved.')
        return redirect('home')
