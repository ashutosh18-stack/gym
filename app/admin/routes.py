import io
import secrets
from collections import defaultdict
from datetime import date, datetime, timedelta
from flask import (Blueprint, render_template, redirect, url_for,
                   flash, request, jsonify, send_file)
from flask_login import login_required, current_user
from sqlalchemy import func, desc
from app.extensions import db
from app.models import (User, Member, MembershipPlan, Attendance, AttendanceSession,
                         Notification, Payment, SUBSCRIPTION_TIERS,
                         get_or_create_plan_by_months, sync_expired_subscriptions)
from app.utils.geofence import (DEFAULT_GYM_LAT, DEFAULT_GYM_LON, DEFAULT_MAX_DISTANCE_METERS)
from app.utils.attendance import (get_current_session_period, get_session_badge_meta,
                                 get_today_active_session)
from app.admin.forms import AddMemberForm, EditMemberForm, RetentionActionForm
from app.auth.routes import role_required

admin_bp = Blueprint('admin', __name__, template_folder='../templates/admin')

MEMBERS_PER_PAGE = 15


# ─────────────────────────────────────────────
# Dashboard
# ─────────────────────────────────────────────
@admin_bp.route('/dashboard')
@login_required
@role_required('admin')
def dashboard():
    # Automatically deactivate expired subscriptions
    sync_expired_subscriptions()

    total_members = User.query.filter_by(role='member').count()
    active_members = User.query.filter_by(role='member', status='active').count()
    at_risk_members = User.query.filter_by(role='member', status='at_risk').count()
    churned_members = User.query.filter_by(role='member', status='churned').count()

    churn_rate = (churned_members / total_members * 100) if total_members > 0 else 0

    # Revenue at risk (High-risk members' plan prices) - direct plan relation
    high_risk_members = User.query.filter_by(role='member', risk_level='High').all()
    revenue_at_risk = sum(m.plan.price for m in high_risk_members if m.plan)

    # Risk distribution counts - fast indexed lookups
    high_count = User.query.filter_by(role='member', risk_level='High').count()
    medium_count = User.query.filter_by(role='member', risk_level='Medium').count()
    low_count = User.query.filter_by(role='member', risk_level='Low').count()

    # Monthly churn trend — last 6 months
    monthly_trend = _get_monthly_churn_trend(6)

    # Recent at-risk members - fast single table query
    recent_at_risk = (User.query
                       .filter(User.role == 'member', User.status.in_(['at_risk', 'churned']))
                       .order_by(desc(User.churn_probability))
                       .limit(5).all())

    return render_template('admin/dashboard.html',
                           title='Admin Dashboard',
                           total_members=total_members,
                           active_members=active_members,
                           at_risk_members=at_risk_members,
                           churned_members=churned_members,
                           churn_rate=round(churn_rate, 1),
                           revenue_at_risk=round(revenue_at_risk, 2),
                           high_count=high_count,
                           medium_count=medium_count,
                           low_count=low_count,
                           monthly_trend=monthly_trend,
                           recent_at_risk=recent_at_risk)


def _get_monthly_churn_trend(months=6):
    """Returns list of {month, churn_rate} for the last N months."""
    result = []
    today = date.today()
    for i in range(months - 1, -1, -1):
        target = today.replace(day=1) - timedelta(days=i * 30)
        month_str = target.strftime('%b %Y')
        total = User.query.filter(User.role == 'member', User.join_date <= target).count() or 1
        churned = User.query.filter(
            User.role == 'member',
            User.status == 'churned',
            User.join_date <= target
        ).count()
        result.append({'month': month_str, 'churn_rate': round(churned / total * 100, 1)})
    return result


# ─────────────────────────────────────────────
# Members List
# ─────────────────────────────────────────────
@admin_bp.route('/members')
@login_required
@role_required('admin')
def members_list():
    sync_expired_subscriptions()

    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()
    risk_filter = request.args.get('risk', '').strip()
    status_filter = request.args.get('status', '').strip()

    query = User.query.filter_by(role='member')

    if search:
        query = query.filter(
            (User.name.ilike(f'%{search}%')) |
            (User.email.ilike(f'%{search}%')) |
            (User.phone.ilike(f'%{search}%'))
        )
    if risk_filter:
        query = query.filter(User.risk_level == risk_filter)
    if status_filter:
        query = query.filter(User.status == status_filter)

    members_page = query.order_by(desc(User.churn_probability)).paginate(
        page=page, per_page=MEMBERS_PER_PAGE, error_out=False
    )

    return render_template('admin/members_list.html',
                           title='All Members',
                           members_page=members_page,
                           search=search,
                           risk_filter=risk_filter,
                           status_filter=status_filter)


# ─────────────────────────────────────────────
# Member Detail
# ─────────────────────────────────────────────
@admin_bp.route('/members/<int:member_id>')
@login_required
@role_required('admin')
def member_detail(member_id):
    sync_expired_subscriptions()
    member = Member.query.get_or_404(member_id)
    prediction = member.latest_prediction
    action_form = RetentionActionForm()
    plans = MembershipPlan.query.all()

    # Attendance history — last 12 weeks by week
    twelve_weeks_ago = date.today() - timedelta(weeks=12)
    weekly_attendance = _get_weekly_attendance(member_id, twelve_weeks_ago)

    # Payments history
    payments = member.payments.order_by(Payment.due_date.desc()).all()

    # Past retention actions
    past_actions = member.retention_actions.order_by(Notification.created_at.desc()).limit(5).all()

    return render_template('admin/member_detail.html',
                           title=f'Member: {member.user.name}',
                           member=member,
                           prediction=prediction,
                           action_form=action_form,
                           plans=plans,
                           weekly_attendance=weekly_attendance,
                           payments=payments,
                           past_actions=past_actions,
                           subscription_tiers=SUBSCRIPTION_TIERS)


