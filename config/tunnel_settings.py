"""Production settings for Gunicorn bound to loopback behind Cloudflare Tunnel."""

import re

from .settings import *  # noqa: F403

hostname = os.environ.get("XUONG_PUBLIC_HOST", "").strip().lower()
if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)+", hostname):
    raise ImproperlyConfigured("XUONG_PUBLIC_HOST phải là tên miền HTTPS, không kèm giao thức hoặc đường dẫn.")

DEBUG = False
ALLOWED_HOSTS = [hostname]
CSRF_TRUSTED_ORIGINS = [f"https://{hostname}"]
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 3600

MIDDLEWARE = [MIDDLEWARE[0], "whitenoise.middleware.WhiteNoiseMiddleware", *MIDDLEWARE[1:]]
