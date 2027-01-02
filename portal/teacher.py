"""Only the existing, publicly reviewable Russian collection belongs on this screen."""
import base64
from pathlib import Path
from uuid import uuid4

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse
from django.shortcuts import redirect,render
from django.urls import reverse

from core import teacher_feedback as fb
from core.teacher_preview import load_catalog,select_review
from .security import reserve
from .integrity import observe,tokens


@login_required
def teacher(request):
    catalog = {k:i for k,i in load_catalog().items() if i.passage.language=='ru'}
    key = request.GET.get('item')
    ctx = dict(catalog=catalog,categories=fb.CATEGORIES,verdicts=fb.RECOMMENDATIONS,nonce=str(uuid4()))
    if key:
        if key not in catalog:
            raise Http404
        content,path,_ = select_review(key,catalog)
        item=catalog[key]
        if request.method=='POST' and request.POST.get('preview_play') and path:
            observe(request.user,key,item.passage.family_id,'preview_play',plays=1)
            return HttpResponse(status=204)
        observe(request.user,key,item.passage.family_id,'teacher_preview',links=tokens(dict(
            id=key,body=item.passage.passage_ru,audio={'sha256':item.audio_sha256},
            source=item.authoring_record.get('source',{}))))
        ctx.update(key=key,content=content,questions=fb.descriptor(catalog[key])['questions'],
                   audio=base64.b64encode(Path(path).read_bytes()).decode() if path else '')
    if request.method=='POST':
        data=request.POST
        try:
            if not reserve([(f'feedback:{request.user.pk}',30,1)]):
                raise ValueError('Please wait before submitting more comments.')
            payload = fb.make_feedback(catalog,key,data.get('target'),data.get('category'),
                                       data.get('verdict'),data.get('comment'),request.user.username,data.get('nonce'))
            fb.save_local_feedback(payload,settings.DATA/'teacher')
        except ValueError as error:
            messages.error(request,str(error))
        else:
            messages.success(request,'Editorial feedback saved for the project owner.')
            return redirect(reverse('teacher')+'?item='+key)
    return render(request,'teacher.html',ctx)
