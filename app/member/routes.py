import io
from datetime import date, datetime, timedelta
from flask import (Blueprint, render_template, redirect, url_for,
                   flash, request, jsonify, send_file, abort)
from flask_login import login_required, current_user
from app.extensions import db, csrf
from app.models import (Attendance, AttendanceSession, Notification, Payment,
                        SUBSCRIPTION_TIERS, get_or_create_plan_by_months, sync_expired_subscriptions)
from app.utils.geofence import (haversine_distance_meters, DEFAULT_GYM_LAT, DEFAULT_GYM_LON, DEFAULT_MAX_DISTANCE_METERS)
from app.utils.attendance import (get_current_session_period, get_session_badge_meta,
                                 get_today_active_session)
from app.member.forms import ProfileForm
from app.auth.routes import role_required

member_bp = Blueprint('member', __name__, template_folder='../templates/member')


def _get_current_member():
    """Helper to get the Member linked to the current logged-in user."""
    return current_user


# ─────────────────────────────────────────────
# Dashboard
# ─────────────────────────────────────────────
@member_bp.route('/dashboard')
@login_required
@role_required('member')
def dashboard():
    sync_expired_subscriptions()
    member = _get_current_member()
    if not member:
        flash('Member profile not found. Contact admin.', 'danger')
        return redirect(url_for('auth.logout'))

    today = date.today()

    # Days remaining on plan
    days_remaining = member.days_remaining
    is_expired = member.is_expired
    pending_payment = member.pending_payment

    # This week attendance
    week_start = today - timedelta(days=today.weekday())
    week_visits = (Attendance.query
                   .filter(Attendance.member_id == member.id,
                           Attendance.check_in_date >= week_start)
                   .count())

    # Weekly calendar — last 7 days
    weekly_calendar = []
    for i in range(6, -1, -1):
        d = today - timedelta(days=i)
        attended = Attendance.query.filter_by(
            member_id=member.id, check_in_date=d
        ).first() is not None
        weekly_calendar.append({
            'date': d,
            'day': d.strftime('%a'),
            'attended': attended,
            'is_today': d == today
        })

    # Attendance streak
    streak = _calculate_streak(member.id)

    # Monthly visits for last 6 months chart
    monthly_visits = _get_monthly_visits(member.id, 6)

    # Notifications count
    notif_count = member.unread_notifications_count

    # Prediction
    prediction = member.latest_prediction

    # Active session and today's attendance status across session periods
    active_session = get_today_active_session()
    current_period = get_current_session_period()
    current_period_meta = get_session_badge_meta(current_period)

    today_attendances = (Attendance.query
                         .filter_by(member_id=member.id, check_in_date=today)
                         .order_by(Attendance.check_in_time.asc())
                         .all())
    current_period_attendance = next((a for a in today_attendances if a.session_period == current_period), None)
    today_attendance = today_attendances[-1] if today_attendances else None

    return render_template('member/dashboard.html',
                           title='My Dashboard',
                           member=member,
                           days_remaining=days_remaining,
                           is_expired=is_expired,
                           pending_payment=pending_payment,
                           week_visits=week_visits,
                           weekly_calendar=weekly_calendar,
                           streak=streak,
                           monthly_visits=monthly_visits,
                           notif_count=notif_count,
                           prediction=prediction,
                           active_session=active_session,
                           current_period=current_period,
                           current_period_meta=current_period_meta,
                           today_attendances=today_attendances,
                           current_period_attendance=current_period_attendance,
                           today_attendance=today_attendance,
                           today=today)


def _calculate_streak(member_id: int) -> int:
    """Calculate consecutive day check-in streak."""
    today = date.today()
    streak = 0
    check_date = today
    while True:
        visit = Attendance.query.filter_by(
            member_id=member_id, check_in_date=check_date
        ).first()
        if visit:
            streak += 1
            check_date -= timedelta(days=1)
        else:
            # Allow yesterday gap if today not yet checked in
            if check_date == today:
                check_date -= timedelta(days=1)
                visit2 = Attendance.query.filter_by(
                    member_id=member_id, check_in_date=check_date
                ).first()
                if visit2:
                    streak += 1
                    check_date -= timedelta(days=1)
                    continue
            break
    return streak


