from datetime import timedelta
from django.db import transaction
from django.conf import settings
from django.http import HttpResponseForbidden
from django.utils import timezone
from django.utils.crypto import salted_hmac
from django.utils.cache import add_never_cache_headers

from .models import Limit


class PrivatePages:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        add_never_cache_headers(response)
        response['Content-Security-Policy'] = (
            "default-src 'self'; media-src 'self' data:; object-src 'none'; base-uri 'none'; "
            "form-action 'self'; frame-ancestors 'none'; style-src 'self' 'unsafe-inline'")
        return response

    def process_view(self, request, view, args, kwargs):
        if settings.OWNER and request.user.is_authenticated and str(request.user.pk) != settings.OWNER:
            return HttpResponseForbidden()


def protected(domain, value):
    return salted_hmac(domain, value, algorithm='sha256').hexdigest()


@transaction.atomic
def reserve(limits, seconds=900):
    """Serialize reservations across workers, including paid generation calls."""
    now = timezone.now()
    Limit.objects.filter(until__lte=now).delete()
    counters = []
    for name, limit, amount in limits:
        row, _ = Limit.objects.select_for_update().get_or_create(
            key=protected('limit', name), defaults={'until':now+timedelta(seconds=seconds)})
        if row.used + amount > limit:
            return False
        counters.append((row, amount))
    for row, amount in counters:
        row.used += amount
        row.save(update_fields=['used'])
    return True
