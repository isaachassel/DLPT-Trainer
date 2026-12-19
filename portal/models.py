import uuid
from django.contrib.auth.models import AbstractUser
from django.db import models


class Learner(AbstractUser):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True)


class Challenge(models.Model):
    address_key = models.CharField(max_length=64, primary_key=True)
    digest = models.CharField(max_length=64)
    expires = models.DateTimeField()
    attempts = models.PositiveIntegerField(default=0)


class Limit(models.Model):
    key = models.CharField(max_length=64, primary_key=True)
    used = models.PositiveIntegerField(default=0)
    until = models.DateTimeField(db_index=True)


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
