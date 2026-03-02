class config:
    SQLALCHEMY_DATABASE_URI = 'sqlite:///security.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    SECRET_KEY = 'secret_key_here'
    SECURITY_PASSWORD_SALT = 'password_salt_here'
    SECURITY_PASSWORD_HASH = 'bcrypt'
    SECURITY_PASSWORD_HASH_ROUNDS = 12

    WTF_CSRF_ENABLED = False
