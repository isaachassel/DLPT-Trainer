"""Extra listening benchmark review, independent of ordinary practice approval."""
import json
from typing import Annotated, Literal

from django.db import transaction
from pydantic import Field, StringConstraints

from core.russian_catalog import require
from . import integrity
from .models import Validation
from .quality import Check

POLICY = 'weekly-news-1'
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class Option(Check):
    plausible: bool
    reason: Text


class Question(Check):
    needs_audio: bool
    reason: Text
    choices: dict[Literal['A','B','C','D'], Option] = Field(min_length=4)


class Cold(Check):
    reviewer: Text
    unfamiliar_event: bool
    no_cross_clues: bool
    questions: list[Question] = Field(min_length=2, max_length=2)


class Evidence(Check):
    realistic_alternatives: bool
    requires_recording: bool
    deciding_detail: Text


class Editor(Check):
    reviewer: Text
    obscure_news: bool
    familiarity_reason: Text
    # The editor has the full source and must identify the decisive detail twice.
    questions: list[Evidence] = Field(min_length=2, max_length=2)


class Review(Check):
    ticket: Text
    cold: Cold
    editor: Editor

    def passes(self):
        return (self.editor.obscure_news and self.cold.unfamiliar_event and self.cold.no_cross_clues
                and all(q.realistic_alternatives and q.requires_recording for q in self.editor.questions)
                and all(q.needs_audio and all(o.plausible for o in q.choices.values())
                        for q in self.cold.questions))


def ticket(v):
    return integrity.fingerprint([POLICY, v.pk])


def prompts(v):
    return [dict(stem=q['stem'], choices={o['id']:o['text'] for o in q['options']})
            for q in v.record['questions']]


def packets(versions, folder):
    cold = dict(instructions=(
        'Use only the two questions together. No research, audio, source or key. Think like a '
        'moderately informed adult. Flag familiar stories, cross-clues and anything answerable '
        'from ordinary knowledge, wording or elimination. For each choice explain why it could '
        'happen or why you would discount it. Watch for sweeping claims, unlikely actors, '
        'impossible timelines and giveaway absolutes. Set doubtful checks to false. '
        'Fill each response with your name, booleans and specific reasons.'), items={})
    editor = dict(instructions=(
        'Check the actual report and source. Reject widely recognized events even if the '
        'specific question is obscure. Explain why an informed general listener would or would '
        'not know this story. For each question confirm all options fit the real situation '
        'and only the audio distinguishes the key. Identify the deciding detail and explain '
        'the near misses. Set doubtful checks to false.'), items={})
    for v in versions:
        require(v.collection == 'independent_news' and len(v.record['questions']) == 2,
                'Use a package of two-question independent news clips')
        # Never copy question IDs, content metadata, evidence or option annotations here.
        questions = prompts(v)
        cold['items'][ticket(v)] = dict(prompts=questions, response=dict(
            reviewer='', unfamiliar_event=None, no_cross_clues=None,
            questions=[dict(needs_audio=None, reason='', choices={
                k:dict(plausible=None, reason='') for k in 'ABCD'}) for _ in questions]))
        editor['items'][ticket(v)] = dict(content=v.content, response=dict(
            reviewer='', obscure_news=None, familiarity_reason='',
            questions=[dict(realistic_alternatives=None, requires_recording=None, deciding_detail='')
                       for _ in questions]))
    folder.mkdir(parents=True, exist_ok=False)
    for name, data in [('cold', cold), ('editor', editor)]:
        with (folder / (name+'.json')).open('x', encoding='utf8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)


def decisions():
    return Validation.objects.filter(status='weekly_review', question='', detail__policy=POLICY)


def approved(pool):
    passed = set(decisions().filter(version__in=[v.pk for v in pool], detail__passed=True)
                 .values_list('version', flat=True))
    return [v for v in pool if v.collection == 'independent_news' and v.pk in passed]


def practice_pool(pool):
    """Keep reserved recordings out of all practice paths, including filtered sessions."""
    reserved = {v.pk for v in approved(pool)}
    return [v for v in pool if v.pk not in reserved and not v.record.get('weekly_only')]


@transaction.atomic
def record(v, data):
    review = Review.model_validate(data)
    require(v.collection == 'independent_news' and integrity.current(v) and
            len(v.record['questions']) == 2 and review.ticket == ticket(v), 'Stale or ineligible weekly review')
    signs = {row.question:row.detail for row in Validation.objects.filter(version=v.pk,status='signoff')}
    require(set(signs) == {q['id'] for q in v.record['questions']}, 'Missing ordinary reviews')
    cold = review.cold.reviewer.casefold()
    editor = review.editor.reviewer.casefold()
    for sign in signs.values():
        solver = sign['solver'].strip().casefold()
        require(cold not in (editor, solver, sign['editor'].strip().casefold()) and editor != solver,
                'A fresh no-audio reviewer and separate editor are required')
    detail = dict(policy=POLICY, passed=review.passes(), review=review.model_dump())
    prior, _ = decisions().get_or_create(version=v.pk, question='', status='weekly_review',
                                         defaults={'detail':detail})
    require(prior.detail == detail, 'Conflicting weekly review. Revise the item before resubmitting.')
    return detail['passed']


@transaction.atomic
def collect(versions, folder):
    cold, editor = [json.loads((folder / (name+'.json')).read_bytes())['items']
                    for name in ('cold', 'editor')]
    require(set(cold) == set(editor) == {ticket(v) for v in versions}, 'Weekly review tickets do not match')
    require(all(cold[ticket(v)]['prompts'] == prompts(v) and editor[ticket(v)]['content'] == v.content
                for v in versions), 'Weekly review prompts changed')
    return sum(record(v, dict(ticket=ticket(v), cold=cold[ticket(v)]['response'],
                              editor=editor[ticket(v)]['response'])) for v in versions)
