"""Host normalization for the loopback-only origin behind Workers VPC."""

from django.conf import settings
from django.http import HttpResponseBadRequest


def use_worker_host(get_response):
    def middleware(request):
        host = request.META.get("HTTP_X_XUONG_EXTERNAL_HOST")
        if host not in settings.ALLOWED_HOSTS:
            return HttpResponseBadRequest()
        request.META["HTTP_HOST"] = host
        return get_response(request)

    return middleware
