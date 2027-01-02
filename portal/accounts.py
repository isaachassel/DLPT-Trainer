"""Email proof precedes account creation. Recovery never signs the user in."""
from datetime import timedelta
from smtplib import SMTPException
import secrets

from django import forms
from django.conf import settings
from django.contrib import messages
from django.http import Http404
from django.contrib.auth import authenticate, login, logout, password_validation
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.crypto import constant_time_compare
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_POST

from .models import Challenge, Learner
from .security import protected, reserve


class Address(forms.Form):
    email = forms.EmailField(max_length=254)


class SignIn(forms.Form):
    username = forms.CharField(max_length=40, widget=forms.TextInput(attrs={'autocomplete':'username'}))
    password = forms.CharField(strip=False, max_length=256,
                               widget=forms.PasswordInput(attrs={'autocomplete':'current-password'}))


class Finish(forms.Form):
    code = forms.RegexField(r'^[0-9]{8}$', label='Eight-digit code', widget=forms.TextInput(
        attrs={'autocomplete':'one-time-code','inputmode':'numeric','maxlength':8}))
    username = forms.RegexField(r'^[a-zA-Z0-9_.-]{3,40}$',help_text='3–40 letters, digits, dots, hyphens or underscores.')
    password = forms.CharField(strip=False, max_length=256, label='New password', help_text='Use at least 12 characters.',
                               widget=forms.PasswordInput(attrs={'autocomplete':'new-password'}))
    confirm = forms.CharField(strip=False, max_length=256, label='Confirm password',
                              widget=forms.PasswordInput(attrs={'autocomplete':'new-password'}))

    def clean(self):
        data = super().clean()
        if data.get('password') != data.get('confirm'):
            self.add_error('confirm','The passwords must match.')
        return data


def issue(email, purpose):
    key = protected('address', purpose + ':' + email)
    code = f'{secrets.randbelow(100_000_000):08d}'
    exists = Learner.objects.filter(email=email,is_active=True).exists()
    valid = (purpose == 'register') != exists
    if valid:
        Challenge.objects.update_or_create(address_key=key, defaults={
            'digest':protected(key,code),'expires':timezone.now()+timedelta(minutes=10),'attempts':0})
        action = 'create your account' if purpose == 'register' else 'reset your password'
        body = f'Enter {code} to {action}. This code expires in 10 minutes.'
    else:
        body = ('This email already has an account. Use password recovery to regain access.'
                if exists else 'There is no account for this email. You can create one from the sign-in page.')
    send_mail('Language practice account request',
              body+'\n\nIf you did not request this, you can ignore this message.',
              settings.DEFAULT_FROM_EMAIL,[email])


@transaction.atomic
def complete(form, email, purpose):
    data = form.cleaned_data
    key = protected('address', purpose + ':' + email)
    challenge = Challenge.objects.select_for_update().filter(address_key=key,expires__gt=timezone.now(),
                                                             attempts__lt=5).first()
    if not challenge or not constant_time_compare(challenge.digest,protected(key,data['code'])):
        if challenge:
            challenge.attempts += 1
            challenge.save(update_fields=['attempts'])
        form.add_error('code','Invalid or expired code. Request a new one if needed.')
        return False
    if purpose == 'register':
        user = Learner(username=data['username'].lower(),email=email)
        if Learner.objects.filter(username=user.username).exists():
            form.add_error('username','Choose a different username.')
            return False
    else:
        user = Learner.objects.select_for_update().filter(email=email,is_active=True).first()
        if not user:
            form.add_error('code','Request a new code.')
            return False
    try:
        password_validation.validate_password(data['password'],user)
    except forms.ValidationError as exc:
        form.add_error('password',exc)
        return False
    user.set_password(data['password'])
    user.save()
    Challenge.objects.filter(address_key__in=[protected('address',p+':'+email)
                                             for p in ('register','reset')]).delete()
    return True


@sensitive_post_parameters()
def account(request, purpose):
    if settings.SIGN_IN_ONLY and purpose != 'login':
        raise Http404
    if request.user.is_authenticated:
        return redirect('home')
    post = request.POST if request.method == 'POST' else None
    ip = request.META.get('REMOTE_ADDR','')
    pending = request.session.get('pending',{})
    email = pending.get('email') if pending.get('purpose') == purpose else None
    if purpose == 'login':
        title,button = 'Welcome back','Sign in'
        form = SignIn(post)
        if form.is_valid():
            name = form.cleaned_data['username'].lower()
            if not reserve([('login-ip:'+ip,50,1),('login-name:'+name,12,1)]):
                form.add_error(None,'Too many sign-in attempts. Try again in 15 minutes.')
            else:
                user = authenticate(request,username=name,password=form.cleaned_data['password'])
                if user and (not settings.OWNER or str(user.pk) == settings.OWNER):
                    request.session.pop('pending',None)
                    login(request,user)
                    if settings.PRIVATE_TRAINING and request.GET.get('next') == '/articles/':
                        return redirect('articles')
                    return redirect('home')
                form.add_error(None,'Check your username and password.')
    elif email and not (post is not None and 'restart' in post):
        title,button = ('Verify your email','Create account') if purpose=='register' else ('Choose a new password','Reset password')
        form = Finish(post)
        if purpose=='reset':
            form.fields.pop('username')
        if form.is_valid():
            try:
                if complete(form,email,purpose):
                    request.session.flush()
                    messages.success(request,'Your account is ready. Sign in with your username.' if purpose=='register'
                                     else 'Password updated. Sign in again on each device.')
                    return redirect('login')
            except IntegrityError:
                form.add_error(None,'That account already exists. Try signing in.')
    else:
        if post is not None and 'restart' in post:
            request.session.pop('pending',None)
            return redirect(purpose)
        title = 'Create your account' if purpose=='register' else 'Recover your account'
        button = 'Send code'
        form = Address(post)
        if form.is_valid():
            address = form.cleaned_data['email'].lower()
            if not reserve([('mail-ip:'+ip,15,1),('mail:'+address,4,1),('mail-global',100,1)]):
                form.add_error(None,'Too many code requests. Try again in 15 minutes.')
            else:
                try:
                    issue(address,purpose)
                except (SMTPException,OSError):
                    form.add_error(None,'Email could not be sent. Try again later.')
                else:
                    request.session['pending'] = {'purpose':purpose,'email':address}
                    return redirect(purpose)
    return render(request,'access.html',dict(form=form,title=title,button=button,purpose=purpose,
                                             pending=email if purpose!='login' else None,local_mail=settings.FILE_MAIL,
                                             closed=settings.SIGN_IN_ONLY))


@require_POST
def sign_out(request):
    logout(request)
    return redirect('login')
