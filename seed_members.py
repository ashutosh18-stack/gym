"""
seed_members.py — Seed 30 realistic Indian gym members with attendance history.
Run: python seed_members.py
"""
import os
import random
from datetime import date, datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

from app import create_app
from app.extensions import db
from app.models import User, MembershipPlan, Attendance, AttendanceSession, Payment
import secrets

app = create_app('development')

MEMBERS = [
    {"name": "Arjun Sharma",      "email": "arjun.sharma@gmail.com",    "phone": "9811234501", "plan_months": 6, "gender": "male",   "age": 24, "weight": 72, "height": 175},
    {"name": "Priya Mehta",       "email": "priya.mehta@gmail.com",     "phone": "9822234502", "plan_months": 3, "gender": "female", "age": 22, "weight": 55, "height": 162},
    {"name": "Rohit Verma",       "email": "rohit.verma@gmail.com",     "phone": "9833234503", "plan_months": 1, "gender": "male",   "age": 28, "weight": 85, "height": 180},
    {"name": "Sneha Patel",       "email": "sneha.patel@gmail.com",     "phone": "9844234504", "plan_months": 6, "gender": "female", "age": 25, "weight": 58, "height": 158},
    {"name": "Vikram Singh",      "email": "vikram.singh@gmail.com",    "phone": "9855234505", "plan_months": 3, "gender": "male",   "age": 30, "weight": 90, "height": 182},
    {"name": "Ananya Gupta",      "email": "ananya.gupta@gmail.com",    "phone": "9866234506", "plan_months": 1, "gender": "female", "age": 21, "weight": 52, "height": 160},
    {"name": "Karan Malhotra",    "email": "karan.malhotra@gmail.com",  "phone": "9877234507", "plan_months": 6, "gender": "male",   "age": 26, "weight": 78, "height": 177},
    {"name": "Deepika Rao",       "email": "deepika.rao@gmail.com",     "phone": "9888234508", "plan_months": 3, "gender": "female", "age": 23, "weight": 60, "height": 163},
    {"name": "Aditya Kumar",      "email": "aditya.kumar@gmail.com",    "phone": "9899234509", "plan_months": 1, "gender": "male",   "age": 29, "weight": 82, "height": 179},
    {"name": "Pooja Joshi",       "email": "pooja.joshi@gmail.com",     "phone": "9800234510", "plan_months": 6, "gender": "female", "age": 27, "weight": 62, "height": 165},
    {"name": "Rahul Nair",        "email": "rahul.nair@gmail.com",      "phone": "9811334511", "plan_months": 3, "gender": "male",   "age": 32, "weight": 88, "height": 183},
    {"name": "Kavya Reddy",       "email": "kavya.reddy@gmail.com",     "phone": "9822334512", "plan_months": 1, "gender": "female", "age": 20, "weight": 50, "height": 157},
    {"name": "Siddharth Iyer",    "email": "siddharth.iyer@gmail.com",  "phone": "9833334513", "plan_months": 6, "gender": "male",   "age": 25, "weight": 76, "height": 176},
    {"name": "Meera Pillai",      "email": "meera.pillai@gmail.com",    "phone": "9844334514", "plan_months": 3, "gender": "female", "age": 24, "weight": 57, "height": 161},
    {"name": "Nikhil Aggarwal",   "email": "nikhil.aggarwal@gmail.com", "phone": "9855334515", "plan_months": 1, "gender": "male",   "age": 31, "weight": 92, "height": 181},
    {"name": "Riya Bhatt",        "email": "riya.bhatt@gmail.com",      "phone": "9866334516", "plan_months": 6, "gender": "female", "age": 22, "weight": 54, "height": 159},
    {"name": "Manish Tiwari",     "email": "manish.tiwari@gmail.com",   "phone": "9877334517", "plan_months": 3, "gender": "male",   "age": 27, "weight": 80, "height": 178},
    {"name": "Shreya Desai",      "email": "shreya.desai@gmail.com",    "phone": "9888334518", "plan_months": 1, "gender": "female", "age": 23, "weight": 56, "height": 162},
    {"name": "Gaurav Pandey",     "email": "gaurav.pandey@gmail.com",   "phone": "9899334519", "plan_months": 6, "gender": "male",   "age": 26, "weight": 74, "height": 174},
    {"name": "Tanvi Shah",        "email": "tanvi.shah@gmail.com",      "phone": "9800334520", "plan_months": 3, "gender": "female", "age": 28, "weight": 61, "height": 164},
    {"name": "Ayaan Khan",        "email": "ayaan.khan@gmail.com",      "phone": "9811434521", "plan_months": 1, "gender": "male",   "age": 24, "weight": 70, "height": 172},
    {"name": "Divya Choudhary",   "email": "divya.choudhary@gmail.com", "phone": "9822434522", "plan_months": 6, "gender": "female", "age": 26, "weight": 59, "height": 163},
    {"name": "Hardik Patel",      "email": "hardik.patel@gmail.com",    "phone": "9833434523", "plan_months": 3, "gender": "male",   "age": 29, "weight": 86, "height": 180},
    {"name": "Ishita Saxena",     "email": "ishita.saxena@gmail.com",   "phone": "9844434524", "plan_months": 1, "gender": "female", "age": 21, "weight": 51, "height": 156},
    {"name": "Jai Bhattacharya",  "email": "jai.bhatta@gmail.com",      "phone": "9855434525", "plan_months": 6, "gender": "male",   "age": 33, "weight": 88, "height": 184},
    {"name": "Komal Jain",        "email": "komal.jain@gmail.com",      "phone": "9866434526", "plan_months": 3, "gender": "female", "age": 25, "weight": 55, "height": 160},
    {"name": "Lakshay Goel",      "email": "lakshay.goel@gmail.com",    "phone": "9877434527", "plan_months": 1, "gender": "male",   "age": 22, "weight": 68, "height": 170},
    {"name": "Muskan Srivastava", "email": "muskan.sriv@gmail.com",     "phone": "9888434528", "plan_months": 6, "gender": "female", "age": 24, "weight": 53, "height": 158},
    {"name": "Naman Chopra",      "email": "naman.chopra@gmail.com",    "phone": "9899434529", "plan_months": 3, "gender": "male",   "age": 30, "weight": 83, "height": 179},
    {"name": "Ojasvi Kapoor",     "email": "ojasvi.kapoor@gmail.com",   "phone": "9800434530", "plan_months": 1, "gender": "female", "age": 27, "weight": 58, "height": 161},
]

