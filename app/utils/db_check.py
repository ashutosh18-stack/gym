"""
db_check.py — Utility to check MySQL database connectivity and render diagnostic information.
"""
import time
from urllib.parse import urlparse
from sqlalchemy import text
from app.extensions import db

_last_check_time = 0
_last_check_result = (False, "Database has not been checked yet.")
_CHECK_CACHE_SECONDS = 3  # Cache healthy state for 3 seconds to reduce query overhead


def get_db_info(app=None):
    """Extract connection parameters without exposing passwords."""
    uri = ""
    if app and 'SQLALCHEMY_DATABASE_URI' in app.config:
        uri = app.config['SQLALCHEMY_DATABASE_URI']
    else:
        import os
        uri = os.environ.get('DATABASE_URL', 'mysql+pymysql://root:@localhost:3306/gymretain_db')

    try:
        clean_url = uri.replace('mysql+pymysql://', 'http://').replace('mysql://', 'http://')
        parsed = urlparse(clean_url)
        return {
            'host': parsed.hostname or 'localhost',
            'port': parsed.port or 3306,
            'database': (parsed.path or '/gymretain_db').lstrip('/'),
            'user': parsed.username or 'root',
        }
    except Exception:
        return {
            'host': 'localhost',
            'port': 3306,
            'database': 'gymretain_db',
            'user': 'root'
        }


def test_database_connection(app=None, force=False):
    """
    Test if MySQL is reachable and executing queries.
    Returns (bool is_connected, str error_message_or_None).
    """
    global _last_check_time, _last_check_result
    now = time.time()

    # Return cached successful check if within cache window and not forced
    if not force and _last_check_result[0] and (now - _last_check_time < _CHECK_CACHE_SECONDS):
        return _last_check_result

    def _do_ping():
        with db.engine.connect() as conn:
            conn.execute(text("SELECT 1"))

    try:
        if app is not None:
            with app.app_context():
                _do_ping()
        else:
            _do_ping()
        _last_check_time = now
        _last_check_result = (True, None)
        return True, None
    except Exception as e:
        _last_check_time = now
        err_str = str(e)
        _last_check_result = (False, err_str)
        return False, err_str


def safe_print(text_str):
    """Safely print text avoiding UnicodeEncodeError on Windows CP1252 consoles."""
    try:
        print(text_str)
    except UnicodeEncodeError:
        print(text_str.encode('ascii', errors='replace').decode('ascii'))


def print_db_startup_banner(is_connected, db_info, error_msg=None, port=5000):
    """Print a clean diagnostic banner to the terminal output."""
    border = "=" * 68
    safe_print("\n" + border)
    safe_print("  MUSCLEVAULT FITNESS -- GYMRETAIN AI")
    safe_print(border)

    if is_connected:
        safe_print(" [OK] DATABASE STATUS : CONNECTED & ONLINE")
        safe_print(f"      * Server       : {db_info['host']}:{db_info['port']}")
        safe_print(f"      * Database     : {db_info['database']}")
        safe_print(f"      * DB User      : {db_info['user']}")
        safe_print(f"      * Flask URL    : http://localhost:{port}")
    else:
        safe_print(" [!] WARNING: DATABASE IS NOT STARTED / SERVER IS OFF")
        safe_print(f"      * Target Host  : {db_info['host']}:{db_info['port']}")
        safe_print(f"      * Target DB    : {db_info['database']}")
        safe_print(f"      * Error Detail : {error_msg}")
        safe_print("-" * 68)
        safe_print(" [ACTION REQUIRED] Please start the MySQL Database Server:")
        safe_print("      1. Open XAMPP Control Panel.")
        safe_print("      2. Click 'Start' next to MySQL (port 3306).")
        safe_print("      3. If initializing for the first time, run:")
        safe_print("         python create_tables.py")
        safe_print("-" * 68)
        safe_print(f"   -> The Flask server is running at http://localhost:{port}")
        safe_print("   -> Browsers will display a friendly 'Database Offline' recovery screen.")

    safe_print(border + "\n")