def _get_weekly_attendance(member_id, since_date):
    """Returns list of {week_label, count} for Chart.js."""
    records = (Attendance.query
               .filter(Attendance.member_id == member_id,
                       Attendance.check_in_date >= since_date)
               .all())
    week_counts = defaultdict(int)
    for r in records:
        # ISO week number
        week_label = r.check_in_date.strftime('W%W')
        week_counts[week_label] += 1

    today = date.today()
    result = []
    for i in range(11, -1, -1):
        week_start = today - timedelta(weeks=i)
        label = week_start.strftime('W%W')
        result.append({'week': label, 'count': week_counts.get(label, 0)})
    return result


# ─────────────────────────────────────────────
# Add Member
# ─────────────────────────────────────────────
@admin_bp.route('/members/add', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def add_member():
    form = AddMemberForm()
    plans = MembershipPlan.query.all()
    form.plan_id.choices = [(p.id, f'{p.name} — ₹{p.price:,.0f} ({p.duration_days} days)') for p in plans]

    if form.validate_on_submit():
        plan = MembershipPlan.query.get(form.plan_id.data)
        duration_days = plan.duration_days if plan else 30
        renewal = form.join_date.data + timedelta(days=duration_days)

        user = User(
            name=form.name.data.strip(),
            email=form.email.data.lower().strip(),
            role='member',
            plan_id=form.plan_id.data,
            join_date=form.join_date.data,
            renewal_date=renewal,
            status=form.status.data,
            phone=form.phone.data.strip() if form.phone.data else None,
            weekly_visit_goal=form.weekly_visit_goal.data or 3,
        )
        user.set_password(form.password.data)
        user.update_tenure()
        db.session.add(user)
        db.session.flush()

        # Record initial subscription payment transaction with unique receipt ID
        if plan:
            txn_id = f"TXN-{datetime.now().strftime('%Y%m%d')}-{user.id:04d}01"
            payment = Payment(
                transaction_id=txn_id,
                member_id=user.id,
                amount=plan.price,
                due_date=form.join_date.data,
                paid_date=form.join_date.data,
                payment_method='UPI',
                status='paid',
                notes=f'Enrollment subscription ({plan.name})'
            )
            db.session.add(payment)

        db.session.commit()
        flash(f'Member {user.name} added successfully! Subscription active until {renewal.strftime("%d %b %Y")}.', 'success')
        return redirect(url_for('admin.members_list'))

    return render_template('admin/add_edit_member.html',
                           title='Add New Member',
                           form=form,
                           action='add')


# ─────────────────────────────────────────────
# Edit Member
# ─────────────────────────────────────────────
@admin_bp.route('/members/edit/<int:member_id>', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def edit_member(member_id):
    member = Member.query.get_or_404(member_id)
    plans = MembershipPlan.query.all()
    form = EditMemberForm(obj=member)
    form.plan_id.choices = [(p.id, f'{p.name} — ₹{p.price:,.0f} ({p.duration_days} days)') for p in plans]

    if request.method == 'GET':
        form.name.data = member.user.name
        form.email.data = member.user.email
        form.phone.data = member.phone
        form.plan_id.data = member.plan_id
        form.join_date.data = member.join_date
        form.renewal_date.data = member.renewal_date
        form.status.data = member.status
        form.weekly_visit_goal.data = member.weekly_visit_goal

    if form.validate_on_submit():
        plan = MembershipPlan.query.get(form.plan_id.data)
        renewal = form.renewal_date.data
        if not renewal and plan:
            renewal = form.join_date.data + timedelta(days=plan.duration_days)

        member.user.name = form.name.data.strip()
        member.user.email = form.email.data.lower().strip()
        member.phone = form.phone.data.strip() if form.phone.data else None
        member.plan_id = form.plan_id.data
        member.join_date = form.join_date.data
        member.renewal_date = renewal
        member.status = form.status.data
        member.weekly_visit_goal = form.weekly_visit_goal.data or 3
        member.update_tenure()
        db.session.commit()
        flash(f'Member {member.user.name} updated successfully! ✅', 'success')
        return redirect(url_for('admin.member_detail', member_id=member_id))

    return render_template('admin/add_edit_member.html',
                           title='Edit Member',
                           form=form,
                           action='edit',
                           member=member)


# ─────────────────────────────────────────────
# Delete Member
# ─────────────────────────────────────────────
@admin_bp.route('/members/delete/<int:member_id>', methods=['POST'])
@login_required
@role_required('admin')
def delete_member(member_id):
    member = User.query.get_or_404(member_id)
    name = member.name
    db.session.delete(member)
    db.session.commit()
    flash(f'Member {name} has been removed. 🗑️', 'warning')
    return redirect(url_for('admin.members_list'))


# ─────────────────────────────────────────────
# Send Retention Action
# ─────────────────────────────────────────────
@admin_bp.route('/members/<int:member_id>/retention', methods=['POST'])
@login_required
@role_required('admin')
def send_retention_action(member_id):
    member = User.query.get_or_404(member_id)
    form = RetentionActionForm()

    if form.validate_on_submit():
        action_labels = {
            'discount_offer': '🏷️ Special Discount Offer',
            'reminder': '🔔 Gym Reminder',
            'call': '📞 Call Scheduled',
            'email': '📧 Important Message',
        }
        notif = Notification(
            member_id=member_id,
            admin_id=current_user.id,
            action_type=form.action_type.data,
            title=action_labels.get(form.action_type.data, 'Message from Admin'),
            message=form.message.data,
            status='sent',
            is_read=False,
        )
        db.session.add(notif)
        db.session.commit()
        flash(f'Retention action sent to {member.name} successfully! 📨', 'success')
    else:
        flash('Failed to send retention action. Please check the form.', 'danger')

    return redirect(url_for('admin.member_detail', member_id=member_id))


# ─────────────────────────────────────────────
# Analytics
# ─────────────────────────────────────────────
@admin_bp.route('/analytics')
@login_required
@role_required('admin')
def analytics():
    # Peak check-in hours
    hour_data = (db.session.query(
        func.hour(Attendance.check_in_time).label('hour'),
        func.count(Attendance.id).label('count')
    ).group_by('hour').order_by('hour').all())

    hours_labels = [f"{h.hour:02d}:00" for h in hour_data]
    hours_counts = [h.count for h in hour_data]

    # Day of week attendance
    dow_data = (db.session.query(
        func.dayofweek(Attendance.check_in_date).label('dow'),
        func.count(Attendance.id).label('count')
    ).group_by('dow').order_by('dow').all())

    day_names = ['', 'Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']
    dow_labels = [day_names[d.dow] if d.dow < len(day_names) else str(d.dow) for d in dow_data]
    dow_counts = [d.count for d in dow_data]

    # Plan-wise churn comparison
    plan_churn = []
    plans = MembershipPlan.query.all()
    for plan in plans:
        total = Member.query.filter_by(plan_id=plan.id).count()
        churned = Member.query.filter_by(plan_id=plan.id, status='churned').count()
        churn_pct = round(churned / total * 100, 1) if total > 0 else 0
        plan_churn.append({'name': plan.name, 'total': total,
                           'churned': churned, 'churn_pct': churn_pct})

    # Revenue at risk by plan
    revenue_breakdown = []
    for plan in plans:
        high_risk = User.query.filter_by(role='member', plan_id=plan.id, risk_level='High').count()
        revenue_breakdown.append({
            'name': plan.name,
            'at_risk_count': high_risk,
            'revenue_at_risk': round(high_risk * plan.price, 2),
        })

    return render_template('admin/analytics.html',
                           title='Analytics',
                           hours_labels=hours_labels,
                           hours_counts=hours_counts,
                           dow_labels=dow_labels,
                           dow_counts=dow_counts,
                           plan_churn=plan_churn,
                           revenue_breakdown=revenue_breakdown)


# ─────────────────────────────────────────────
# Recalculate Risk Scores (Batch Prediction)
# ─────────────────────────────────────────────
@admin_bp.route('/recalculate-risk', methods=['POST'])
@login_required
@role_required('admin')
def recalculate_risk():
    """Batch predict churn for all active members using live DB features."""
    try:
        from app.ml.predict import predict_churn
    except ImportError as e:
        flash(f'ML module error: {e}', 'danger')
        return redirect(url_for('admin.dashboard'))

    members = User.query.filter(User.role == 'member', User.status != 'churned').all()
    updated = 0
    errors = 0

    for member in members:
        try:
            features = _extract_member_features(member)
            result = predict_churn(features)

            # Update churn intelligence directly on User
            member.churn_probability = result['probability']
            member.risk_level = result['risk_level']
            member.top_reason = ' | '.join(result['top_reasons'])
            member.predicted_on = datetime.utcnow()
            member.model_version = result['model_version']

            # Update member status based on risk
            if result['risk_level'] == 'High' and member.status == 'active':
                member.status = 'at_risk'
            elif result['risk_level'] in ('Low', 'Medium') and member.status == 'at_risk':
                member.status = 'active'

            updated += 1
        except Exception as e:
            errors += 1
            continue

    db.session.commit()
    flash(f'✅ Risk scores recalculated for {updated} members. '
          f'{"⚠️ " + str(errors) + " errors." if errors else ""}', 'success')
    return redirect(url_for('admin.dashboard'))


def _extract_member_features(member: Member) -> dict:
    """Extract live features from DB for a given member."""
    today = date.today()

    # Days since last check-in
    last_checkin = (Attendance.query
                    .filter_by(member_id=member.id)
                    .order_by(Attendance.check_in_date.desc())
                    .first())
    days_since = (today - last_checkin.check_in_date).days if last_checkin else 60

    # Avg weekly visits (last 28 days)
    four_weeks_ago = today - timedelta(days=28)
    recent_visits = (Attendance.query
                     .filter(Attendance.member_id == member.id,
                             Attendance.check_in_date >= four_weeks_ago)
                     .count())
    avg_weekly_visits = round(recent_visits / 4, 2)

    # Visit freq change: last 4 weeks vs prior 4 weeks
    eight_weeks_ago = today - timedelta(days=56)
    prior_visits = (Attendance.query
                    .filter(Attendance.member_id == member.id,
                            Attendance.check_in_date >= eight_weeks_ago,
                            Attendance.check_in_date < four_weeks_ago)
                    .count())
    if prior_visits > 0:
        freq_change = ((recent_visits - prior_visits) / prior_visits) * 100
    else:
        freq_change = 0.0 if recent_visits > 0 else -50.0

    # Missed payments
    missed_payments = (Payment.query
                       .filter_by(member_id=member.id)
                       .filter(Payment.status.in_(['missed', 'late']))
                       .count())

    # Plan type encoding
    plan_map = {
        '1 Month': 0, '3 Months': 1, '6 Months': 2,
        'Basic': 0, 'Standard': 1, 'Premium': 2
    }
    plan_type = 0
    if member.plan:
        plan_type = plan_map.get(member.plan.name, 0)

    member.update_tenure()

    return {
        'member_id': member.id,
        'days_since_last_checkin': min(days_since, 90),
        'visit_freq_change_pct': round(max(-100, min(100, freq_change)), 1),
        'tenure_months': member.tenure_months,
        'plan_type': plan_type,
        'missed_payments_count': missed_payments,
        'avg_weekly_visits': avg_weekly_visits,
    }


# ─────────────────────────────────────────────
# Transactions & Invoicing (Full Records)
# ─────────────────────────────────────────────
@admin_bp.route('/transactions')
@login_required
@role_required('admin')
def transactions():
    status_filter = request.args.get('status', 'all')
    search = request.args.get('search', '').strip()

    query = Payment.query.join(User, Payment.member_id == User.id)

    if status_filter in ('paid', 'late', 'missed'):
        query = query.filter(Payment.status == status_filter)

    if search:
        query = query.filter(
            db.or_(
                User.name.ilike(f'%{search}%'),
                User.email.ilike(f'%{search}%'),
                Payment.transaction_id.ilike(f'%{search}%')
            )
        )

    payments = query.order_by(Payment.due_date.desc()).all()

    # Metrics
    all_payments = Payment.query.all()
    total_revenue = sum(p.amount for p in all_payments if p.status in ('paid', 'late'))
    overdue_amount = sum(p.amount for p in all_payments if p.status == 'missed')
    paid_count = sum(1 for p in all_payments if p.status == 'paid')
    late_count = sum(1 for p in all_payments if p.status == 'late')
    missed_count = sum(1 for p in all_payments if p.status == 'missed')

    return render_template('admin/transactions.html',
                           title='Transactions & Payment Records',
                           payments=payments,
                           status_filter=status_filter,
                           search=search,
                           total_revenue=total_revenue,
                           overdue_amount=overdue_amount,
                           paid_count=paid_count,
                           late_count=late_count,
                           missed_count=missed_count)


@admin_bp.route('/transactions/export')
@login_required
@role_required('admin')
def export_transactions():
    try:
        from app.services.excel_service import export_transactions_excel
        payments = Payment.query.order_by(Payment.due_date.desc()).all()
        excel_stream = export_transactions_excel(payments)
        filename = f"MuscleVault_Transactions_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"
        return send_file(
            excel_stream,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=filename
        )
    except Exception as e:
        flash(f'Export error: {str(e)}', 'danger')
        return redirect(url_for('admin.transactions'))


@admin_bp.route('/members/export')
@login_required
@role_required('admin')
def export_members():
    """
    Exports strictly the gym performance status and analytics of all members:
    workout consistency, goal completion rate, consistency grade, vitals,
    diet adherence, and actionable AI trainer diagnosis.
    """
    try:
        from app.services.excel_service import export_member_performance_excel
        members = User.query.filter_by(role='member').order_by(User.id.asc()).all()
        if not members:
            members = User.query.order_by(User.id.asc()).all()

        excel_stream = export_member_performance_excel(members)
        filename = f"MuscleVault_Member_Performance_Analysis_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"
        return send_file(
            excel_stream,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=filename
        )
    except Exception as e:
        flash(f'Performance export error: {str(e)}', 'danger')
        return redirect(url_for('admin.members_list'))


@admin_bp.route('/attendance/export')
@login_required
@role_required('admin')
def export_attendance():
    """
    Exports dedicated comprehensive Attendance Excel Report on all members:
    Member-wise attendance statistics, complete check-in logs, and slot breakdown.
    """
    try:
        from app.services.excel_service import export_attendance_report_excel
        members = User.query.filter_by(role='member').order_by(User.id.asc()).all()
        if not members:
            members = User.query.order_by(User.id.asc()).all()
        attendances = Attendance.query.order_by(Attendance.check_in_date.desc(), Attendance.check_in_time.desc()).all()

        excel_stream = export_attendance_report_excel(members, attendances=attendances)
        filename = f"MuscleVault_All_Members_Attendance_Report_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"
        return send_file(
            excel_stream,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=filename
        )
    except Exception as e:
        flash(f'Attendance export error: {str(e)}', 'danger')
        return redirect(url_for('admin.attendance_hub'))


@admin_bp.route('/reports/export-all')
@login_required
@role_required('admin')
def export_master_report():
    """
    Exports full master intelligence workbook containing all gym performance,
    member attendance roster, financial ledger, and check-in history.
    """
    try:
        from app.services.excel_service import export_master_report_excel
        members = User.query.filter_by(role='member').order_by(User.id.asc()).all()
        if not members:
            members = User.query.order_by(User.id.asc()).all()
        payments = Payment.query.order_by(Payment.due_date.desc()).all()
        attendances = Attendance.query.order_by(Attendance.check_in_date.desc(), Attendance.check_in_time.desc()).all()

        excel_stream = export_master_report_excel(members, payments=payments, attendances=attendances)
        filename = f"MuscleVault_Master_Comprehensive_Report_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"
        return send_file(
            excel_stream,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=filename
        )
    except Exception as e:
        flash(f'Master export error: {str(e)}', 'danger')
        return redirect(url_for('admin.dashboard'))


@admin_bp.route('/diet-planner/export')
@login_required
@role_required('admin')
def export_diet_protocols():
    """Exports comprehensive Diet & Nutrition Protocols Report for all members."""
    try:
        from app.services.excel_service import export_diet_plans_excel
        members = User.query.filter_by(role='member').order_by(User.id.asc()).all()
        if not members:
            members = User.query.order_by(User.id.asc()).all()

        excel_stream = export_diet_plans_excel(members)
        filename = f"MuscleVault_Diet_Protocols_Report_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"
        return send_file(
            excel_stream,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=filename
        )
    except Exception as e:
        flash(f'Diet export error: {str(e)}', 'danger')
        return redirect(url_for('admin.diet_planner'))


@admin_bp.route('/analytics/export')
@admin_bp.route('/retention/export')
@login_required
@role_required('admin')
def export_retention_report():
    """Exports AI Retention & Churn Risk Intelligence Report for all members."""
    try:
        from app.services.excel_service import export_retention_intelligence_excel
        members = User.query.filter_by(role='member').order_by(User.id.asc()).all()
        if not members:
            members = User.query.order_by(User.id.asc()).all()
        notifications = Notification.query.order_by(Notification.created_at.desc()).limit(1000).all()

        excel_stream = export_retention_intelligence_excel(members, notifications=notifications)
        filename = f"MuscleVault_Retention_Intelligence_Report_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"
        return send_file(
            excel_stream,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=filename
        )
    except Exception as e:
        flash(f'Retention export error: {str(e)}', 'danger')
        return redirect(url_for('admin.analytics'))


@admin_bp.route('/receipt/<int:payment_id>/view')
@login_required
@role_required('admin')
def view_receipt(payment_id):
    """Inline view of the PDF tax invoice receipt in browser."""
    from app.services.pdf_service import generate_payment_receipt_pdf
    payment = Payment.query.get_or_404(payment_id)
    pdf_bytes = generate_payment_receipt_pdf(payment)
    filename = f"Receipt_{payment.transaction_id or f'TXN_{payment.id}'}.pdf"
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype='application/pdf',
        as_attachment=False,
        download_name=filename
    )


@admin_bp.route('/receipt/<int:payment_id>/download')
@login_required
@role_required('admin')
def download_receipt(payment_id):
    from app.services.pdf_service import generate_payment_receipt_pdf
    payment = Payment.query.get_or_404(payment_id)
    pdf_bytes = generate_payment_receipt_pdf(payment)
    filename = f"Receipt_{payment.transaction_id or f'TXN_{payment.id}'}.pdf"
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype='application/pdf',
        as_attachment=True,
        download_name=filename
    )