def _get_monthly_visits(member_id: int, months: int) -> list:
    """Returns list of {month, count} for Chart.js."""
    result = []
    today = date.today()
    for i in range(months - 1, -1, -1):
        target_month = (today.replace(day=1) - timedelta(days=i * 28))
        month_start = target_month.replace(day=1)
        if i == 0:
            month_end = today
        else:
            next_month = (month_start + timedelta(days=32)).replace(day=1)
            month_end = next_month - timedelta(days=1)

        count = (Attendance.query
                 .filter(Attendance.member_id == member_id,
                         Attendance.check_in_date >= month_start,
                         Attendance.check_in_date <= month_end)
                 .count())
        result.append({'month': month_start.strftime('%b'), 'count': count})
    return result


# ─────────────────────────────────────────────
# ─────────────────────────────────────────────
# Check In & QR Scanner
# ─────────────────────────────────────────────
@member_bp.route('/checkin', methods=['POST'])
@login_required
@role_required('member')
def checkin():
    member = _get_current_member()
    if not member:
        flash('Member profile not found.', 'danger')
        return redirect(url_for('member.dashboard'))

    if member.is_expired or member.status == 'churned':
        flash('Your membership pass has expired. Please settle your renewal at the desk.', 'danger')
        return redirect(url_for('member.dashboard'))

    today = date.today()
    active_session = get_today_active_session()
    if not active_session:
        flash("Reception has not started an attendance session yet. Please ask the front desk to start today's session.", 'warning')
        return redirect(url_for('member.dashboard'))

    current_period = get_current_session_period()
    existing = Attendance.query.filter_by(
        member_id=member.id, check_in_date=today, session_period=current_period
    ).first()

    if existing:
        flash(f"You've already checked in for the {current_period} session today at {existing.check_in_time.strftime('%I:%M %p')}! You can check in again during the next session. 💪", 'info')
    else:
        # ── Session capacity check: max 25 members per session period ──
        SESSION_CAPACITY = 25
        session_count = Attendance.query.filter_by(
            check_in_date=today,
            session_period=current_period,
            session_id=active_session.id
        ).count()
        if session_count >= SESSION_CAPACITY:
            flash(f'⚠️ {current_period} Session is FULL! Maximum limit of {SESSION_CAPACITY} members reached ({session_count}/{SESSION_CAPACITY}). No more entries allowed for this session.', 'danger')
            return redirect(url_for('member.dashboard'))

        now = datetime.now()
        record = Attendance(
            member_id=member.id,
            session_id=active_session.id,
            check_in_date=today,
            check_in_time=now.time(),
            session_period=current_period,
            check_in_method='quick_btn'
        )
        db.session.add(record)
        db.session.commit()
        flash(f'Check-in successful for {current_period} Session at {now.strftime("%I:%M %p")}! Streak maintained! 🎉', 'success')

    return redirect(url_for('member.dashboard'))


