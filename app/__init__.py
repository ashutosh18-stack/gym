import os
from datetime import datetime
from flask import Flask
from app.extensions import db, login_manager, migrate, csrf
from app.config import config


def create_app(config_name=None):
    """Application factory pattern."""
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')

    app = Flask(__name__)

    # Load config
    app.config.from_object(config.get(config_name, config['default']))

    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)

    # Enable proxy fix so Flask correctly detects HTTPS and tunnel headers from Cloudflare
    from werkzeug.middleware.proxy_fix import ProxyFix
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

    # Configure login manager
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'warning'

    @login_manager.user_loader
    def load_user(user_id):
        from app.models import User
        try:
            return User.query.get(int(user_id))
        except Exception:
            return None

    # Register blueprints
    from app.auth.routes import auth_bp
    from app.admin.routes import admin_bp
    from app.member.routes import member_bp

    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(member_bp, url_prefix='/member')

    # Root redirect
    from flask import redirect, url_for, request, render_template, jsonify
    from flask_login import current_user
    from app.utils.db_check import test_database_connection, get_db_info, safe_print

    @app.before_request
    def check_db_connectivity():
        """Check database status before handling non-static requests."""
        if request.endpoint == 'static' or request.path.startswith('/static/'):
            return None
        if request.path in ('/api/db-status', '/api/auto-setup-db'):
            return None

        is_connected, error_msg = test_database_connection(app)
        if not is_connected:
            safe_print(f"\n[!] [DATABASE OFFLINE] Blocked request to '{request.path}' -- MySQL is not running or connection refused.")
            if request.is_json or request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.path.startswith('/api/'):
                return jsonify({
                    'status': 'error',
                    'error': 'Database offline',
                    'message': 'MySQL database server is not reachable. Please start MySQL in XAMPP.',
                    'detail': error_msg
                }), 503

            db_info = get_db_info(app)
            return render_template('errors/database_offline.html', db_info=db_info, error=error_msg), 503

    @app.route('/api/db-status')
    def db_status_api():
        """Lightweight endpoint for frontend polling and status checking."""
        is_connected, error_msg = test_database_connection(app, force=True)
        db_info = get_db_info(app)
        if is_connected:
            return jsonify({
                'connected': True,
                'status': 'online',
                'message': 'Database server is connected and responding.',
                'database': db_info['database']
            }), 200
        return jsonify({
            'connected': False,
            'status': 'offline',
            'message': 'Database server is offline or connection refused.',
            'error': error_msg,
            'database': db_info['database']
        }), 503

    @app.route('/api/auto-setup-db', methods=['GET', 'POST'])
    @csrf.exempt
    def auto_setup_db_api():
        """Auto-probe, create database and seed tables on-demand."""
        from app.utils.db_check import auto_create_and_seed_db
        success, msg = auto_create_and_seed_db(app)
        if success:
            if request.method == 'GET' and not (request.is_json or request.headers.get('X-Requested-With') == 'XMLHttpRequest'):
                return redirect(url_for('index'))
            return jsonify({
                'success': True,
                'status': 'online',
                'message': msg
            }), 200
        return jsonify({
            'success': False,
            'status': 'offline',
            'error': msg
        }), 500

    # Database exception error handlers
    from sqlalchemy.exc import OperationalError, DatabaseError, InterfaceError
    import pymysql

    def handle_database_exception(e):
        db_info = get_db_info(app)
        err_msg = str(e)
        safe_print(f"\n[!] [DATABASE EXCEPTION] Caught database error on '{request.path}': {err_msg}")

        # Auto-recover if a missing column like 'allergies' is detected
        if '1054' in err_msg or 'allergies' in err_msg.lower():
            safe_print("[*] Detected missing column in schema! Running instant auto-migration...")
            try:
                from app.utils.db_check import ensure_schema_up_to_date
                if ensure_schema_up_to_date(app):
                    return redirect(request.url)
            except Exception as auto_mig_err:
                safe_print(f"[!] Auto-migration error: {auto_mig_err}")

        if request.is_json or request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.path.startswith('/api/'):
            return jsonify({
                'status': 'error',
                'error': 'Database error',
                'message': 'MySQL database server is disconnected or unreachable.',
                'detail': err_msg
            }), 503
        return render_template('errors/database_offline.html', db_info=db_info, error=err_msg), 503

    app.register_error_handler(OperationalError, handle_database_exception)
    app.register_error_handler(DatabaseError, handle_database_exception)
    app.register_error_handler(InterfaceError, handle_database_exception)
    try:
        app.register_error_handler(pymysql.err.OperationalError, handle_database_exception)
    except Exception:
        pass

    @app.route('/')
    def index():
        if current_user.is_authenticated:
            if current_user.role == 'admin':
                return redirect(url_for('admin.dashboard'))
            return redirect(url_for('member.dashboard'))
        return redirect(url_for('auth.login'))

    # Register template context processors
    @app.context_processor
    def inject_globals():
        return {
            'app_name': 'MuscleVault',
            'current_year': datetime.now().year,
            'now': datetime.now,
        }

    # Register models so Flask-Migrate can detect them
    with app.app_context():
        from app import models  # noqa: F401

    return app
