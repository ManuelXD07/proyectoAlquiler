from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent

# =====================
# SEGURIDAD / DEBUG
# =====================
SECRET_KEY = 'django-insecure-1)4=@a39^_lz1#edry0=y)6g0iw9rq(sr97qbx8qii1icmkhrk'

# En local puedes exportar DJANGO_DEBUG=True, en Render no lo pongas
DEBUG = os.environ.get("DJANGO_DEBUG", "True") == "True"

# Para desplegar en Render u otro host
ALLOWED_HOSTS = ["127.0.0.1", "localhost", ".onrender.com"]

# =====================
# EMAIL
# =====================
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = "smtp.gmail.com"
EMAIL_PORT = 587
EMAIL_USE_TLS = True

EMAIL_HOST_USER = "virtualdjrolando@gmail.com"
EMAIL_HOST_PASSWORD = "uyez brwi jbcv ntaj"  # la de 16 caracteres

DEFAULT_FROM_EMAIL = "ProEvent <virtualdjrolando@gmail.com>"

# =====================
# APPS
# =====================
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'alquiler',
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = 'proyectoAlquiler.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'alquiler' / 'templates'],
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

WSGI_APPLICATION = 'proyectoAlquiler.wsgi.application'

# =====================
# BASE DE DATOS
# =====================

# ⚠️ Truco:
# - Si existe DATABASE_URL (Render) => la usamos (PostgreSQL)
# - Si NO existe => usamos tu MySQL local
DATABASE_URL = os.environ.get("DATABASE_URL")

if DATABASE_URL:
    # Render / producción (PostgreSQL)
    # DATABASE_URL tiene forma: postgres://user:pass@host:port/dbname
    import dj_database_url
    DATABASES = {
        "default": dj_database_url.config(
            default=DATABASE_URL,
            conn_max_age=600,
        )
    }
else:
    # Local: tu MySQL de siempre
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.mysql',
            'NAME': 'AlquilerDB',
            'USER': 'root',
            'PASSWORD': 'admind',
            'HOST': 'localhost',
            'PORT': '3306',
        }
    }

# =====================
# PASSWORDS
# =====================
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

# =====================
# I18N
# =====================
LANGUAGE_CODE = 'es-ni'
TIME_ZONE = 'America/Managua'
USE_I18N = True
USE_TZ = True

# =====================
# STATIC FILES
# =====================
STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / "staticfiles"

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