SESSIONS_PERIODS = ["Morning", "Afternoon", "Evening"]

def get_plan(months):
    plan = MembershipPlan.query.filter(MembershipPlan.duration_days == months * 30).first()
    if not plan:
        names = {1: "1 Month", 3: "3 Months", 6: "6 Months"}
        prices = {1: 1500.0, 3: 3500.0, 6: 8500.0}
        plan = MembershipPlan(
            name=names[months],
            price=prices[months],
            duration_days=months * 30,
            description=f"{names[months]} membership plan"
        )
        db.session.add(plan)
        db.session.flush()
    return plan


def seed():
    with app.app_context():
        today = date.today()
        added = 0
        skipped = 0

        for data in MEMBERS:
            if User.query.filter_by(email=data["email"]).first():
                print(f"  [SKIP] {data['name']} already exists")
                skipped += 1
                continue

            plan = get_plan(data["plan_months"])
            join_date = today - timedelta(days=random.randint(30, 365))
            renewal_date = join_date + timedelta(days=plan.duration_days)
            # Make some members active, some at-risk
            if renewal_date < today:
                renewal_date = today + timedelta(days=random.randint(10, 120))
            status = random.choice(["active", "active", "active", "at_risk"])

            user = User(
                name=data["name"],
                email=data["email"],
                role="member",
                plan_id=plan.id,
                join_date=join_date,
                renewal_date=renewal_date,
                status=status,
                phone=data["phone"],
                weekly_visit_goal=random.randint(3, 5),
                gender=data["gender"],
                age=data["age"],
                weight_kg=float(data["weight"]),
                height_cm=float(data["height"]),
                churn_probability=round(random.uniform(0.05, 0.45), 2),
                risk_level=random.choice(["Low", "Low", "Medium", "High"]),
            )
            user.set_password("member123")
            user.update_tenure()
            db.session.add(user)
            db.session.flush()

            # Payment record
            payment = Payment(
                transaction_id=f"TXN-SEED-{join_date.strftime('%Y%m%d')}-{user.id:04d}",
                member_id=user.id,
                amount=plan.price,
                due_date=join_date,
                paid_date=join_date,
                payment_method=random.choice(["UPI", "Card"]),
                status="paid",
                notes=f"Enrollment subscription ({plan.name})"
            )
            db.session.add(payment)

            # Seed attendance history — last 60 days, random pattern
            # Find or create a dummy session for history
            for days_ago in range(60, 0, -1):
                check_date = today - timedelta(days=days_ago)
                if check_date < join_date:
                    continue
                # Attend ~70% of days
                if random.random() > 0.70:
                    continue
                period = random.choice(SESSIONS_PERIODS)
                # Find or create a session for that date
                sess = AttendanceSession.query.filter_by(session_date=check_date).first()
                if not sess:
                    sess = AttendanceSession(
                        title=f"Daily Workout Session — {check_date.strftime('%b %d, %Y')}",
                        session_date=check_date,
                        session_token=secrets.token_urlsafe(16),
                        is_active=False,
                        created_at=datetime.combine(check_date, datetime.min.time()),
                        ended_at=datetime.combine(check_date, datetime.max.time()),
                        latitude=28.6139,
                        longitude=77.2090,
                        max_distance_meters=50,
                    )
                    db.session.add(sess)
                    db.session.flush()

                existing = Attendance.query.filter_by(
                    member_id=user.id,
                    check_in_date=check_date,
                    session_period=period
                ).first()
                if not existing:
                    att = Attendance(
                        member_id=user.id,
                        session_id=sess.id,
                        check_in_date=check_date,
                        check_in_time=datetime.strptime(
                            f"{random.randint(5,21):02d}:{random.randint(0,59):02d}:00", "%H:%M:%S"
                        ).time(),
                        session_period=period,
                        check_in_method=random.choice(["qr_scan", "manual_admin"]),
                        distance_meters=round(random.uniform(0, 45), 1),
                    )
                    db.session.add(att)

            db.session.commit()
            print(f"  [OK] Added: {data['name']} ({plan.name}, {status})")
            added += 1

        print(f"\n{'='*50}")
        print(f"  Seeding complete! Added: {added}  Skipped: {skipped}")
        print(f"  All member passwords: member123")
        print(f"{'='*50}\n")


if __name__ == "__main__":
    seed()