@member_bp.route('/api/verify-qr-checkin', methods=['POST'])
@csrf.exempt
@login_required
@role_required('member')
def verify_qr_checkin():
    """Validates QR session token, enforces 50m geofence proximity, and logs check-in."""
    member = _get_current_member()
    if not member:
        return jsonify({'success': False, 'message': 'Member record not found.'}), 404

    # Expired check
    if member.is_expired or member.status == 'churned':
        return jsonify({
            'success': False,
            'error': 'subscription_expired',
            'message': 'Your membership pass has expired or is inactive. Please settle renewal at reception.'
        }), 403

    # Require an active session for today
    active_session = get_today_active_session()
    if not active_session:
        return jsonify({
            'success': False,
            'error': 'no_active_session',
            'message': "No workout session is currently active. Please ask reception to start today's session."
        }), 400

    payload = request.get_json(silent=True) or {}
    token = (payload.get('token') or payload.get('qr_data') or '').strip()

    # Sometimes QR code data is a JSON string or contains URL
    if token.startswith('{') and 'token' in token:
        try:
            import json
            parsed = json.loads(token)
            token = parsed.get('token') or parsed.get('session_token') or token
        except Exception:
            pass

    if not token:
        return jsonify({'success': False, 'message': 'Invalid or unreadable QR code payload.'}), 400

    # Validate active session token
    if active_session.session_token != token:
        # Check if the token belongs to an ended session
        ended = AttendanceSession.query.filter_by(session_token=token).first()
        if ended:
            return jsonify({
                'success': False,
                'error': 'session_ended',
                'message': f'Workout session "{ended.title}" has ended. Please scan the current live counter QR code.'
            }), 400
        return jsonify({
            'success': False,
            'error': 'invalid_token',
            'message': 'Unrecognized QR code. Please scan the official active MuscleVault display.'
        }), 400

    today = date.today()
    current_period = get_current_session_period()

    # Allow scan once per session period (e.g. Morning, Afternoon, Evening)
    existing = Attendance.query.filter_by(
        member_id=member.id,
        check_in_date=today,
        session_period=current_period
    ).first()
    if existing:
        return jsonify({
            'success': False,
            'error': 'already_checked_in_session',
            'session_period': current_period,
            'check_in_time': existing.check_in_time.strftime("%I:%M %p"),
            'message': f'You have already checked in for the {current_period} session today at {existing.check_in_time.strftime("%I:%M %p")}. You can scan again during the next session!'
        }), 400

    # ── Session capacity check: max 25 students per session period ──
    SESSION_CAPACITY = 25
    session_count = Attendance.query.filter_by(
        check_in_date=today,
        session_period=current_period,
        session_id=active_session.id
    ).count()
    if session_count >= SESSION_CAPACITY:
        return jsonify({
            'success': False,
            'error': 'session_full',
            'session_period': current_period,
            'current_count': session_count,
            'max_capacity': SESSION_CAPACITY,
            'message': f'⚠️ The {current_period} session is FULL! Maximum capacity of {SESSION_CAPACITY} students has been reached. Please attend the next available session slot.'
        }), 400

    # Geofence validation (50 meters)
    raw_lat = payload.get('latitude')
    raw_lon = payload.get('longitude')
    user_lat = None
    user_lon = None
    try:
        if raw_lat is not None and str(raw_lat).strip():
            user_lat = float(raw_lat)
        if raw_lon is not None and str(raw_lon).strip():
            user_lon = float(raw_lon)
    except (ValueError, TypeError):
        user_lat, user_lon = None, None

    center_lat = active_session.latitude if active_session.latitude is not None else DEFAULT_GYM_LAT
    center_lon = active_session.longitude if active_session.longitude is not None else DEFAULT_GYM_LON
    max_dist = active_session.max_distance_meters or DEFAULT_MAX_DISTANCE_METERS

    distance_m = None
    if user_lat is not None and user_lon is not None:
        distance_m = haversine_distance_meters(user_lat, user_lon, center_lat, center_lon)
        if distance_m is not None and distance_m > max_dist:
            return jsonify({
                'success': False,
                'error': 'geofence_exceeded',
                'distance': round(distance_m, 1),
                'max_allowed': max_dist,
                'message': f'Geofence verification failed: You are {round(distance_m)}m away from MuscleVault. Maximum allowed check-in radius is {max_dist}m. Please step closer to the kiosk.'
            }), 400
    else:
        # Default distance if coords not provided or running on localhost dev
        distance_m = 0.0

    now_time = datetime.now()
    record = Attendance(
        member_id=member.id,
        session_id=active_session.id,
        check_in_date=today,
        check_in_time=now_time.time(),
        session_period=current_period,
        check_in_method='qr_scan',
        latitude=user_lat,
        longitude=user_lon,
        distance_meters=round(distance_m, 1) if distance_m is not None else 0.0
    )
    db.session.add(record)

    # In-app notification
    notif = Notification(
        member_id=member.id,
        title=f"{current_period} Attendance Confirmed! 🔥",
        message=f"Checked into {current_period} Session at {now_time.strftime('%I:%M %p')}. Keep building!"
    )
    db.session.add(notif)
    db.session.commit()

    streak = _calculate_streak(member.id)

    return jsonify({
        'success': True,
        'message': f'{current_period} Session attendance marked successfully!',
        'session_period': current_period,
        'session_title': f"{current_period} Workout Session",
        'check_in_time': now_time.strftime('%I:%M %p'),
        'streak': streak,
        'distance_meters': round(distance_m, 1) if distance_m is not None else 0.0,
        'total_visits': member.attendance.count()
    })


