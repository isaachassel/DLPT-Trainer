import uuid
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class Learner(AbstractUser):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True)


class ArticleConnection(models.Model):
    """One write-only browser per learner. Pending requests expire in ten minutes."""
    browser = models.CharField(primary_key=True, max_length=64)
    challenge = models.CharField(max_length=64, unique=True, null=True)
    user = models.OneToOneField(Learner, null=True, on_delete=models.CASCADE)
    expires = models.DateTimeField(db_index=True)


class Article(models.Model):
    """Personal reading, deliberately separate from the validated content catalog."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(Learner, on_delete=models.CASCADE)
    record = models.JSONField()
    tokens = models.JSONField()
    created = models.DateTimeField(auto_now_add=True)
    answers = models.JSONField(default=list)
    completed = models.DateTimeField(null=True)
    archived = models.BooleanField(default=False)

    class Meta:
        ordering = ['-created']


class Challenge(models.Model):
    address_key = models.CharField(max_length=64, primary_key=True)
    digest = models.CharField(max_length=64)
    expires = models.DateTimeField()
    attempts = models.PositiveIntegerField(default=0)


class Limit(models.Model):
    key = models.CharField(max_length=64, primary_key=True)
    used = models.PositiveIntegerField(default=0)
    until = models.DateTimeField(db_index=True)


class ProviderUse(models.Model):
    """Durable rolling-window reservations, including uncertain provider failures."""
    created = models.DateTimeField(default=timezone.now, db_index=True)
    writing = models.PositiveIntegerField(default=0)
    characters = models.PositiveIntegerField(default=0)


class SavedDrill(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(Learner, on_delete=models.CASCADE)
    recording = models.CharField(max_length=64)
    exercise = models.JSONField()
    ai = models.BooleanField()
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['user','recording'], name='one_copy_per_recording')]


class Activity(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(Learner, on_delete=models.CASCADE)
    mode = models.CharField(max_length=20)
    language = models.CharField(max_length=8)
    skill = models.CharField(max_length=12)
    level = models.CharField(max_length=4)
    label = models.CharField(max_length=120)
    state = models.JSONField(default=dict)
    version = models.PositiveIntegerField(default=0)
    finished = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)


class PassageLog(models.Model):
    """One exposure per delivered passage, including incomplete attempts."""
    activity = models.ForeignKey(Activity, related_name='passages', on_delete=models.CASCADE)
    passage = models.CharField(max_length=200)
    family = models.CharField(max_length=200)
    level = models.CharField(max_length=4)
    label = models.CharField(max_length=150)
    results = models.JSONField(default=list)
    created = models.DateTimeField(auto_now_add=True)
    completed = models.DateTimeField(null=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['activity','passage'],name='one_passage_per_activity')]


class SourceVersion(models.Model):
    """Immutable private content snapshot. Only active and status change."""
    digest = models.CharField(max_length=64,primary_key=True)
    content = models.CharField(max_length=200,db_index=True)
    family = models.CharField(max_length=200,db_index=True)
    collection = models.CharField(max_length=120)
    role = models.CharField(max_length=24)
    skill = models.CharField(max_length=16)
    level = models.CharField(max_length=12)
    record = models.JSONField()
    tokens = models.JSONField(default=list)
    audio = models.CharField(max_length=64,blank=True)
    status = models.CharField(max_length=40,default='pending')
    active = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)


class Exposure(models.Model):
    user = models.ForeignKey(Learner,on_delete=models.PROTECT)
    attempt = models.ForeignKey(Activity,null=True,on_delete=models.PROTECT)
    content = models.CharField(max_length=200)
    family = models.CharField(max_length=200)
    version = models.CharField(max_length=64,blank=True)
    activity = models.CharField(max_length=24)
    kind = models.CharField(max_length=32)
    tokens = models.JSONField(default=list)
    first = models.DateTimeField(default=timezone.now)
    last = models.DateTimeField(default=timezone.now)
    plays = models.PositiveIntegerField(default=0)

    class Meta:
        indexes = [models.Index(fields=['user','family'],name='portal_seen_family')]


class Validation(models.Model):
    version = models.CharField(max_length=64,db_index=True)
    question = models.CharField(max_length=200)
    status = models.CharField(max_length=32)
    detail = models.JSONField()
    created = models.DateTimeField(auto_now_add=True)


class Problem(models.Model):
    log = models.ForeignKey(PassageLog,on_delete=models.PROTECT)
    question = models.CharField(max_length=200)
    version = models.CharField(max_length=64,db_index=True)
    category = models.CharField(max_length=80)
    comment = models.TextField(blank=True)
    snapshot = models.JSONField()
    created = models.DateTimeField(auto_now_add=True)


class Ruling(models.Model):
    version = models.CharField(max_length=64,db_index=True)
    question = models.CharField(max_length=200)
    status = models.CharField(max_length=32)
    reviewer = models.ForeignKey(Learner,on_delete=models.PROTECT)
    note = models.TextField()
    created = models.DateTimeField(auto_now_add=True)