@admin_bp.route('/members/<int:member_id>/request-renewal', methods=['POST'])
@login_required
@role_required('admin')
def request_renewal(member_id):
    """Admin sends renewal bill/request to member for 1, 3, or 6 months."""
    member = Member.query.get_or_404(member_id)
    months = request.form.get('months', type=int, default=1)
    tier = SUBSCRIPTION_TIERS.get(months, SUBSCRIPTION_TIERS[1])
    amount = tier['price']

    # Cancel previous pending bills if any
    old_pending = member.payments.filter_by(status='missed').all()
    for old in old_pending:
        old.status = 'missed'

    req_txn = f"REQ-{datetime.now().strftime('%Y%m%d%H%M')}-{member.id:04d}"
    payment = Payment(
        transaction_id=req_txn,
        member_id=member.id,
        amount=amount,
        due_date=date.today(),
        paid_date=None,
        payment_method='Online / Reception',
        status='missed',
        notes=f"{months} Month{'s' if months > 1 else ''} Membership Renewal Bill"
    )
    db.session.add(payment)

    # In-app notification for member
    notif = Notification(
        member_id=member.id,
        title=f"Renewal Bill: {tier['name']} (₹{amount:,.0f})",
        message=f"Admin has generated your membership renewal bill for {tier['name']} (₹{amount:,.0f}). Please open your user portal to approve and pay your subscription."
    )
    db.session.add(notif)

    # Set member plan to match requested tier
    new_plan = get_or_create_plan_by_months(months)
    if new_plan:
        member.plan_id = new_plan.id

    db.session.commit()

    flash(f"Renewal request for {tier['name']} (₹{amount:,.0f}) sent to {member.user.name}! The user can now approve and pay from their portal.", 'success')
    return redirect(url_for('admin.member_detail', member_id=member.id))