# ─────────────────────────────────────────────
# Attendance History
# ─────────────────────────────────────────────
@member_bp.route('/attendance')
@login_required
@role_required('member')
def attendance():
    member = _get_current_member()
    if not member:
        return redirect(url_for('auth.logout'))

    page = request.args.get('page', 1, type=int)
    attendance_page = (Attendance.query
                       .filter_by(member_id=member.id)
                       .order_by(Attendance.check_in_date.desc(), Attendance.check_in_time.desc())
                       .paginate(page=page, per_page=20, error_out=False))

    # Active session and today's attendance status across session periods
    active_session = get_today_active_session()
    current_period = get_current_session_period()
    current_period_meta = get_session_badge_meta(current_period)

    today = date.today()
    today_attendances = (Attendance.query
                         .filter_by(member_id=member.id, check_in_date=today)
                         .order_by(Attendance.check_in_time.asc())
                         .all())
    current_period_attendance = next((a for a in today_attendances if a.session_period == current_period), None)
    today_attendance = today_attendances[-1] if today_attendances else None
    streak = _calculate_streak(member.id)

    # Build calendar for current month
    today = date.today()
    month_start = today.replace(day=1)
    next_month = (month_start + timedelta(days=32)).replace(day=1)
    month_end = next_month - timedelta(days=1)

    month_attendance = (Attendance.query
                        .filter(Attendance.member_id == member.id,
                                Attendance.check_in_date >= month_start,
                                Attendance.check_in_date <= month_end)
                        .all())
    attended_dates = {a.check_in_date for a in month_attendance}

    # Build calendar grid
    calendar_days = []
    # Pad to start of week
    first_weekday = month_start.weekday()  # Monday=0
    for _ in range(first_weekday):
        calendar_days.append(None)
    d = month_start
    while d <= month_end:
        calendar_days.append({
            'date': d,
            'day': d.day,
            'attended': d in attended_dates,
            'is_today': d == today
        })
        d += timedelta(days=1)

    return render_template('member/attendance.html',
                           title='My Attendance',
                           member=member,
                           attendance_page=attendance_page,
                           calendar_days=calendar_days,
                           month_label=today.strftime('%B %Y'),
                           total_visits=member.attendance.count(),
                           active_session=active_session,
                           current_period=current_period,
                           current_period_meta=current_period_meta,
                           today_attendances=today_attendances,
                           current_period_attendance=current_period_attendance,
                           today_attendance=today_attendance,
                           streak=streak,
                           today=today)


# ─────────────────────────────────────────────
# Notifications
# ─────────────────────────────────────────────
@member_bp.route('/notifications')
@login_required
@role_required('member')
def notifications():
    member = _get_current_member()
    if not member:
        return redirect(url_for('auth.logout'))

    notifs = member.notifications.all()
    # Mark all as read
    for n in notifs:
        if not n.is_read:
            n.is_read = True
    db.session.commit()

    return render_template('member/notifications.html',
                           title='Notifications',
                           member=member,
                           notifications=notifs)


# ─────────────────────────────────────────────
# Profile
# ─────────────────────────────────────────────
@member_bp.route('/profile', methods=['GET', 'POST'])
@login_required
@role_required('member')
def profile():
    member = _get_current_member()
    if not member:
        return redirect(url_for('auth.logout'))

    form = ProfileForm()

    if request.method == 'GET':
        form.name.data = current_user.name
        form.phone.data = member.phone
        form.weekly_visit_goal.data = member.weekly_visit_goal

    if form.validate_on_submit():
        current_user.name = form.name.data.strip()
        member.phone = form.phone.data.strip() if form.phone.data else None
        member.weekly_visit_goal = form.weekly_visit_goal.data or 3
        db.session.commit()
        flash('Profile updated successfully! ✅', 'success')
        return redirect(url_for('member.profile'))

    return render_template('member/profile.html',
                           title='My Profile',
                           member=member,
                           form=form)


# ─────────────────────────────────────────────
# Member Transactions & Receipts
# ─────────────────────────────────────────────
@member_bp.route('/transactions')
@login_required
@role_required('member')
def transactions():
    member = _get_current_member()
    if not member:
        return redirect(url_for('auth.logout'))

    payments = member.payments.order_by(Payment.due_date.desc()).all()
    total_paid = sum(p.amount for p in payments if p.status in ('paid', 'late'))
    overdue_amount = sum(p.amount for p in payments if p.status == 'missed')

    return render_template('member/transactions.html',
                           title='My Invoices & Payment Receipts',
                           member=member,
                           payments=payments,
                           total_paid=total_paid,
                           overdue_amount=overdue_amount)


