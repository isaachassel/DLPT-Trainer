import json
from uuid import uuid4

import httpx
import pytest

from core.teacher_feedback import descriptor, make_feedback, send_feedback, FeedbackUnavailable
from core.teacher_preview import load_catalog
from core.preset_bank import MANIFEST
from scripts.prepare_teacher_preview import prepare


@pytest.fixture
def catalog():
    prepare()
    return load_catalog()


def payload(catalog, **changes):
    args = dict(catalog=catalog, item_id='zh-r-schools', question_id='passage', category='General feedback',
                recommendation='Needs correction', comment='Please check the wording of this question.', reviewer='AB',
                submission_id=str(uuid4()))
    args.update(changes)
    return make_feedback(**args)


def test_exact_content_and_question_binding_without_bank_mutation(catalog):
    before = MANIFEST.read_bytes()
    item = catalog['zh-r-schools']
    result = payload(catalog, question_id=item.questions[1].id, comment='请核对这个问题。')
    assert result['target'] == item.questions[1].id
    assert result['content_version'] == item.content_version
    assert result['content_sha256'] == descriptor(item)['content_sha256']
    changed = item.model_copy(deep=True)
    changed.questions[1].stem_en += ' Revised.'
    assert descriptor(changed)['content_sha256'] != result['content_sha256']
    assert MANIFEST.read_bytes() == before
    assert item.review.status == 'draft'


@pytest.mark.parametrize('changes', [
    {'item_id':'../../.env'}, {'question_id':'other-passage-q1'}, {'category':'approve'},
    {'recommendation':'approved'}, {'comment':'  '}, {'comment':'x'*3001},
    {'reviewer':'x'*81}, {'submission_id':'invalid'},
])
def test_invalid_feedback_rejected_before_network(catalog, changes):
    with pytest.raises(ValueError):
        payload(catalog, **changes)


def test_confirmed_receipt_and_no_implicit_redirect(catalog):
    data = payload(catalog)
    requests = []
    def receive(request):
        requests.append(json.loads(request.content))
        return httpx.Response(200, json={'saved':True, 'submission_id':data['submission_id']})
    assert send_feedback(data, transport=httpx.MockTransport(receive)) == data['submission_id']
    assert requests == [data]


@pytest.mark.parametrize('status,body', [(503,{}),(429,{}),(302,{}),(200,{'saved':False}),
                                       (200,{'saved':True,'submission_id':'wrong-id'})])
def test_no_false_success_on_failed_or_wrong_receipt(catalog, status, body):
    data = payload(catalog)
    with pytest.raises(FeedbackUnavailable, match='not confirmed saved'):
        send_feedback(data, transport=httpx.MockTransport(lambda _:httpx.Response(status,json=body)))


def test_network_failure_does_not_expose_details_or_discard_payload(catalog):
    data = payload(catalog)
    original = dict(data)
    def fail(request):
        raise httpx.ConnectError('private transport details', request=request)
    with pytest.raises(FeedbackUnavailable) as exc:
        send_feedback(data, transport=httpx.MockTransport(fail))
    assert 'private transport details' not in str(exc.value)
    assert data == original


def test_plugin_inventory_matches_deployed_content(catalog):
    import zipfile
    from scripts.package_teacher_feedback import build
    with zipfile.ZipFile(build()) as bundle:
        manifest = json.loads(bundle.read('dlpt-teacher-feedback/catalog.json'))
        assert manifest['items'] == {key:descriptor(item) for key,item in catalog.items()}
        assert len(manifest['items']) == 24