@admin_bp.route('/members/<int:member_id>/manual-payment', methods=['POST'])
@login_required
@role_required('admin')
def manual_payment(member_id):
    """Admin directly collects bill payment manually (Cash/UPI at reception) and reactivates member."""
    member = Member.query.get_or_404(member_id)
    months = request.form.get('months', type=int, default=1)
    payment_method = request.form.get('payment_method', 'UPI').strip()
    if payment_method not in ('UPI', 'Card'):
        payment_method = 'UPI'
    notes_input = request.form.get('notes', '').strip()

    tier = SUBSCRIPTION_TIERS.get(months, SUBSCRIPTION_TIERS[1])
    amount = tier['price']
    days = tier['days']

    today = date.today()
    base_date = member.renewal_date if (member.renewal_date and member.renewal_date >= today) else today
    new_renewal_date = base_date + timedelta(days=days)

    txn_id = f"TXN-MAN-{datetime.now().strftime('%Y%m%d%H%M')}-{member.id:04d}"
    notes = f"Manual Payment ({tier['name']}) — {notes_input or 'Desk Collection'}"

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

    # Mark any pending renewal request as paid or completed
    pending = member.payments.filter_by(status='missed').first()
    if pending:
        db.session.delete(pending)

    # Update member plan to match chosen duration
    new_plan = get_or_create_plan_by_months(months)
    if new_plan:
        member.plan_id = new_plan.id

    # Reactivate member and extend renewal date
    member.status = 'active'
    member.renewal_date = new_renewal_date
    member.update_tenure()

    notif = Notification(
        member_id=member.id,
        title="Direct Payment Recorded & Account Active",
        message=f"Gym Admin recorded your {tier['name']} payment of ₹{amount:,.0f} via {payment_method}. Your membership is active until {new_renewal_date.strftime('%d %b %Y')}."
    )
    db.session.add(notif)
    db.session.commit()

    flash(f"Manual payment of ₹{amount:,.0f} ({payment_method}) recorded! {member.user.name} is now active until {new_renewal_date.strftime('%d %b %Y')}.", 'success')
    return redirect(url_for('admin.member_detail', member_id=member.id))


