class config:
    SQLALCHEMY_DATABASE_URI = 'sqlite:///security.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    SECRET_KEY = 'secret_key_here'
    SECURITY_PASSWORD_SALT = 'password_salt_here'
    SECURITY_PASSWORD_HASH = 'bcrypt'
    SECURITY_PASSWORD_HASH_ROUNDS = 12

    # ── Token-based authentication ───────────────────
    # Flask-Security will accept this header on every protected request.
    SECURITY_TOKEN_AUTHENTICATION_HEADER = 'Authentication-Token'

    # Disable CSRF for the REST API (Vue SPA uses tokens, not cookies)
    WTF_CSRF_ENABLED = False
    SECURITY_CSRF_IGNORE_UNAUTH_ENDPOINTS = True

    # ── Flask-Mail (MailHog for local development) ────
    MAIL_SERVER = 'localhost'
    MAIL_PORT = 1025
    MAIL_USE_TLS = False
    MAIL_USERNAME = None
    MAIL_PASSWORD = None
    MAIL_DEFAULT_SENDER = ('HMS System', 'hms@localhost')

    # ── Flask-Caching (RedisCache – DB 2) ───────────────
    CACHE_TYPE = "RedisCache"
    CACHE_REDIS_URL = "redis://localhost:6379/2"
    CACHE_DEFAULT_TIMEOUT = 300  # 5 minutes default TTL
    CACHE_KEY_PREFIX = "hms_cache_"
