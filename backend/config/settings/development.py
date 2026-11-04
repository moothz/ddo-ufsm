from .base import *
DEBUG = config('DEBUG', default=True, cast=bool)

# Em desenvolvimento, permite hosts locais e de containers
ALLOWED_HOSTS = config(
    'ALLOWED_HOSTS',
    default='localhost,127.0.0.1,backend,nginx,0.0.0.0',
    cast=Csv()
)

# Email em console se SMTP não estiver configurado para dev
if not EMAIL_HOST_PASSWORD:
    EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