@admin_bp.route('/payments/<int:payment_id>/settle-manual', methods=['POST'])
@login_required
@role_required('admin')
def settle_payment_manual(payment_id):
    """Admin settles an existing pending/missed bill directly."""
    payment = Payment.query.get_or_404(payment_id)
    member = payment.member
    payment_method = request.form.get('payment_method', 'UPI').strip()
    if payment_method not in ('UPI', 'Card'):
        payment_method = 'UPI'

    today = date.today()
    months = 1
    if payment.notes:
        if '6 Month' in payment.notes:
            months = 6
        elif '3 Month' in payment.notes:
            months = 3
        elif '1 Month' in payment.notes:
            months = 1
    tier = SUBSCRIPTION_TIERS.get(months, SUBSCRIPTION_TIERS[1])
    days = tier['days']

    base_date = member.renewal_date if (member.renewal_date and member.renewal_date >= today) else today
    new_renewal_date = base_date + timedelta(days=days)

    payment.status = 'paid'
    payment.paid_date = today
    payment.payment_method = payment_method
    if not payment.transaction_id or payment.transaction_id.startswith('REQ-'):
        payment.transaction_id = f"TXN-SETTLE-{datetime.now().strftime('%Y%m%d%H%M')}-{payment.id:04d}"

    # Update member plan to match settled duration
    new_plan = get_or_create_plan_by_months(months)
    if new_plan:
        member.plan_id = new_plan.id

    member.status = 'active'
    member.renewal_date = new_renewal_date
    member.update_tenure()

    notif = Notification(
        member_id=member.id,
        title="Pending Bill Settled by Admin",
        message=f"Your pending bill #{payment.transaction_id} of ₹{payment.amount:,.0f} has been settled via {payment_method}. Subscription is active until {new_renewal_date.strftime('%d %b %Y')}."
    )
    db.session.add(notif)
    db.session.commit()

    flash(f"Bill #{payment.transaction_id} settled successfully! Account active until {new_renewal_date.strftime('%d %b %Y')}.", 'success')
    return redirect(request.referrer or url_for('admin.member_detail', member_id=member.id))