@member_bp.route('/receipt/<int:payment_id>/view')
@login_required
@role_required('member')
def view_receipt(payment_id):
    """Inline view of the PDF tax invoice receipt in browser."""
    from app.services.pdf_service import generate_payment_receipt_pdf
    member = _get_current_member()
    if not member:
        abort(403)

    payment = Payment.query.get_or_404(payment_id)
    if payment.member_id != member.id:
        abort(403)

    pdf_bytes = generate_payment_receipt_pdf(payment)
    filename = f"Receipt_{payment.transaction_id or f'TXN_{payment.id}'}.pdf"
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype='application/pdf',
        as_attachment=False,
        download_name=filename
    )


@member_bp.route('/receipt/<int:payment_id>/download')
@login_required
@role_required('member')
def download_receipt(payment_id):
    from app.services.pdf_service import generate_payment_receipt_pdf
    member = _get_current_member()
    if not member:
        abort(403)

    payment = Payment.query.get_or_404(payment_id)
    if payment.member_id != member.id:
        abort(403)

    pdf_bytes = generate_payment_receipt_pdf(payment)
    filename = f"Receipt_{payment.transaction_id or f'TXN_{payment.id}'}.pdf"
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype='application/pdf',
        as_attachment=True,
        download_name=filename
    )


@member_bp.route('/pay/<int:payment_id>', methods=['GET', 'POST'])
@login_required
@role_required('member')
def pay_bill(payment_id):
    """Payment checkout page for member to approve renewal request and pay bill."""
    member = _get_current_member()
    if not member:
        abort(403)
    payment = Payment.query.get_or_404(payment_id)
    if payment.member_id != member.id:
        abort(403)

    if payment.status == 'paid':
        flash('This bill has already been settled! You can view or download your receipt.', 'info')
        return redirect(url_for('member.transactions'))

    # Detect months from payment notes or amount
    months = 1
    if payment.notes:
        if '6 Month' in payment.notes:
            months = 6
        elif '3 Month' in payment.notes:
            months = 3
        elif '1 Month' in payment.notes:
            months = 1
    elif payment.amount >= 8000:
        months = 6
    elif payment.amount >= 3000:
        months = 3

    tier = SUBSCRIPTION_TIERS.get(months, SUBSCRIPTION_TIERS[1])
    days = tier['days']

    if request.method == 'POST':
        payment_method = request.form.get('payment_method', 'UPI').strip()
        if payment_method not in ('UPI', 'Card'):
            payment_method = 'UPI'

        today = date.today()
        base_date = member.renewal_date if (member.renewal_date and member.renewal_date >= today) else today
        new_renewal_date = base_date + timedelta(days=days)

        txn_id = f"TXN-PAY-{datetime.now().strftime('%Y%m%d%H%M')}-{payment.id:04d}"

        payment.status = 'paid'
        payment.paid_date = today
        payment.payment_method = payment_method
        # Update member plan to match renewed subscription!
        new_plan = get_or_create_plan_by_months(months)
        if new_plan:
            member.plan_id = new_plan.id

        # Reactivate member
        member.status = 'active'
        member.renewal_date = new_renewal_date
        member.update_tenure()

        # Confirmation notification
        notif = Notification(
            member_id=member.id,
            title="Payment Approved & Subscription Active! 🎉",
            message=f"Your payment of ₹{payment.amount:,.0f} via {payment_method} has been received. Your gym membership is active until {new_renewal_date.strftime('%d %b %Y')}."
        )
        db.session.add(notif)
        db.session.commit()

        flash(f"Payment successful! 🎉 Your membership has been activated until {new_renewal_date.strftime('%d %b %Y')}. Receipt #{txn_id} is generated.", 'success')
        return redirect(url_for('member.transactions'))

    return render_template('member/pay.html',
                           title=f'Approve & Pay Bill #{payment.transaction_id or payment.id}',
                           member=member,
                           payment=payment,
                           tier=tier,
                           months=months)


