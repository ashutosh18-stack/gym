import json
from datetime import datetime, date, timedelta
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db


class User(UserMixin, db.Model):
    """
    Unified high-performance User model.
    Combines authentication, member profile, churn intelligence, and AI diet plans
    into a single unified, indexed table to achieve instant load times.
    """
    __tablename__ = 'users'

    # Authentication & Core Identity
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum('admin', 'member', name='user_roles'), nullable=False, default='member')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Member Profile Details
    plan_id = db.Column(db.Integer, db.ForeignKey('membership_plans.id', ondelete='SET NULL'), nullable=True, index=True)
    join_date = db.Column(db.Date, default=date.today, nullable=True)
    renewal_date = db.Column(db.Date, nullable=True)
    status = db.Column(db.String(32), default='active', nullable=False)  # 'active', 'at_risk', 'churned'
    phone = db.Column(db.String(20), nullable=True)
    tenure_months = db.Column(db.Integer, default=0, nullable=False)
    weekly_visit_goal = db.Column(db.Integer, default=3, nullable=False)

    # Churn Risk Analytics (Integrated from ML model)
    churn_probability = db.Column(db.Float, default=0.0, nullable=False)
    risk_level = db.Column(db.String(32), default='Low', nullable=False)  # 'Low', 'Medium', 'High'
    top_reason = db.Column(db.String(512), nullable=True)
    predicted_on = db.Column(db.DateTime, default=datetime.utcnow, nullable=True)
    model_version = db.Column(db.String(50), default='RandomForest_v1', nullable=True)

    # AI Diet & Nutrition Plan (Stored directly for fast loading)
    weight_kg = db.Column(db.Float, nullable=True)
    target_weight_kg = db.Column(db.Float, nullable=True)
    height_cm = db.Column(db.Float, nullable=True)
    age = db.Column(db.Integer, nullable=True)
    gender = db.Column(db.String(10), default='male', nullable=True)
    activity_level = db.Column(db.String(20), default='moderate', nullable=True)
    goal = db.Column(db.String(30), default='weight_loss', nullable=True)
    diet_preference = db.Column(db.String(20), default='veg', nullable=True)
    bmi = db.Column(db.Float, nullable=True)
    bmr = db.Column(db.Float, nullable=True)
    tdee = db.Column(db.Float, nullable=True)
    target_calories = db.Column(db.Float, nullable=True)
    protein_g = db.Column(db.Float, nullable=True)
    carbs_g = db.Column(db.Float, nullable=True)
    fats_g = db.Column(db.Float, nullable=True)
    water_liters = db.Column(db.Float, nullable=True)
    allergies = db.Column(db.String(255), nullable=True)  # e.g. "lactose,gluten,nuts"
    allergy_symptoms = db.Column(db.Text, nullable=True)  # Manual typing method
    meal_plan_json = db.Column(db.Text, nullable=True)
    diet_updated_at = db.Column(db.DateTime, nullable=True)

    # Relationships
    plan = db.relationship('MembershipPlan', back_populates='members')
    attendance = db.relationship('Attendance', back_populates='member',
                                 cascade='all, delete-orphan', lazy='dynamic',
                                 order_by='Attendance.check_in_date.desc()')
    payments = db.relationship('Payment', back_populates='member',
                               cascade='all, delete-orphan', lazy='dynamic',
                               order_by='Payment.due_date.desc()')
    notifications = db.relationship('Notification', foreign_keys='Notification.member_id',
                                    back_populates='member', cascade='all, delete-orphan',
                                    lazy='dynamic', order_by='Notification.created_at.desc()')
    sent_notifications = db.relationship('Notification', foreign_keys='Notification.admin_id',
                                         back_populates='admin', lazy='dynamic')

    def __init__(self, **kwargs):
        # Handle backwards-compatibility parameters
        if 'user_id' in kwargs:
            uid = kwargs.pop('user_id')
            if 'id' not in kwargs:
                kwargs['id'] = uid
        kwargs.pop('is_active', None)
        super().__init__(**kwargs)

    # Authentication Helpers
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def is_admin(self):
        return self.role == 'admin'

    def is_member(self):
        return self.role == 'member'

    # Backwards Compatibility Accessors
    @property
    def member(self):
        return self

    @property
    def user(self):
        return self

    @property
    def user_id(self):
        return self.id

    @property
    def member_id(self):
        return self.id

    @property
    def latest_prediction(self):
        return self

    @property
    def latest_diet_plan(self):
        return self if self.weight_kg is not None else None

    @property
    def diet_plans(self):
        return [self] if self.weight_kg is not None else []

    @property
    def churn_predictions(self):
        return [self]

    @property
    def retention_actions(self):
        return self.notifications.filter(Notification.admin_id.isnot(None))

    def get_meal_plan(self):
        """Deserializes JSON day chart for member meal planning."""
        if not self.meal_plan_json:
            return []
        try:
            return json.loads(self.meal_plan_json)
        except Exception:
            return []

    @property
    def days_remaining(self):
        if self.renewal_date:
            delta = self.renewal_date - date.today()
            return max(delta.days, 0)
        return None

    @property
    def unread_notifications_count(self):
        return self.notifications.filter_by(is_read=False).count()

    def update_tenure(self):
        if self.join_date:
            delta = date.today() - self.join_date
            self.tenure_months = max(delta.days // 30, 0)

    @property
    def is_expired(self):
        """Returns True if renewal_date is strictly in the past."""
        if self.renewal_date:
            return self.renewal_date < date.today()
        return False

    @property
    def pending_payment(self):
        """Returns the latest unpaid/missed bill or renewal request if any."""
        return self.payments.filter_by(status='missed').order_by(Payment.due_date.desc()).first()

    def auto_deactivate_if_expired(self):
        """Automatically deactivates account if subscription duration is over."""
        if self.is_expired and self.status != 'churned':
            self.status = 'churned'
            return True
        return False

    def __repr__(self):
        return f'<User id={self.id} email={self.email} role={self.role} status={self.status}>'


class MembershipPlan(db.Model):
    """Membership plan types with pricing and duration."""
    __tablename__ = 'membership_plans'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)  # 1 Month, 3 Months, 6 Months
    price = db.Column(db.Float, nullable=False)
    duration_days = db.Column(db.Integer, nullable=False, default=30)
    description = db.Column(db.Text, nullable=True)

    # Relationships
    members = db.relationship('User', back_populates='plan', lazy='dynamic')

    def __repr__(self):
        return f'<MembershipPlan {self.name} (Rs.{self.price})>'


