from datetime import date, timedelta
from functools import wraps
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_user, logout_user, login_required, current_user
from app.extensions import db
from app.models import User, MembershipPlan
from app.auth.forms import LoginForm, RegistrationForm

auth_bp = Blueprint('auth', __name__, template_folder='../templates/auth')


def role_required(*roles):
    """Decorator to restrict access by user role."""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for('auth.login'))
            if current_user.role not in roles:
                abort(403)
            return f(*args, **kwargs)
        return decorated_function
    return decorator


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return _redirect_by_role(current_user)

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower().strip()).first()
        if user and user.check_password(form.password.data):
            login_user(user, remember=form.remember_me.data)
            flash(f'Welcome back, {user.name}! 👋', 'success')
            next_page = request.args.get('next')
            if next_page:
                return redirect(next_page)
            return _redirect_by_role(user)
        else:
            flash('Invalid email or password. Please try again.', 'danger')

    return render_template('auth/login.html', form=form, title='Sign In')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return _redirect_by_role(current_user)

    form = RegistrationForm()
    if form.validate_on_submit():
        # Get default plan (1 Month or first available plan)
        default_plan = MembershipPlan.query.filter_by(name='1 Month').first() or MembershipPlan.query.first()

        # Create unified member user
        today = date.today()
        renewal = today + timedelta(days=30)
        user = User(
            name=form.name.data.strip(),
            email=form.email.data.lower().strip(),
            role='member',
            plan_id=default_plan.id if default_plan else None,
            join_date=today,
            renewal_date=renewal,
            status='active',
            phone=form.phone.data.strip() if form.phone.data else None,
            tenure_months=0,
            weekly_visit_goal=3,
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()

        flash('Account created successfully! Please sign in.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/register.html', form=form, title='Create Account')


@auth_bp.route('/logout')
@login_required
def logout():
    name = current_user.name
    logout_user()
    flash(f'Goodbye, {name}! You have been logged out.', 'info')
    return redirect(url_for('auth.login'))


@auth_bp.errorhandler(403)
def forbidden(e):
    return render_template('errors/403.html'), 403


def _redirect_by_role(user):
    if user.role == 'admin':
        return redirect(url_for('admin.dashboard'))
    return redirect(url_for('member.dashboard'))
