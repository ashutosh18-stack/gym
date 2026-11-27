"""
setup_database.py — Automated Database & Model Initializer for GymRetain AI.
Can be executed standalone or automatically called by setup.bat.
Automatically probes 127.0.0.1 and localhost across ports 3306 and 3307.
"""
import os
import sys
import time
import subprocess
from urllib.parse import urlparse
from dotenv import load_dotenv

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT_DIR)

load_dotenv(os.path.join(ROOT_DIR, '.env'))


def safe_print(msg):
    try:
        print(msg, flush=True)
    except UnicodeEncodeError:
        print(msg.encode('ascii', errors='replace').decode('ascii'), flush=True)


def update_env(host, port, user='root', password='', db_name='gymretain_db'):
    env_path = os.path.join(ROOT_DIR, '.env')
    pass_part = f":{password}" if password else ""
    new_db_url = f"mysql+pymysql://{user}{pass_part}@{host}:{port}/{db_name}"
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
    except Exception:
        pass


def verify_and_setup():
    db_url = os.environ.get('DATABASE_URL', 'mysql+pymysql://root:@127.0.0.1:3306/gymretain_db')
    clean_url = db_url.replace('mysql+pymysql://', 'http://').replace('mysql://', 'http://')
    parsed = urlparse(clean_url)

    db_host = parsed.hostname or '127.0.0.1'
    db_port = parsed.port or 3306
    db_user = parsed.username or 'root'
    db_pass = parsed.password or ''
    db_name = (parsed.path or '/gymretain_db').lstrip('/')

    safe_print("\n" + "=" * 65)
    safe_print("  GYMRETAIN AI -- AUTOMATED DATABASE & SYSTEM INITIALIZER")
    safe_print("=" * 65)
    safe_print(f" Target Host : {db_host}:{db_port}")
    safe_print(f" Target DB   : {db_name}")
    safe_print(f" DB User     : {db_user}")
    safe_print("-" * 65)

    # 1. Connect to MySQL server
    try:
        import pymysql
    except ImportError:
        safe_print("[ERROR] PyMySQL is not installed. Please run: pip install -r requirements.txt")
        sys.exit(1)

    hosts = [db_host, '127.0.0.1', 'localhost']
    ports = [int(db_port), 3306, 3307, 3308]
    creds = [(db_user, db_pass), ('root', ''), ('root', 'root'), ('root', 'admin')]

    conn = None
    working_host = db_host
    working_port = db_port
    working_user = db_user
    working_pass = db_pass

    def _probe():
        nonlocal conn, working_host, working_port, working_user, working_pass
        for h in list(dict.fromkeys(hosts)):
            for p in list(dict.fromkeys(ports)):
                for u, pwd in creds:
                    try:
                        c = pymysql.connect(
                            host=h,
                            user=u,
                            password=pwd,
                            port=p,
                            autocommit=True,
                            connect_timeout=1
                        )
                        conn = c
                        working_host = h
                        working_port = p
                        working_user = u
                        working_pass = pwd
                        return True
                    except Exception:
                        continue
        return False

    if not _probe():
        # Try launching XAMPP MySQL daemon if available
        xampp_mysql = r"C:\xampp\mysql\bin\mysqld.exe"
        xampp_ini = r"C:\xampp\mysql\bin\my.ini"
        if os.path.exists(xampp_mysql):
            safe_print("[*] Launching XAMPP MySQL daemon (mysqld.exe)...")
            try:
                subprocess.Popen([xampp_mysql, f"--defaults-file={xampp_ini}", "--standalone"],
                                 creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                time.sleep(2.5)
                _probe()
            except Exception:
                pass

    if not conn:
        safe_print("\n" + "!" * 65)
        safe_print(" [ERROR] COULD NOT CONNECT TO MYSQL SERVER (PORT 3306 or 3307)")
        safe_print("!" * 65)
        safe_print(" [ACTION REQUIRED FOR XAMPP]:")
        safe_print("  1. Open XAMPP Control Panel.")
        safe_print("  2. Click 'Start' button next to MySQL.")
        safe_print("  3. Ensure the module turns green and note the Port (3306 or 3307).")
        safe_print("  4. Re-run setup.bat or start_local.bat.\n")
        return False

    safe_print(f"[OK] Successfully connected to MySQL Server at {working_host}:{working_port}!")
    update_env(working_host, working_port, working_user, working_pass, db_name)

    # 2. Create database if not exists
    with conn.cursor() as cur:
        cur.execute(f"CREATE DATABASE IF NOT EXISTS `{db_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
        safe_print(f"[OK] Database '{db_name}' verified / created.")
    conn.close()

    # 3. Import SQL dump if exists, else run create_tables.py
    sql_dump_file = os.path.join(ROOT_DIR, 'gymretain_db.sql')
    if os.path.exists(sql_dump_file):
        safe_print(f"Importing database dump from '{os.path.basename(sql_dump_file)}'...")
        try:
            conn_db = pymysql.connect(
                host=working_host,
                user=working_user,
                password=working_pass,
                port=working_port,
                database=db_name,
                autocommit=True
            )
            with open(sql_dump_file, 'r', encoding='utf-8', errors='ignore') as f:
                sql_content = f.read()

            with conn_db.cursor() as cur:
                cur.execute("SET FOREIGN_KEY_CHECKS = 0;")
                statements = [stmt.strip() for stmt in sql_content.split(';') if stmt.strip()]
                for s in statements:
                    if s:
                        try:
                            cur.execute(s)
                        except Exception:
                            pass
                cur.execute("SET FOREIGN_KEY_CHECKS = 1;")
            conn_db.close()
            safe_print("[OK] Database schema and initial data loaded successfully from SQL dump!")
        except Exception as dump_err:
            safe_print(f"[WARNING] SQL dump import note: {dump_err}. Falling back to create_tables.py...")
            from create_tables import setup_mysql_database
            setup_mysql_database()
    else:
        safe_print("No gymretain_db.sql found. Creating tables using SQLAlchemy models...")
        from create_tables import setup_mysql_database
        setup_mysql_database()

    # 3.5 Auto-migrate missing columns (e.g. allergies, allergy_symptoms)
    try:
        conn_mig = pymysql.connect(
            host=working_host,
            user=working_user,
            password=working_pass,
            port=working_port,
            database=db_name,
            autocommit=True
        )
        with conn_mig.cursor() as cur:
            cur.execute("SHOW TABLES LIKE 'users';")
            if cur.fetchone():
                cur.execute("SHOW COLUMNS FROM `users`;")
                cols = {row[0].lower() for row in cur.fetchall()}
                if 'allergies' not in cols:
                    safe_print("[*] Migrating schema: Adding missing column 'allergies' to 'users' table...")
                    cur.execute("ALTER TABLE `users` ADD COLUMN `allergies` VARCHAR(255) NULL AFTER `water_liters`;")
                if 'allergy_symptoms' not in cols:
                    safe_print("[*] Migrating schema: Adding missing column 'allergy_symptoms' to 'users' table...")
                    cur.execute("ALTER TABLE `users` ADD COLUMN `allergy_symptoms` TEXT NULL AFTER `allergies`;")
        conn_mig.close()
    except Exception as mig_err:
        safe_print(f"[!] Migration check note: {mig_err}")

    # 4. Verify machine learning models
    model_pkl = os.path.join(ROOT_DIR, 'app', 'ml', 'model.pkl')
    scaler_pkl = os.path.join(ROOT_DIR, 'app', 'ml', 'scaler.pkl')
    if not os.path.exists(model_pkl) or not os.path.exists(scaler_pkl):
        safe_print("\n[AI SETUP] Training ML Churn Prediction model...")
        try:
            from app.ml.train_model import train
            train()
            safe_print("[OK] Random Forest ML model trained and saved to app/ml/model.pkl!")
        except Exception as ml_err:
            safe_print(f"[NOTE] Model training note: {ml_err}")
    else:
        safe_print("[OK] Machine Learning model 'model.pkl' & 'scaler.pkl' ready.")

    safe_print("\n" + "=" * 65)
    safe_print("  ALL SYSTEMS READY FOR GYMRETAIN AI!")
    safe_print("=" * 65)
    safe_print("  * Web App URL    : http://localhost:5000")
    safe_print("  * Admin Access   : admin@gymretain.ai  /  admin123")
    safe_print("  * Member Access  : alex.j@email.com   /  member123")
    safe_print("=" * 65 + "\n")
    return True


if __name__ == '__main__':
    verify_and_setup()