class AttendanceSession(db.Model):
    """Admin attendance sessions (Morning, Evening, etc.) with dynamic QR tokens and geofencing."""
    __tablename__ = 'attendance_sessions'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False, default='Morning Workout Session')
    session_date = db.Column(db.Date, nullable=False, default=date.today)
    session_token = db.Column(db.String(64), unique=True, nullable=False, index=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    ended_at = db.Column(db.DateTime, nullable=True)
    latitude = db.Column(db.Float, nullable=True)
    longitude = db.Column(db.Float, nullable=True)
    max_distance_meters = db.Column(db.Integer, default=50, nullable=False)
    created_by_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)

    # Relationships
    attendances = db.relationship('Attendance', back_populates='session', lazy='dynamic')
    created_by = db.relationship('User', foreign_keys=[created_by_id])

    def __repr__(self):
        return f'<AttendanceSession id={self.id} title={self.title} active={self.is_active}>'


class Attendance(db.Model):
    """Daily gym check-in records linked directly to users."""
    __tablename__ = 'attendance'

    id = db.Column(db.Integer, primary_key=True)
    member_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'),
                          nullable=False, index=True)
    session_id = db.Column(db.Integer, db.ForeignKey('attendance_sessions.id', ondelete='SET NULL'),
                           nullable=True, index=True)
    check_in_date = db.Column(db.Date, nullable=False, default=date.today)
    check_in_time = db.Column(db.Time, nullable=False, default=datetime.utcnow)
    session_period = db.Column(db.String(32), default='Morning', nullable=False)  # 'Morning', 'Afternoon', 'Evening'
    check_in_method = db.Column(db.String(32), default='qr_scan', nullable=False)  # 'qr_scan', 'manual_admin'
    latitude = db.Column(db.Float, nullable=True)
    longitude = db.Column(db.Float, nullable=True)
    distance_meters = db.Column(db.Float, nullable=True)

    # Relationships
    member = db.relationship('User', back_populates='attendance')
    session = db.relationship('AttendanceSession', back_populates='attendances')

    __table_args__ = (
        db.UniqueConstraint('member_id', 'check_in_date', 'session_period', name='uq_member_session_checkin'),
    )

    def __repr__(self):
        return f'<Attendance member={self.member_id} date={self.check_in_date} session={self.session_period}>'


class Payment(db.Model):
    """Payment records for tracking transactions, receipts, and dues."""
    __tablename__ = 'payments'

    id = db.Column(db.Integer, primary_key=True)
    transaction_id = db.Column(db.String(60), unique=True, nullable=True, index=True)
    member_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'),
                          nullable=False, index=True)
    amount = db.Column(db.Float, nullable=False)
    due_date = db.Column(db.Date, nullable=False)
    paid_date = db.Column(db.Date, nullable=True)
    payment_method = db.Column(db.String(30), default='UPI', nullable=True)  # UPI, Card
    status = db.Column(db.Enum('paid', 'late', 'missed', name='payment_status_enum'),
                       nullable=False, default='paid')
    notes = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    member = db.relationship('User', back_populates='payments')

    @property
    def plan_name(self):
        """Returns the specific plan name for this transaction based on notes or amount."""
        if self.notes:
            if '6 Month' in self.notes:
                return '6 Months'
            elif '3 Month' in self.notes:
                return '3 Months'
            elif '1 Month' in self.notes:
                return '1 Month'
        if self.amount >= 8000:
            return '6 Months'
        elif self.amount >= 3000:
            return '3 Months'
        elif self.amount >= 1000:
            return '1 Month'
        if self.member and self.member.plan:
            return self.member.plan.name
        return '1 Month'

    @property
    def duration_days(self):
        if '6' in self.plan_name:
            return 180
        elif '3' in self.plan_name:
            return 90
        return 30

    def __repr__(self):
        return f'<Payment {self.transaction_id or self.id} member={self.member_id} amount=Rs.{self.amount} status={self.status}>'