# ─────────────────────────────────────────────
# Member Self-Service Subscription Renewal
# ─────────────────────────────────────────────
@member_bp.route('/renew', methods=['GET', 'POST'])
@login_required
@role_required('member')
def renew_membership():
    """
    Self-service renewal portal for members.
    Allows early renewal (e.g., within 15 days of expiry).
    The new subscription period automatically starts AFTER the existing membership finishes!
    """
    sync_expired_subscriptions()
    member = _get_current_member()
    if not member:
        return redirect(url_for('auth.logout'))

    today = date.today()
    is_active = bool(member.renewal_date and member.renewal_date >= today)
    base_date = member.renewal_date if is_active else today
    days_left = member.days_remaining if member.days_remaining is not None else 0

    if request.method == 'POST':
        months = request.form.get('months', type=int, default=1)
        payment_method = request.form.get('payment_method', 'UPI').strip()
        if payment_method not in ('UPI', 'Card'):
            payment_method = 'UPI'

        tier = SUBSCRIPTION_TIERS.get(months, SUBSCRIPTION_TIERS[1])
        amount = tier['price']
        days = tier['days']

        # Core logic: If membership is still active, new pass starts strictly after current pass finishes!
        effective_start_date = member.renewal_date if (member.renewal_date and member.renewal_date >= today) else today
        new_renewal_date = effective_start_date + timedelta(days=days)

        txn_id = f"TXN-RNW-{datetime.now().strftime('%Y%m%d%H%M')}-{member.id:04d}"
        notes = f"Online Membership Renewal ({tier['name']})"

        # 1. Record completed transaction
        payment = Payment(
            transaction_id=txn_id,
            member_id=member.id,
            amount=amount,
            due_date=today,
            paid_date=today,
            payment_method=payment_method,
            status='paid',
            notes=notes
        )
        db.session.add(payment)

        # 2. Dismiss any existing missed/pending bill
        pending = member.payments.filter_by(status='missed').first()
        if pending:
            db.session.delete(pending)

        # 3. Update plan & extend renewal date seamlessly
        new_plan = get_or_create_plan_by_months(months)
        if new_plan:
            member.plan_id = new_plan.id

        member.status = 'active'
        member.renewal_date = new_renewal_date
        member.update_tenure()

        # 4. Confirmation notification
        start_desc = f"starting on {effective_start_date.strftime('%d %b %Y')} (after current pass finishes)" if is_active else "starting today"
        notif = Notification(
            member_id=member.id,
            title="Membership Renewed & Extended Successfully! 🎉",
            message=(
                f"Your payment of ₹{amount:,.0f} for {tier['name']} via {payment_method} was successful. "
                f"Your subscription has been extended {start_desc} through {new_renewal_date.strftime('%d %b %Y')}."
            )
        )
        db.session.add(notif)
        db.session.commit()

        flash(
            f"Membership renewed successfully! 🎉 Your {tier['name']} is active through {new_renewal_date.strftime('%d %b %Y')}. Receipt #{txn_id} is available in Transactions.",
            'success'
        )
        return redirect(url_for('member.transactions'))

    return render_template(
        'member/renew.html',
        title='Renew Membership Pass',
        member=member,
        today=today,
        base_date=base_date,
        is_active=is_active,
        days_left=days_left,
        subscription_tiers=SUBSCRIPTION_TIERS
    )


