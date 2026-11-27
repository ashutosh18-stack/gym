"""
db_check.py — Intelligent MySQL Connectivity Checker & Auto-Healing Engine for GymRetain AI.
Automatically detects running XAMPP/MySQL instances across IPv4 (127.0.0.1), localhost,
and ports 3306/3307, creates missing databases, and reconfigures connection settings seamlessly.
"""
import os
import sys
import time
import socket
import subprocess
from urllib.parse import urlparse
from sqlalchemy import text, create_engine
from app.extensions import db

_last_check_time = 0
_last_check_result = (False, "Database has not been checked yet.")
_CHECK_CACHE_SECONDS = 3  # Cache healthy state for 3 seconds to avoid ping overhead
_schema_checked = False


def safe_print(text_str):
    """Safely print text avoiding UnicodeEncodeError on Windows CP1252 consoles."""
    try:
        print(text_str, flush=True)
    except UnicodeEncodeError:
        print(text_str.encode('ascii', errors='replace').decode('ascii'), flush=True)


def get_db_info(app=None):
    """Extract connection parameters without exposing passwords."""
    uri = ""
    if app and 'SQLALCHEMY_DATABASE_URI' in app.config:
        uri = app.config['SQLALCHEMY_DATABASE_URI']
    else:
        uri = os.environ.get('DATABASE_URL', 'mysql+pymysql://root:@127.0.0.1:3306/gymretain_db')

    try:
        clean_url = uri.replace('mysql+pymysql://', 'http://').replace('mysql://', 'http://')
        parsed = urlparse(clean_url)
        return {
            'host': parsed.hostname or '127.0.0.1',
            'port': parsed.port or 3306,
            'database': (parsed.path or '/gymretain_db').lstrip('/'),
            'user': parsed.username or 'root',
        }
    except Exception:
        return {
            'host': '127.0.0.1',
            'port': 3306,
            'database': 'gymretain_db',
            'user': 'root'
        }


def update_env_file(host, port, user='root', password='', database='gymretain_db'):
    """Persist working MySQL configuration to .env file."""
    root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    env_path = os.path.join(root_dir, '.env')

    pass_part = f":{password}" if password else ""
    new_db_url = f"mysql+pymysql://{user}{pass_part}@{host}:{port}/{database}"

    try:
        lines = []
        replaced = False
        if os.path.exists(env_path):
            with open(env_path, 'r', encoding='utf-8') as f:
                for line in f:
                    if line.strip().startswith('DATABASE_URL='):
                        lines.append(f"DATABASE_URL={new_db_url}\n")
                        replaced = True
                    else:
                        lines.append(line)
        if not replaced:
            lines.append(f"\nDATABASE_URL={new_db_url}\n")

        with open(env_path, 'w', encoding='utf-8') as f:
            f.writelines(lines)
        os.environ['DATABASE_URL'] = new_db_url
        safe_print(f"[*] Updated .env with working DATABASE_URL -> {host}:{port}")
    except Exception as e:
        safe_print(f"[!] Note: Could not update .env: {e}")


