import os
from dotenv import load_dotenv

load_dotenv()

basedir = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Base configuration class."""
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    DATABASE_URL = os.environ.get('DATABASE_URL') or \
        'mysql+pymysql://root:@localhost:3306/gymretain_db'

    SQLALCHEMY_DATABASE_URI = DATABASE_URL
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_recycle': 3600,
        'pool_pre_ping': True,
    }

    # Flask-WTF CSRF & Reverse Proxy / Tunnel Compatibility
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 86400  # 24 hours
    WTF_CSRF_SSL_STRICT = False  # Allows CSRF across Cloudflare HTTPS quick tunnels / reverse proxies

    # Session & Cookie configuration for seamless cross-device HTTPS access
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    SESSION_COOKIE_SECURE = False  # Allows login on both http://localhost and https://*.trycloudflare.com
    PREFERRED_URL_SCHEME = 'https'

    # Pagination
    MEMBERS_PER_PAGE = 15

    # ML model paths
    ML_MODEL_PATH = os.path.join(basedir, 'ml', 'model.pkl')
    ML_SCALER_PATH = os.path.join(basedir, 'ml', 'scaler.pkl')
    ML_DATA_PATH = os.path.join(basedir, 'ml', 'data', 'synthetic_gym_data.csv')

    # Gym Business Profile for Invoices & Receipts
    GYM_NAME = os.environ.get('GYM_NAME', 'MUSCLEVAULT FITNESS')
    GYM_TAGLINE = os.environ.get('GYM_TAGLINE', 'Elite Strength, Conditioning & AI Retention Intelligence')
    GYM_ADDRESS = os.environ.get('GYM_ADDRESS', 'Vault Tower, Prime Sector 18, Cyber City 400001')
    GYM_PHONE = os.environ.get('GYM_PHONE', '+91 98765 43210')
    GYM_EMAIL = os.environ.get('GYM_EMAIL', 'contact@musclevault.fit')
    GYM_GSTIN = os.environ.get('GYM_GSTIN', '27AABCM9876V1ZT')


class DevelopmentConfig(Config):
    DEBUG = True
    SQLALCHEMY_ECHO = False


class ProductionConfig(Config):
    DEBUG = False
    SQLALCHEMY_ECHO = False


class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = os.environ.get('TEST_DATABASE_URL') or \
        'mysql+pymysql://root:@localhost:3306/gymretain_db'
    WTF_CSRF_ENABLED = False


config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig,
}
