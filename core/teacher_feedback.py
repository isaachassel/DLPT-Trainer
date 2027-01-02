"""Teacher comments are durable editorial suggestions, never item approvals."""
import hashlib
import json
import os
from uuid import UUID

import httpx

ENDPOINT = 'https://isaachassel.com/wp-json/dlpt-review/v1/feedback'
CATEGORIES = ['General feedback', 'Passage or transcript', 'Audio', 'Question wording',
              'Answer key or explanation', 'Difficulty', 'Source or attribution']
RECOMMENDATIONS = ['Needs correction', 'Looks good', 'Unsure']


class FeedbackUnavailable(Exception):
    """Submission was not acknowledged; keep the form and retry identifier."""


def descriptor(item):
    # Bind comments to the exact reviewed content, including its questions/audio.
    snapshot = {'passage': item.passage.model_dump(mode='json'),
                'questions': [q.model_dump(mode='json') for q in item.questions],
                'audio_sha256': item.audio_sha256}
    digest = hashlib.sha256(json.dumps(snapshot, ensure_ascii=False, sort_keys=True,
                                      separators=(',', ':')).encode()).hexdigest()
    return {'item_id': item.id, 'content_version': item.content_version,
            'content_sha256': digest, 'language': item.passage.language,
            'skill': item.passage.skill,
            'questions': {q.id: f'Question {n}: {q.stem_en}' for n, q in enumerate(item.questions, 1)}}


def make_feedback(catalog, item_id, question_id, category, recommendation, comment, reviewer, submission_id):
    if item_id not in catalog:
        raise ValueError('Choose a passage before sending feedback.')
    item = catalog[item_id]
    info = descriptor(item)
    if question_id != 'passage' and question_id not in info['questions']:
        raise ValueError('Choose the passage or one of its questions.')
    if category not in CATEGORIES or recommendation not in RECOMMENDATIONS:
        raise ValueError('Choose a feedback category and recommendation.')
    if not isinstance(comment, str) or not 5 <= len(comment.strip()) <= 3000:
        raise ValueError('Please enter feedback between 5 and 3,000 characters.')
    if not isinstance(reviewer, str) or len(reviewer.strip()) > 80:
        raise ValueError('Please keep the optional name or initials within 80 characters.')
    try:
        identifier = str(UUID(submission_id))
        if identifier != submission_id:
            raise ValueError()
    except (ValueError, TypeError, AttributeError):
        raise ValueError('Please reselect the passage before sending feedback.') from None
    info.pop('questions')
    return {**info, 'submission_id': identifier, 'target': question_id, 'category': category,
            'recommendation': recommendation, 'comment': comment.strip(), 'reviewer': reviewer.strip()}


def send_feedback(payload, *, transport=None):
    """Acknowledge only a successful durable save. No disk fallback on hosted Spaces."""
    endpoint = os.getenv('TEACHER_FEEDBACK_URL', ENDPOINT)
    try:
        with httpx.Client(timeout=20, follow_redirects=False, transport=transport) as client:
            response = client.post(endpoint, json=payload)
        response.raise_for_status()
        result = response.json()
        if result.get('saved') is not True or result.get('submission_id') != payload['submission_id']:
            raise ValueError('Invalid receipt')
    except (httpx.HTTPError, ValueError, TypeError, AttributeError):
        # Never expose HTML error bodies, networking details or supplied comments.
        raise FeedbackUnavailable('Feedback was not confirmed saved. Your text is still here; please retry. '
                                  'If the problem continues, copy your feedback before leaving this page.') from None
    return payload['submission_id']


def save_local_feedback(payload, directory=None):
    """Local preview never sends development comments to the production inbox."""
    from pathlib import Path
    import sqlite3
    from .preset_bank import ROOT
    directory=directory or ROOT/'storage/teacher_feedback'
    directory.mkdir(parents=True,exist_ok=True)
    identifier=str(UUID(payload['submission_id']))
    encoded=json.dumps(payload,ensure_ascii=False,sort_keys=True)
    with sqlite3.connect(directory/'feedback.sqlite3') as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS feedback (id TEXT PRIMARY KEY, payload TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)')
        previous=conn.execute('SELECT payload FROM feedback WHERE id=?',(identifier,)).fetchone()
        if previous and previous[0]!=encoded:
            raise ValueError('Submission changed; reselect the passage before retrying')
        conn.execute('INSERT OR IGNORE INTO feedback (id,payload) VALUES (?,?)',(identifier,encoded))
    return identifier
