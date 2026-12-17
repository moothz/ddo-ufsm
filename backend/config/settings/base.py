import os
from datetime import timedelta
from pathlib import Path
from celery.schedules import crontab
from decouple import config, Csv

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent.parent

SECRET_KEY = config('SECRET_KEY', default='django-insecure-default-dev-key-change-in-prod')

DEBUG = config('DEBUG', default=False, cast=bool)

ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1,backend,nginx', cast=Csv())
USE_X_FORWARDED_HOST = True
USE_X_FORWARDED_PORT = True

# Application definition
DJANGO_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
]

THIRD_PARTY_APPS = [
    'rest_framework',
    'rest_framework_simplejwt',
    'rest_framework_simplejwt.token_blacklist',
    'corsheaders',
    'storages',
    'django_celery_beat',
    'auditlog',
]

LOCAL_APPS = [
    'apps.accounts',
    'apps.obras',
    'apps.diarios',
    'apps.medicoes',
    'apps.orcamentos',
    'apps.cronogramas',
    'apps.vistorias',
    'apps.colaboradores',
    'apps.notificacoes',
    'apps.relatorios',
    'apps.auditoria',
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'auditlog.middleware.AuditlogMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'
ASGI_APPLICATION = 'config.asgi.application'

# Database configuration
DB_NAME = config('DB_NAME', default='ddo_ufsm')
DB_USER = config('DB_USER', default='ddo_user')
DB_PASSWORD = config('DB_PASSWORD', default='ddo_password_secret')
DB_HOST = config('DB_HOST', default='db')
DB_PORT = config('DB_PORT', default='5432')

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': DB_NAME,
        'USER': DB_USER,
        'PASSWORD': DB_PASSWORD,
        'HOST': DB_HOST,
        'PORT': DB_PORT,
    }
}

# Redis / Cache configuration
REDIS_URL = config('REDIS_URL', default='redis://redis:6379/0')

CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': REDIS_URL,
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
        }
    }
}

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Custom User Model and Auth Backends
AUTH_USER_MODEL = 'accounts.Usuario'

AUTHENTICATION_BACKENDS = [
    'apps.accounts.backends.MultiLoginBackend',
    'django.contrib.auth.backends.ModelBackend',
]

# Internationalization
LANGUAGE_CODE = 'pt-br'
TIME_ZONE = config('TIME_ZONE', default='America/Sao_Paulo')
USE_I18N = True
USE_TZ = True

# Identidade Institucional (defaults iniciais usados na criação da ConfiguracaoSistema e no Django Admin)
INSTITUICAO_NOME = config('INSTITUICAO_NOME', default='Universidade Federal de Santa Maria')
INSTITUICAO_SIGLA = config('INSTITUICAO_SIGLA', default='UFSM')
ORGAO_NOME = config('ORGAO_NOME', default='Pró-Reitoria de Infraestrutura')
ORGAO_SIGLA = config('ORGAO_SIGLA', default='PROINFRA')
SETOR_NOME = config('SETOR_NOME', default='')
INSTITUICAO_CAMPUS_PADRAO = config('INSTITUICAO_CAMPUS_PADRAO', default='')
SISTEMA_NOME = config('SISTEMA_NOME', default='Controle de Obras')
COR_PRIMARIA = config('COR_PRIMARIA', default='#21376b')
SITE_URL = config('SITE_URL', default='')

# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [
    d for d in [BASE_DIR / 'static'] if d.exists()
]

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Storage S3 Local (RustFS)
S3_STORAGE_ENDPOINT = config(
    'S3_STORAGE_ENDPOINT',
    default=config('STORAGE_ENDPOINT', default=config('MINIO_ENDPOINT', default='http://rustfs:9000'))
)
S3_STORAGE_ACCESS_KEY = config(
    'S3_STORAGE_ACCESS_KEY',
    default=config('STORAGE_ACCESS_KEY', default=config('MINIO_ACCESS_KEY', default='s3localadmin'))
)
S3_STORAGE_SECRET_KEY = config(
    'S3_STORAGE_SECRET_KEY',
    default=config('STORAGE_SECRET_KEY', default=config('MINIO_SECRET_KEY', default='s3localadmin'))
)
S3_STORAGE_BUCKET = config(
    'S3_STORAGE_BUCKET',
    default=config('STORAGE_BUCKET', default=config('MINIO_BUCKET', default='ddo-ufsm'))
)
S3_STORAGE_PUBLIC_URL = config(
    'S3_STORAGE_PUBLIC_URL',
    default=config('STORAGE_PUBLIC_URL', default=config('MINIO_PUBLIC_URL', default='/s3/'))
)

# Aliases de compatibilidade
STORAGE_ENDPOINT = S3_STORAGE_ENDPOINT
STORAGE_ACCESS_KEY = S3_STORAGE_ACCESS_KEY
STORAGE_SECRET_KEY = S3_STORAGE_SECRET_KEY
STORAGE_BUCKET = S3_STORAGE_BUCKET
STORAGE_PUBLIC_URL = S3_STORAGE_PUBLIC_URL

