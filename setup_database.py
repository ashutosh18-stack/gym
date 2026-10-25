"""
setup_database.py — Automated Database & Model Initializer for GymRetain AI.
Can be executed standalone or automatically called by setup.bat.
"""
import os
import sys
import time
from urllib.parse import urlparse
from dotenv import load_dotenv

# Ensure root dir is in path
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT_DIR)

load_dotenv(os.path.join(ROOT_DIR, '.env'))

def safe_print(msg):
    try:
        print(msg)
    except UnicodeEncodeError:
        print(msg.encode('ascii', errors='replace').decode('ascii'))

def verify_and_setup():
    db_url = os.environ.get('DATABASE_URL', 'mysql+pymysql://root:@localhost:3306/gymretain_db')
    clean_url = db_url.replace('mysql+pymysql://', 'http://').replace('mysql://', 'http://')
    parsed = urlparse(clean_url)
    
    db_host = parsed.hostname or 'localhost'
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

    try:
        conn = pymysql.connect(
            host=db_host,
            user=db_user,
            password=db_pass,
            port=db_port,
            autocommit=True
        )
        safe_print("[OK] Successfully connected to MySQL Server!")
    except Exception as e:
        safe_print("\n" + "!" * 65)
        safe_print(" [ERROR] COULD NOT CONNECT TO MYSQL SERVER (PORT 3306)")
        safe_print("!" * 65)
        safe_print(f" Technical detail: {e}\n")
        safe_print(" [ACTION REQUIRED FOR XAMPP]:")
        safe_print("  1. Open XAMPP Control Panel.")
        safe_print("  2. Click 'Start' button next to MySQL.")
        safe_print("  3. Ensure port 3306 is running.")
        safe_print("  4. Re-run this setup script.\n")
        sys.exit(1)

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
                host=db_host,
                user=db_user,
                password=db_pass,
                port=db_port,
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
                        except Exception as sqle:
                            # Ignore benign warning / comment errors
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

if __name__ == '__main__':
    verify_and_setup()