class Notification(db.Model):
    """Unified communications & retention actions model."""
    __tablename__ = 'notifications'

    id = db.Column(db.Integer, primary_key=True)
    member_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'),
                          nullable=False, index=True)
    admin_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'),
                         nullable=True, index=True)
    action_type = db.Column(db.String(32), default='general', nullable=False)  # 'general', 'discount_offer', 'reminder', 'call', 'email'
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(32), default='sent', nullable=False)  # 'sent', 'viewed', 'redeemed'
    is_read = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    member = db.relationship('User', foreign_keys=[member_id], back_populates='notifications')
    admin = db.relationship('User', foreign_keys=[admin_id], back_populates='sent_notifications')

    # Synonym for backwards-compatibility with RetentionAction queries
    sent_on = db.synonym('created_at')

    def __repr__(self):
        return f'<Notification id={self.id} member={self.member_id} title="{self.title}" read={self.is_read}>'


# ─────────────────────────────────────────────
# Backwards Compatibility Aliases
# ─────────────────────────────────────────────
Member = User
ChurnPrediction = User
DietPlan = User
RetentionAction = Notification


SUBSCRIPTION_TIERS = {
    1: {'name': '1 Month Subscription', 'months': 1, 'price': 1500.0, 'days': 30},
    3: {'name': '3 Months Subscription', 'months': 3, 'price': 3500.0, 'days': 90},
    6: {'name': '6 Months Subscription', 'months': 6, 'price': 8500.0, 'days': 180},
}


def get_or_create_plan_by_months(months: int) -> MembershipPlan:
    """Helper to fetch or link the correct MembershipPlan row for given duration."""
    days = months * 30
    plan = MembershipPlan.query.filter_by(duration_days=days).first()
    if not plan:
        name = f"{months} Month{'s' if months > 1 else ''}"
        price = SUBSCRIPTION_TIERS.get(months, {}).get('price', 1500.0)
        plan = MembershipPlan(name=name, price=price, duration_days=days, description=f"{name} membership plan")
        db.session.add(plan)
        db.session.flush()
    return plan


def check_and_send_renewal_reminders():
    """
    Automatically checks active/at-risk members with <= 15 days remaining
    and creates an in-app reminder notification with early renewal notice.
    """
    today = date.today()
    fifteen_days_ahead = today + timedelta(days=15)

    upcoming_members = User.query.filter(
        User.role == 'member',
        User.status.in_(['active', 'at_risk']),
        User.renewal_date != None,
        User.renewal_date >= today,
        User.renewal_date <= fifteen_days_ahead
    ).all()

    reminders_sent = 0
    for m in upcoming_members:
        days_left = (m.renewal_date - today).days
        # Check if a reminder for this renewal cycle was already generated in the last 15 days
        cutoff = datetime.combine(today - timedelta(days=15), datetime.min.time())
        existing = m.notifications.filter(
            Notification.action_type == 'reminder',
            Notification.created_at >= cutoff
        ).first()

        if not existing:
            plan_name = m.plan.name if m.plan else 'MuscleVault'
            expiry_str = m.renewal_date.strftime('%d %b %Y')
            days_str = f"{days_left} day{'s' if days_left != 1 else ''}" if days_left > 0 else "today"

            notif = Notification(
                member_id=m.id,
                action_type='reminder',
                title=f"🔔 Membership Renewal Reminder ({days_str} left)",
                message=(
                    f"Your {plan_name} membership expires on {expiry_str} ({days_str} remaining). "
                    f"You can renew early now to maintain uninterrupted gym access. "
                    f"Your new membership will automatically begin on {expiry_str} after your current plan finishes!"
                ),
                status='sent',
                is_read=False,
            )
            db.session.add(notif)
            reminders_sent += 1

    if reminders_sent > 0:
        db.session.commit()
    return reminders_sent


def sync_expired_subscriptions():
    """
    Checks all active/at-risk members:
    1. Automatically deactivates those whose subscription duration has expired.
    2. Sends 15-day early renewal reminders so members can pay and auto-extend.
    """
    today = date.today()
    expired_members = User.query.filter(
        User.role == 'member',
        User.status != 'churned',
        User.renewal_date != None,
        User.renewal_date < today
    ).all()
    count = 0
    for m in expired_members:
        m.status = 'churned'
        count += 1
    if count > 0:
        db.session.commit()

    # Automatically issue 15-day reminders for members nearing expiration
    try:
        check_and_send_renewal_reminders()
    except Exception:
        pass

    return count