def try_start_xampp_mysql():
    """Attempt to launch XAMPP MySQL daemon if installed."""
    xampp_mysql = r"C:\xampp\mysql\bin\mysqld.exe"
    xampp_ini = r"C:\xampp\mysql\bin\my.ini"
    if os.path.exists(xampp_mysql):
        safe_print("[*] Launching XAMPP MySQL daemon (mysqld.exe)...")
        try:
            subprocess.Popen([xampp_mysql, f"--defaults-file={xampp_ini}", "--standalone"],
                             creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            time.sleep(2.5)
            return True
        except Exception:
            pass
    return False


def probe_and_heal_database(app=None):
    """
    Intelligently probes for an active MySQL server:
    1. Checks current config, 127.0.0.1, and localhost.
    2. Checks ports 3306, 3307, 3308.
    3. Checks passwords '' and 'root'.
    4. Auto-creates 'gymretain_db' if missing.
    5. Runs setup_database and seeds demo data if tables are missing.
    6. Reconfigures SQLAlchemy engine and .env on the fly.
    """
    import pymysql

    current_info = get_db_info(app)
    target_db = current_info['database'] or 'gymretain_db'

    # Build prioritized candidate list
    hosts = [current_info['host'], '127.0.0.1', 'localhost']
    ports = [int(current_info['port']), 3306, 3307, 3308]
    creds = [(current_info['user'], ''), (current_info['user'], 'root'), ('root', ''), ('root', 'admin')]

    working_conn = None
    working_host = None
    working_port = None
    working_user = None
    working_pwd = None

    def _probe_candidates():
        nonlocal working_conn, working_host, working_port, working_user, working_pwd
        for h in list(dict.fromkeys(hosts)):
            for p in list(dict.fromkeys(ports)):
                for u, pwd in creds:
                    try:
                        conn = pymysql.connect(
                            host=h,
                            port=p,
                            user=u,
                            password=pwd,
                            autocommit=True,
                            connect_timeout=1
                        )
                        working_conn = conn
                        working_host = h
                        working_port = p
                        working_user = u
                        working_pwd = pwd
                        return True
                    except Exception:
                        continue
        return False

    # First probe attempt
    found = _probe_candidates()

    # If not found, attempt auto-starting XAMPP MySQL and probe once more
    if not found:
        if try_start_xampp_mysql():
            found = _probe_candidates()

    if not found:
        return False, "Could not reach MySQL on port 3306 or 3307. Please ensure MySQL is started in XAMPP."

    # Active MySQL server reached!
    safe_print(f"[OK] Located active MySQL server at {working_host}:{working_port} (user: {working_user})")

    try:
        # Step A: Ensure database exists
        with working_conn.cursor() as cur:
            cur.execute(f"CREATE DATABASE IF NOT EXISTS `{target_db}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
            cur.execute(f"USE `{target_db}`;")
            cur.execute("SHOW TABLES LIKE 'users';")
            has_users = cur.fetchone() is not None

        working_conn.close()

        # Step B: Setup schema and seeds if needed
        root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        if root_dir not in sys.path:
            sys.path.insert(0, root_dir)

        pass_part = f":{working_pwd}" if working_pwd else ""
        new_uri = f"mysql+pymysql://{working_user}{pass_part}@{working_host}:{working_port}/{target_db}?charset=utf8mb4"

        # Update environment
        update_env_file(working_host, working_port, working_user, working_pwd, target_db)

        if not has_users:
            safe_print(f"[*] Initializing database schema for '{target_db}'...")
            from setup_database import verify_and_setup
            verify_and_setup()
            try:
                from seed_members import seed
                seed()
            except Exception:
                pass
        else:
            # Ensure existing table has all current columns (allergies, allergy_symptoms)
            ensure_schema_up_to_date(app)

        # Step C: Dynamically update SQLAlchemy engine for running Flask application
        if app is not None:
            app.config['SQLALCHEMY_DATABASE_URI'] = new_uri
            engine_opts = dict(app.config.get('SQLALCHEMY_ENGINE_OPTIONS', {}))
            try:
                new_engine = create_engine(new_uri, **engine_opts)
                if hasattr(db, '_app_engines') and app in db._app_engines:
                    db._app_engines[app][None] = new_engine
            except Exception as eng_err:
                safe_print(f"[!] Engine reconfiguration note: {eng_err}")

        return True, f"Database '{target_db}' ready and online at {working_host}:{working_port}!"

    except Exception as e:
        safe_print(f"[ERROR] Database auto-healing exception: {e}")
        return False, str(e)


def auto_create_and_seed_db(app=None):
    """Public wrapper to trigger auto-healing and initialization."""
    return probe_and_heal_database(app)


def ensure_schema_up_to_date(app=None):
    """
    Ensures missing columns like 'allergies' and 'allergy_symptoms' are automatically
    added to 'users' table if the database was created from an older schema.
    """
    global _schema_checked
    import pymysql
    db_info = get_db_info(app)
    try:
        conn = pymysql.connect(
            host=db_info['host'],
            port=int(db_info['port']),
            user=db_info['user'],
            password='',
            database=db_info['database'],
            autocommit=True,
            connect_timeout=2
        )
        with conn.cursor() as cur:
            cur.execute("SHOW TABLES LIKE 'users';")
            if cur.fetchone():
                cur.execute("SHOW COLUMNS FROM `users`;")
                cols = {row[0].lower() for row in cur.fetchall()}
                if 'allergies' not in cols:
                    safe_print("[*] Auto-migration: Adding missing column 'allergies' to 'users' table...")
                    cur.execute("ALTER TABLE `users` ADD COLUMN `allergies` VARCHAR(255) NULL AFTER `water_liters`;")
                if 'allergy_symptoms' not in cols:
                    safe_print("[*] Auto-migration: Adding missing column 'allergy_symptoms' to 'users' table...")
                    cur.execute("ALTER TABLE `users` ADD COLUMN `allergy_symptoms` TEXT NULL AFTER `allergies`;")
        conn.close()
        _schema_checked = True
        return True
    except Exception as e:
        safe_print(f"[!] Schema migration check note: {e}")
        return False


def test_database_connection(app=None, force=False):
    """
    Test if MySQL is reachable and executing queries.
    If MySQL server or database has connection issues, automatically runs
    auto-healing across 127.0.0.1/localhost and ports 3306/3307.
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
        if not _schema_checked:
            ensure_schema_up_to_date(app)
        _last_check_time = now
        _last_check_result = (True, None)
        return True, None
    except Exception as e:
        err_str = str(e)

        # Trigger self-healing on database missing (1049), connection refused (2003/10061), or auth issues
        safe_print(f"\n[*] DB connection check caught: {err_str[:120]}... Attempting auto-healing...")
        success, msg = probe_and_heal_database(app)
        if success:
            try:
                if app is not None:
                    with app.app_context():
                        _do_ping()
                else:
                    _do_ping()
                safe_print(f"[OK] Database connection verified! ({msg})")
                _last_check_time = now
                _last_check_result = (True, None)
                return True, None
            except Exception as retry_err:
                err_str = str(retry_err)

        _last_check_time = now
        _last_check_result = (False, err_str)
        return False, err_str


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
        safe_print(" [ACTION REQUIRED] Please verify MySQL in XAMPP:")
        safe_print("      1. Open XAMPP Control Panel.")
        safe_print("      2. Ensure 'MySQL' has green background and shows Port 3306 (or 3307).")
        safe_print("      3. If initializing for the first time, run:")
        safe_print("         python setup_database.py")
        safe_print("-" * 68)
        safe_print(f"   -> The Flask server is running at http://localhost:{port}")
        safe_print("   -> Open http://localhost:5000 in your browser to auto-repair.")

    safe_print(border + "\n")