# ─────────────────────────────────────────────
# Admin AI Diet Planner Suite
# ─────────────────────────────────────────────
@admin_bp.route('/diet-planner', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def diet_planner():
    """Admin AI Diet & Nutrition Planning Suite."""
    from app.services.diet_service import calculate_nutrition_profile
    import json

    members = User.query.filter_by(role='member').order_by(User.name.asc()).all()
    selected_member_id = request.args.get('member_id', type=int)
    if not selected_member_id and members:
        selected_member_id = members[0].id

    selected_member = Member.query.get(selected_member_id) if selected_member_id else None

    if request.method == 'POST':
        member_id = request.form.get('member_id', type=int)
        target_member = Member.query.get_or_404(member_id)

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
                    height_cm = float(request.form.get('height_cm', 174))
            else:
                height_cm = float(request.form.get('height_cm', 174))

            age = int(request.form.get('age', 25))
            gender = request.form.get('gender', 'male')
            activity_level = request.form.get('activity_level', 'moderate')
            goal = request.form.get('goal', 'weight_loss')
            diet_preference = request.form.get('diet_preference', 'veg')
            target_weight_raw = request.form.get('target_weight_kg', '')
            target_weight_kg = float(target_weight_raw) if target_weight_raw else None
            allergies_selected = request.form.getlist('allergies')
            allergy_notes = request.form.get('allergy_notes', '').strip()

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

            target_member.weight_kg = profile['weight_kg']
            target_member.target_weight_kg = profile['target_weight_kg']
            target_member.height_cm = profile['height_cm']
            target_member.age = profile['age']
            target_member.gender = profile['gender']
            target_member.activity_level = profile['activity_level']
            target_member.goal = profile['goal']
            target_member.diet_preference = profile['diet_preference']
            target_member.allergies = profile.get('allergies', '')
            target_member.allergy_symptoms = profile.get('allergy_notes', '')
            target_member.bmi = profile['bmi']
            target_member.bmr = profile['bmr']
            target_member.tdee = profile['tdee']
            target_member.target_calories = profile['target_calories']
            target_member.protein_g = profile['protein_g']
            target_member.carbs_g = profile['carbs_g']
            target_member.fats_g = profile['fats_g']
            target_member.water_liters = profile['water_liters']
            target_member.meal_plan_json = json.dumps(profile['meal_plan'])
            target_member.diet_updated_at = datetime.utcnow()

            # Send notification to member
            notif = Notification(
                member_id=target_member.id,
                title="New Custom AI Diet Plan Prescribed! 🥗",
                message=f"Gym Nutritionist has updated your personal daily meal chart for {profile['goal'].replace('_', ' ').title()} ({profile['target_calories']:,.0f} kcal). Open your AI Diet Plan tab to view and download your chart."
            )
            db.session.add(notif)
            db.session.commit()

            flash(f"Custom Day Diet Chart generated and assigned to {target_member.user.name}! 🥗", 'success')
            return redirect(url_for('admin.diet_planner', member_id=target_member.id))
        except Exception as e:
            flash(f"Error creating diet plan: {str(e)}", 'danger')

    active_plan = selected_member.latest_diet_plan if selected_member else None
    meal_plan = active_plan.get_meal_plan() if active_plan else []

    # Calculate feet and inches for pre-populating the form
    current_cm = active_plan.height_cm if (active_plan and active_plan.height_cm) else (selected_member.height_cm if selected_member else 174.0)
    if not current_cm:
        current_cm = 174.0
    total_inches = current_cm / 2.54
    diet_plan_feet = int(total_inches // 12)
    diet_plan_inches = int(round(total_inches % 12))
    if diet_plan_inches >= 12:
        diet_plan_feet += 1
        diet_plan_inches = 0

    return render_template('admin/diet_planner.html',
                           title='AI Diet & Nutrition Planner',
                           members=members,
                           selected_member=selected_member,
                           diet_plan=active_plan,
                           meal_plan=meal_plan,
                           diet_plan_feet=diet_plan_feet,
                           diet_plan_inches=diet_plan_inches)


@admin_bp.route('/members/<int:member_id>/diet-pdf')
@login_required
@role_required('admin')
def member_diet_pdf(member_id):
    """Admin downloads or views any member's diet plan PDF."""
    member = Member.query.get_or_404(member_id)
    if not member.latest_diet_plan:
        flash(f'No diet plan found for {member.user.name}. Please generate one first.', 'info')
        return redirect(url_for('admin.diet_planner', member_id=member.id))

    from app.services.pdf_diet_service import generate_diet_plan_pdf
    pdf_bytes = generate_diet_plan_pdf(member.latest_diet_plan)
    filename = f"Diet_Chart_{member.user.name.replace(' ', '_')}.pdf"
    as_attachment = request.args.get('download', '0') == '1'
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype='application/pdf',
        as_attachment=as_attachment,
        download_name=filename
    )


# ─────────────────────────────────────────────
# Attendance Session & QR Hub (Admin)
# ─────────────────────────────────────────────
@admin_bp.route('/attendance')
@login_required
@role_required('admin')
def attendance_hub():
    """Central operations center for active sessions, live QR kiosk, and manual check-ins."""
    today = date.today()
    active_session = get_today_active_session()
    current_period = get_current_session_period()
    current_period_meta = get_session_badge_meta(current_period)

    today_sessions = (AttendanceSession.query
                      .filter_by(session_date=today)
                      .order_by(AttendanceSession.created_at.desc())
                      .all())

    # Today's check-ins
    today_attendances = (Attendance.query
                         .filter_by(check_in_date=today)
                         .order_by(Attendance.check_in_time.desc())
                         .all())

    total_today = len(today_attendances)
    qr_scans = sum(1 for a in today_attendances if a.check_in_method == 'qr_scan')
    manual_entries = sum(1 for a in today_attendances if a.check_in_method != 'qr_scan')

    # Session capacity breakdown (max 25 per session period)
    SESSION_CAPACITY = 25
    session_period_counts = {
        'Morning': sum(1 for a in today_attendances if a.session_period == 'Morning'),
        'Afternoon': sum(1 for a in today_attendances if a.session_period == 'Afternoon'),
        'Evening': sum(1 for a in today_attendances if a.session_period == 'Evening'),
    }
    current_period_count = session_period_counts.get(current_period, 0)
    current_period_remaining = max(0, SESSION_CAPACITY - current_period_count)

    # All active members for manual attendance selector
    members = User.query.filter_by(role='member').order_by(User.name.asc()).all()

    default_title = f"Daily Workout Session — {today.strftime('%b %d, %Y')}"

    return render_template('admin/attendance.html',
                           title='Attendance & QR Kiosk',
                           active_session=active_session,
                           today_sessions=today_sessions,
                           today_attendances=today_attendances,
                           total_today=total_today,
                           qr_scans=qr_scans,
                           manual_entries=manual_entries,
                           members=members,
                           current_period=current_period,
                           current_period_meta=current_period_meta,
                           default_title=default_title,
                           default_lat=DEFAULT_GYM_LAT,
                           default_lon=DEFAULT_GYM_LON,
                           today=today,
                           session_capacity=SESSION_CAPACITY,
                           session_period_counts=session_period_counts,
                           current_period_count=current_period_count,
                           current_period_remaining=current_period_remaining)


@admin_bp.route('/attendance/session/start', methods=['POST'])
@login_required
@role_required('admin')
def start_attendance_session():
    """Admin starts the unified daily attendance session with dynamic QR token (valid for the whole day)."""
    today = date.today()
    title = request.form.get('title', '').strip()
    if not title:
        title = f"Daily Workout Session — {today.strftime('%b %d, %Y')}"

    try:
        latitude = float(request.form.get('latitude', DEFAULT_GYM_LAT))
    except (TypeError, ValueError):
        latitude = DEFAULT_GYM_LAT

    try:
        longitude = float(request.form.get('longitude', DEFAULT_GYM_LON))
    except (TypeError, ValueError):
        longitude = DEFAULT_GYM_LON

    try:
        max_dist = int(request.form.get('max_distance_meters', DEFAULT_MAX_DISTANCE_METERS))
    except (TypeError, ValueError):
        max_dist = int(DEFAULT_MAX_DISTANCE_METERS)

    # Deactivate any previous active sessions
    active_sessions = AttendanceSession.query.filter_by(is_active=True).all()
    for s in active_sessions:
        s.is_active = False
        s.ended_at = datetime.utcnow()

    # Generate high-entropy session token valid for the entire day
    token = secrets.token_urlsafe(16)

    session = AttendanceSession(
        title=title,
        session_date=today,
        session_token=token,
        is_active=True,
        created_at=datetime.utcnow(),
        latitude=latitude,
        longitude=longitude,
        max_distance_meters=max_dist,
        created_by_id=current_user.id
    )
    db.session.add(session)
    db.session.commit()

    flash(f"Today's session is now active! Live daily QR code generated and manual attendance unlocked.", 'success')
    return redirect(url_for('admin.attendance_hub'))


@admin_bp.route('/attendance/session/end/<int:session_id>', methods=['POST'])
@login_required
@role_required('admin')
def end_attendance_session(session_id):
    """Admin ends an active workout attendance session."""
    session = AttendanceSession.query.get_or_404(session_id)
    session.is_active = False
    session.ended_at = datetime.utcnow()
    db.session.commit()
    flash(f'Session "{session.title}" closed. QR scanning and manual marking are now paused.', 'info')
    return redirect(url_for('admin.attendance_hub'))


@admin_bp.route('/attendance/kiosk')
@login_required
@role_required('admin')
def attendance_kiosk():
    """Full-screen Reception Kiosk Display Mode with dynamic QR Code."""
    active_session = get_today_active_session()
    current_period = get_current_session_period()
    current_period_meta = get_session_badge_meta(current_period)
    today = date.today()
    today_attendances = (Attendance.query
                         .filter_by(check_in_date=today)
                         .order_by(Attendance.check_in_time.desc())
                         .limit(15)
                         .all())

    # Session capacity info for the current period
    SESSION_CAPACITY = 25
    current_period_count = 0
    if active_session:
        current_period_count = Attendance.query.filter_by(
            check_in_date=today,
            session_period=current_period,
            session_id=active_session.id
        ).count()

    return render_template('admin/attendance_kiosk.html',
                           title='MuscleVault Counter Kiosk',
                           active_session=active_session,
                           current_period=current_period,
                           current_period_meta=current_period_meta,
                           today_attendances=today_attendances,
                           default_lat=DEFAULT_GYM_LAT,
                           default_lon=DEFAULT_GYM_LON,
                           today=today,
                           session_capacity=SESSION_CAPACITY,
                           current_period_count=current_period_count)


@admin_bp.route('/attendance/manual-mark', methods=['POST'])
@login_required
@role_required('admin')
def manual_mark_attendance():
    """
    Admin manually marks attendance for an athlete or multiple athletes in bulk.
    Enforces a strict 25-member limit per session period.
    """
    # 1. Require an active session
    active_session = get_today_active_session()
    if not active_session:
        flash('Cannot mark attendance: No active session is running. Please start today\'s session first.', 'danger')
        return redirect(url_for('admin.attendance_hub'))

    # Support both multi-select checkboxes (member_ids) and legacy single select (member_id)
    member_ids = request.form.getlist('member_ids')
    if not member_ids:
        single_id = request.form.get('member_id')
        if single_id:
            member_ids = [single_id]

    if not member_ids:
        flash('Please select at least one athlete to mark attendance.', 'warning')
        return redirect(url_for('admin.attendance_hub'))

    raw_date = request.form.get('check_in_date')
    if raw_date:
        try:
            check_date = datetime.strptime(raw_date, '%Y-%m-%d').date()
        except ValueError:
            check_date = date.today()
    else:
        check_date = date.today()

    # Determine session period (defaults automatically to current time slot: Morning, Afternoon, Evening)
    session_period = request.form.get('session_period', '').strip()
    if not session_period or session_period not in ('Morning', 'Afternoon', 'Evening'):
        session_period = get_current_session_period()

    # ── Session capacity check: max 25 students per session period ──
    SESSION_CAPACITY = 25
    session_count = Attendance.query.filter_by(
        check_in_date=check_date,
        session_period=session_period,
        session_id=active_session.id
    ).count()

    if session_count >= SESSION_CAPACITY:
        flash(f'⚠️ {session_period} Session is FULL! Maximum limit of {SESSION_CAPACITY} members reached ({session_count}/{SESSION_CAPACITY}). No more members can be added to this session.', 'danger')
        return redirect(url_for('admin.attendance_hub'))

    marked = 0
    skipped_dup = 0
    skipped_capacity = 0
    added_names = []

    for mid in member_ids:
        try:
            member = Member.query.get(int(mid))
        except (ValueError, TypeError):
            continue
        if not member:
            continue

        # Check capacity
        if session_count >= SESSION_CAPACITY:
            skipped_capacity += 1
            continue

        # Check for existing record for that athlete, date, AND session period
        existing = Attendance.query.filter_by(
            member_id=member.id,
            check_in_date=check_date,
            session_period=session_period
        ).first()
        if existing:
            skipped_dup += 1
            continue

        attendance = Attendance(
            member_id=member.id,
            session_id=active_session.id,
            check_in_date=check_date,
            check_in_time=datetime.now().time(),
            session_period=session_period,
            check_in_method='manual_admin',
            distance_meters=0.0
        )
        db.session.add(attendance)

        # In-app notification for the member
        notif = Notification(
            member_id=member.id,
            title=f"{session_period} Attendance Confirmed (Desk Entry)",
            message=f"Admin marked you present for {session_period} Session on {check_date.strftime('%b %d, %Y')} at reception."
        )
        db.session.add(notif)
        session_count += 1
        marked += 1
        if len(added_names) < 3:
            added_names.append(member.user.name)

    db.session.commit()

    if marked > 0:
        names_str = ", ".join(added_names)
        if marked > len(added_names):
            names_str += f" and {marked - len(added_names)} others"
        flash(f'✅ Marked present: {names_str} ({marked} member{"s" if marked != 1 else ""} in {session_period} Session). Total session attendance: {session_count}/{SESSION_CAPACITY}.', 'success')

    if skipped_capacity > 0:
        flash(f'⚠️ {session_period} Session is FULL ({SESSION_CAPACITY}/{SESSION_CAPACITY})! {skipped_capacity} member(s) could not be added because the 25-member session limit was reached.', 'danger')

    if skipped_dup > 0:
        flash(f'ℹ️ {skipped_dup} member(s) were already checked in for {session_period} Session today.', 'info')

    if marked == 0 and skipped_capacity == 0 and skipped_dup == 0:
        flash('No attendance records were added.', 'warning')

    return redirect(url_for('admin.attendance_hub'))


@admin_bp.route('/attendance/bulk-mark', methods=['POST'])
@login_required
@role_required('admin')
def bulk_mark_attendance():
    """Redirect to unified manual mark attendance."""
    return manual_mark_attendance()


@admin_bp.route('/attendance/delete/<int:id>', methods=['POST'])
@login_required
@role_required('admin')
def delete_attendance(id):
    """Revoke or delete an accidental attendance record."""
    record = Attendance.query.get_or_404(id)
    athlete_name = record.member.user.name if record.member and record.member.user else f'Athlete #{record.member_id}'
    db.session.delete(record)
    db.session.commit()
    flash(f'Attendance record for {athlete_name} has been removed.', 'info')
    return redirect(url_for('admin.attendance_hub'))


@admin_bp.route('/api/attendance/live-feed')
@login_required
@role_required('admin')
def api_attendance_live_feed():
    """JSON API providing live attendance feed for admin dashboard and kiosk."""
    today = date.today()
    records = (Attendance.query
               .filter_by(check_in_date=today)
               .order_by(Attendance.check_in_time.desc())
               .limit(30)
               .all())

    active_session = get_today_active_session()
    current_period = get_current_session_period()

    data = []
    for r in records:
        data.append({
            'id': r.id,
            'member_id': r.member_id,
            'member_name': r.member.user.name if r.member and r.member.user else 'Unknown',
            'plan_name': r.member.plan.name if r.member and r.member.plan else 'Standard',
            'time': r.check_in_time.strftime('%I:%M %p'),
            'session_period': r.session_period,
            'method': r.check_in_method,
            'distance': f"{r.distance_meters:.1f}m" if r.distance_meters is not None else "0m",
            'session': f"{r.session_period} Session"
        })

    # Capacity info for current period
    SESSION_CAPACITY = 25
    current_period_count = 0
    if active_session:
        current_period_count = Attendance.query.filter_by(
            check_in_date=today,
            session_period=current_period,
            session_id=active_session.id
        ).count()

    return jsonify({
        'success': True,
        'active_session': {
            'id': active_session.id,
            'title': active_session.title,
            'token': active_session.session_token,
            'max_distance_meters': active_session.max_distance_meters,
            'current_period': current_period
        } if active_session else None,
        'current_period': current_period,
        'total_today': len(records),
        'session_capacity': SESSION_CAPACITY,
        'current_period_count': current_period_count,
        'session_full': current_period_count >= SESSION_CAPACITY,
        'records': data
    })


@admin_bp.route('/attendance/session/qr/<token>')
def session_qr_code(token):
    """Dynamically generate high-contrast PNG QR code for attendance session token."""
    import qrcode
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=2,
    )
    qr.add_data(token)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return send_file(buf, mimetype="image/png", max_age=86400)



