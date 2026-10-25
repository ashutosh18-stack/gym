"""
create_tables.py — Initializes MySQL database on XAMPP and creates all tables.
Automatically sets up:
1. 'gymretain_db' MySQL database if not exists
2. All 10 database tables with indexes and constraints
3. Core Membership Plans (1 Month, 3 Months, 6 Months)
4. Default Administrator account (admin@gymretain.ai / admin123)
"""
import sys
import os
import pymysql
from urllib.parse import urlparse
from dotenv import load_dotenv

load_dotenv()

from app import create_app
from app.extensions import db
from app.models import User, MembershipPlan, SUBSCRIPTION_TIERS

def setup_mysql_database():
    db_url = os.environ.get('DATABASE_URL', 'mysql+pymysql://root:@localhost:3306/gymretain_db')
    print(f"Connecting to MySQL server via: {db_url}")

    # Parse connection string
    # Format: mysql+pymysql://[user]:[pass]@[host]:[port]/[dbname]
    clean_url = db_url.replace('mysql+pymysql://', 'http://')
    parsed = urlparse(clean_url)
    
    db_user = parsed.username or 'root'
    db_pass = parsed.password or ''
    db_host = parsed.hostname or 'localhost'
    db_port = parsed.port or 3306
    db_name = (parsed.path or '/gymretain_db').lstrip('/')

    # 1. Connect to MySQL server and ensure database exists
    try:
        conn = pymysql.connect(
            host=db_host,
            user=db_user,
            password=db_pass,
            port=db_port
        )
        with conn.cursor() as cur:
            cur.execute(f"CREATE DATABASE IF NOT EXISTS `{db_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
            print(f"[OK] Database '{db_name}' verified / created on XAMPP MySQL.")
        conn.close()
    except Exception as e:
        print("\n" + "=" * 68)
        print(" ❌ [ERROR] COULD NOT CONNECT TO MYSQL SERVER (SERVER IS OFF / OFFLINE)")
        print("=" * 68)
        print(f" Target Endpoint : {db_host}:{db_port}")
        print(f" Target Database : {db_name}")
        print(f" Technical Detail: {e}")
        print("-" * 68)
        print(" [ACTION REQUIRED] Please start MySQL server:")
        print("   1. Open XAMPP Control Panel.")
        print("   2. Click 'Start' next to MySQL (port 3306).")
        print("   3. Re-run: python create_tables.py")
        print("=" * 68 + "\n")
        sys.exit(1)

    # 2. Run Flask App context and create tables
    app = create_app('development')
    with app.app_context():
        print("Creating all tables in MySQL...")
        db.create_all()

        from sqlalchemy import text
        # Drop obsolete legacy tables if they still exist
        db.session.execute(text("SET FOREIGN_KEY_CHECKS = 0"))
        db.session.execute(text("DROP TABLE IF EXISTS retention_actions, diet_plans, churn_predictions, members"))
        db.session.execute(text("SET FOREIGN_KEY_CHECKS = 1"))
        db.session.commit()

        print("[OK] All 6 application tables created & verified in MySQL!")

        # 3. Ensure Default Membership Plans exist
        existing_plans = MembershipPlan.query.all()
        if not existing_plans:
            print("Initializing default membership plans...")
            plans = [
                MembershipPlan(
                    name="1 Month",
                    price=1500.0,
                    duration_days=30,
                    description="1 Month access (Rs. 1,500) to gym floor, cardio, strength machines & locker."
                ),
                MembershipPlan(
                    name="3 Months",
                    price=3500.0,
                    duration_days=90,
                    description="3 Months access (Rs. 3,500) + group classes, sauna access & progress tracking."
                ),
                MembershipPlan(
                    name="6 Months",
                    price=8500.0,
                    duration_days=180,
                    description="6 Months semi-annual VIP access (Rs. 8,500) including personal trainer & VIP lounge."
                )
            ]
            for p in plans:
                db.session.add(p)
            db.session.commit()
            print("[OK] 3 Membership Plans initialized (1 Month, 3 Months, 6 Months).")
        else:
            print(f"[OK] {len(existing_plans)} Membership Plan(s) already exist.")

        # 4. Ensure Default Administrator account exists
        admin = User.query.filter_by(email="admin@gymretain.ai").first()
        if not admin:
            print("Creating default administrator account...")
            admin_user = User(name="Admin User", email="admin@gymretain.ai", role="admin")
            admin_user.set_password("admin123")
            db.session.add(admin_user)
            db.session.commit()
            print("[OK] Default Admin created: admin@gymretain.ai / admin123")
        else:
            print("[OK] Administrator account 'admin@gymretain.ai' ready.")

    print("\n" + "="*50)
    print("  MUSCLEVAULT XAMPP MYSQL SETUP COMPLETE! ")
    print("="*50)
    print("  • Database: gymretain_db (MySQL on port 3306)")
    print("  • Admin Login: admin@gymretain.ai / admin123")
    print("  • Start App: python run.py")
    print("="*50 + "\n")

if __name__ == '__main__':
    setup_mysql_database()