# ─────────────────────────────────────────────
# AI Diet & Nutrition Planner
# ─────────────────────────────────────────────
@member_bp.route('/diet-plan', methods=['GET', 'POST'])
@login_required
@role_required('member')
def diet_plan():
    """Member AI Diet Prediction & Daily Meal Chart."""
    member = _get_current_member()
    if not member:
        return redirect(url_for('auth.logout'))

    from app.services.diet_service import calculate_nutrition_profile
    import json

    if request.method == 'POST':
        try:
            weight_kg = float(request.form.get('weight_kg', 70))
            if 'height_feet' in request.form:
                try:
                    ft = float(request.form.get('height_feet', 5))
                    inches = float(request.form.get('height_inches', 0) or 0)
                    if ft % 1 != 0 and inches == 0:
                        inches = round((ft % 1) * 10, 1)
                        ft = int(ft)
                    height_cm = round((ft * 30.48) + (inches * 2.54), 1)
                except (ValueError, TypeError):
                    height_cm = float(request.form.get('height_cm', 172))
            else:
                height_cm = float(request.form.get('height_cm', 172))

            age = int(request.form.get('age', 25))
            gender = request.form.get('gender', 'male')
            activity_level = request.form.get('activity_level', 'moderate')
            goal = request.form.get('goal', 'weight_loss')
            diet_preference = request.form.get('diet_preference', 'veg')
            target_weight_raw = request.form.get('target_weight_kg', '')
            target_weight_kg = float(target_weight_raw) if target_weight_raw else None
            allergies_selected = request.form.getlist('allergies')
            allergy_notes = request.form.get('allergy_notes', '').strip()

            # Calculate complete nutrition & 8-stage meal chart (with allergy adaptation)
            profile = calculate_nutrition_profile(
                weight_kg=weight_kg,
                height_cm=height_cm,
                age=age,
                gender=gender,
                activity_level=activity_level,
                goal=goal,
                diet_preference=diet_preference,
                target_weight_kg=target_weight_kg,
                allergies=allergies_selected,
                allergy_notes=allergy_notes
            )

            member.weight_kg = profile['weight_kg']
            member.target_weight_kg = profile['target_weight_kg']
            member.height_cm = profile['height_cm']
            member.age = profile['age']
            member.gender = profile['gender']
            member.activity_level = profile['activity_level']
            member.goal = profile['goal']
            member.diet_preference = profile['diet_preference']
            member.allergies = profile.get('allergies', '')
            member.allergy_symptoms = profile.get('allergy_notes', '')
            member.bmi = profile['bmi']
            member.bmr = profile['bmr']
            member.tdee = profile['tdee']
            member.target_calories = profile['target_calories']
            member.protein_g = profile['protein_g']
            member.carbs_g = profile['carbs_g']
            member.fats_g = profile['fats_g']
            member.water_liters = profile['water_liters']
            member.meal_plan_json = json.dumps(profile['meal_plan'])
            member.diet_updated_at = datetime.utcnow()
            db.session.commit()

            flash('AI Diet Plan & Day Meal Chart successfully generated! 🥗', 'success')
            return redirect(url_for('member.diet_plan'))
        except Exception as e:
            flash(f'Error calculating diet plan: {str(e)}', 'danger')

    active_plan = member.latest_diet_plan
    meal_plan = active_plan.get_meal_plan() if active_plan else []

    # Calculate feet and inches for pre-populating form
    current_cm = active_plan.height_cm if (active_plan and active_plan.height_cm) else (member.height_cm or 172.0)
    total_inches = (current_cm or 172.0) / 2.54
    diet_plan_feet = int(total_inches // 12)
    diet_plan_inches = int(round(total_inches % 12))
    if diet_plan_inches >= 12:
        diet_plan_feet += 1
        diet_plan_inches = 0

    return render_template('member/diet_plan.html',
                           title='AI Diet Plan & Day Chart',
                           member=member,
                           diet_plan=active_plan,
                           meal_plan=meal_plan,
                           diet_plan_feet=diet_plan_feet,
                           diet_plan_inches=diet_plan_inches)


@member_bp.route('/diet-plan/view')
@login_required
@role_required('member')
def view_diet_plan():
    """Inline view of the PDF Day Diet Chart in browser tab."""
    member = _get_current_member()
    if not member or not member.latest_diet_plan:
        flash('Please generate a diet plan first!', 'info')
        return redirect(url_for('member.diet_plan'))

    from app.services.pdf_diet_service import generate_diet_plan_pdf
    pdf_bytes = generate_diet_plan_pdf(member.latest_diet_plan)
    filename = f"Diet_Chart_{member.user.name.replace(' ', '_')}.pdf"
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype='application/pdf',
        as_attachment=False,
        download_name=filename
    )


@member_bp.route('/diet-plan/download')
@login_required
@role_required('member')
def download_diet_plan():
    """Download the PDF Day Diet Chart file."""
    member = _get_current_member()
    if not member or not member.latest_diet_plan:
        flash('Please generate a diet plan first!', 'info')
        return redirect(url_for('member.diet_plan'))

    from app.services.pdf_diet_service import generate_diet_plan_pdf
    pdf_bytes = generate_diet_plan_pdf(member.latest_diet_plan)
    filename = f"Diet_Chart_{member.user.name.replace(' ', '_')}.pdf"
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype='application/pdf',
        as_attachment=True,
        download_name=filename
    )