AWS_S3_ENDPOINT_URL = S3_STORAGE_ENDPOINT
AWS_ACCESS_KEY_ID = S3_STORAGE_ACCESS_KEY
AWS_SECRET_ACCESS_KEY = S3_STORAGE_SECRET_KEY
AWS_STORAGE_BUCKET_NAME = S3_STORAGE_BUCKET
AWS_S3_FILE_OVERWRITE = False
AWS_QUERYSTRING_AUTH = True
AWS_QUERYSTRING_EXPIRE = 3600
AWS_DEFAULT_ACL = None
AWS_S3_SIGNATURE_VERSION = 's3v4'

# Configurações de Backup Local e Remoto Off-Site (Cloudflare R2 / Backblaze B2 / AWS S3)
LOCAL_BACKUP_RETENTION_DAYS = config('LOCAL_BACKUP_RETENTION_DAYS', default=7, cast=int)
REMOTE_BACKUP_ENABLED = config('REMOTE_BACKUP_ENABLED', default=False, cast=bool)
REMOTE_BACKUP_S3_ENDPOINT = config('REMOTE_BACKUP_S3_ENDPOINT', default='')
REMOTE_BACKUP_S3_ACCESS_KEY = config('REMOTE_BACKUP_S3_ACCESS_KEY', default='')
REMOTE_BACKUP_S3_SECRET_KEY = config('REMOTE_BACKUP_S3_SECRET_KEY', default='')
REMOTE_BACKUP_S3_BUCKET = config('REMOTE_BACKUP_S3_BUCKET', default='')
REMOTE_BACKUP_S3_REGION = config('REMOTE_BACKUP_S3_REGION', default='auto')
REMOTE_BACKUP_RETENTION_DAYS = config('REMOTE_BACKUP_RETENTION_DAYS', default=7, cast=int)

STORAGES = {
    'default': {
        'BACKEND': 'config.storage.PublicStorage',
    },
    'staticfiles': {
        'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage',
    },
}

# CORS configuration
CORS_ALLOWED_ORIGINS = config(
    'CORS_ALLOWED_ORIGINS',
    default='http://localhost:8080,http://localhost:9000,http://127.0.0.1:8080,http://localhost',
    cast=Csv()
)
CORS_ALLOW_CREDENTIALS = True

# DRF configuration
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
        'rest_framework.authentication.SessionAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
    'EXCEPTION_HANDLER': 'config.exceptions.custom_exception_handler',
}

# JWT configuration
ACCESS_TOKEN_LIFETIME_MINUTES = config('ACCESS_TOKEN_LIFETIME_MINUTES', default=15, cast=int)
REFRESH_TOKEN_LIFETIME_DAYS = config('REFRESH_TOKEN_LIFETIME_DAYS', default=7, cast=int)

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=ACCESS_TOKEN_LIFETIME_MINUTES),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=REFRESH_TOKEN_LIFETIME_DAYS),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'AUTH_HEADER_TYPES': ('Bearer',),
}

# Celery configuration
CELERY_BROKER_URL = config('CELERY_BROKER_URL', default='redis://redis:6379/0')
CELERY_RESULT_BACKEND = config('CELERY_RESULT_BACKEND', default='redis://redis:6379/0')
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = TIME_ZONE
CELERY_BEAT_SCHEDULE = {
    'verificar-diarios-atrasados': {
        'task': 'apps.notificacoes.tasks.verificar_diarios_atrasados',
        'schedule': crontab(hour=8, minute=0),  # Diariamente às 08:00
    },
    'backup-s3-remoto-agendado': {
        'task': 'apps.auditoria.tasks.executar_backup_remoto_agendado',
        'schedule': crontab(hour='12,21', minute=0),  # Diariamente às 12:00 e 21:00 (sempre gera dump local; envia ao S3 se configurado)
    },
}


# Email configuration
EMAIL_HOST = config('EMAIL_HOST', default='smtp.gmail.com')
EMAIL_PORT = config('EMAIL_PORT', default=587, cast=int)
EMAIL_USE_TLS = config('EMAIL_USE_TLS', default=True, cast=bool)
EMAIL_HOST_USER = config('EMAIL_HOST_USER', default='')
EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD', default='')
DEFAULT_FROM_EMAIL = config(
    'DEFAULT_FROM_EMAIL',
    default=(
        f"{SISTEMA_NOME} {ORGAO_SIGLA} <{EMAIL_HOST_USER}>"
        if EMAIL_HOST_USER
        else f"{SISTEMA_NOME} <noreply@localhost>"
    ),
)
EMAIL_BACKEND = config(
    'EMAIL_BACKEND',
    default=(
        'django.core.mail.backends.smtp.EmailBackend'
        if EMAIL_HOST and EMAIL_HOST_USER and EMAIL_HOST_PASSWORD
        else 'django.core.mail.backends.console.EmailBackend'
    ),
)

# Upload size limits
MAX_UPLOAD_SIZE_MB = config('MAX_UPLOAD_SIZE_MB', default=50, cast=int)
DATA_UPLOAD_MAX_MEMORY_SIZE = MAX_UPLOAD_SIZE_MB * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = MAX_UPLOAD_SIZE_MB * 1024 * 1024
