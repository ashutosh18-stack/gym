"""
excel_service.py
Generates polished, executive-level Excel (.xlsx) workbooks using pandas & openpyxl:
1. Member Performance Status Analysis Report (Gym Performance, Consistency Grade, Vitals, Diet, AI Churn Diagnosis)
2. Attendance Report of All Members (Member-wise Attendance Metrics, Detailed Check-In Logs, Slot Distribution)
3. Financial Transactions & Ledger Report
4. Master Comprehensive Intelligence Report

100% resilient against missing/None values, detached instances, and empty lists.
"""
import io
from datetime import date, datetime, timedelta
from collections import Counter
import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


def _safe_float(val, default=0.0) -> float:
    try:
        if val is None:
            return default
        return float(val)
    except (ValueError, TypeError):
        return default


def _safe_int(val, default=0) -> int:
    try:
        if val is None:
            return default
        return int(val)
    except (ValueError, TypeError):
        return default


def _safe_str(val, default='') -> str:
    if val is None:
        return default
    return str(val).strip()


def _format_date(val) -> str:
    if not val:
        return ''
    if isinstance(val, (datetime, date)):
        return val.strftime('%Y-%m-%d')
    return str(val)


def _style_worksheet(worksheet, df: pd.DataFrame, header_color='1E3A8A'):
    """Applies modern executive headers, borders, and auto column widths."""
    if df.empty or len(df.columns) == 0:
        return

    header_fill = PatternFill(start_color=header_color, end_color=header_color, fill_type='solid')
    header_font = Font(name='Calibri', size=11, bold=True, color='FFFFFF')
    center_align = Alignment(horizontal='center', vertical='center', wrap_text=False)
    thin_border = Border(
        left=Side(style='thin', color='E2E8F0'),
        right=Side(style='thin', color='E2E8F0'),
        top=Side(style='thin', color='E2E8F0'),
        bottom=Side(style='thin', color='E2E8F0')
    )

    # Style header row
    worksheet.row_dimensions[1].height = 26
    for col_num, col_name in enumerate(df.columns, 1):
        cell = worksheet.cell(row=1, column=col_num)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = center_align
        cell.border = thin_border

        # Auto-fit column width
        max_len = len(str(col_name))
        for row in range(2, min(len(df) + 2, 75)):
            v = worksheet.cell(row=row, column=col_num).value
            if v is not None:
                max_len = max(max_len, len(str(v)))
        col_letter = get_column_letter(col_num)
        worksheet.column_dimensions[col_letter].width = max(min(max_len + 4, 48), 13)

    # Style data rows
    for row_idx in range(2, len(df) + 2):
        worksheet.row_dimensions[row_idx].height = 20
        for col_idx in range(1, len(df.columns) + 1):
            cell = worksheet.cell(row=row_idx, column=col_idx)
            cell.border = thin_border
            col_name = str(df.columns[col_idx - 1])

            # Status / Risk / Tier text highlights
            val_upper = str(cell.value or '').upper()
            if any(k in col_name for k in ('Status', 'Risk', 'Tier', 'Grade', 'Rating')):
                if any(pos in val_upper for pos in ('ELITE', 'HIGH PERFORMER', 'CONSISTENT', 'PAID', 'LOW', 'ACTIVE', 'GRADE A')):
                    cell.font = Font(name='Calibri', bold=True, color='059669')  # Emerald
                elif any(med in val_upper for med in ('MODERATE', 'MEDIUM', 'LATE', 'AT_RISK', 'GRADE B', 'SLIPPING')):
                    cell.font = Font(name='Calibri', bold=True, color='D97706')  # Amber
                elif any(neg in val_upper for neg in ('CHURNED', 'HIGH', 'MISSED', 'INACTIVE', 'DORMANT', 'GRADE C', 'DROPOUT')):
                    cell.font = Font(name='Calibri', bold=True, color='DC2626')  # Red

            # Number formatting
            if any(k in col_name for k in ('Amount', 'Price', 'Total Paid', 'Revenue')):
                cell.number_format = '"Rs. "#,##0.00'


# ══════════════════════════════════════════════════════════════════════════════
# 1. MEMBER PERFORMANCE STATUS ANALYSIS REPORT (FOR ALL MEMBERS PAGE)
# ══════════════════════════════════════════════════════════════════════════════

def _calculate_member_performance_row(m, today=None):
    if today is None:
        today = date.today()

    thirty_days_ago = today - timedelta(days=30)
    seven_days_ago = today - timedelta(days=7)
    month_start = today.replace(day=1)

    u = getattr(m, 'user', m)
    plan = getattr(m, 'plan', None)
    pred = getattr(m, 'latest_prediction', None)

    # Attendance visit stats
    all_visits = []
    if hasattr(m, 'attendance') and m.attendance is not None:
        try:
            all_visits = list(m.attendance)
        except Exception:
            all_visits = []

    total_visits = len(all_visits)
    last_30_visits = sum(1 for v in all_visits if getattr(v, 'check_in_date', None) and v.check_in_date >= thirty_days_ago)
    last_7_visits = sum(1 for v in all_visits if getattr(v, 'check_in_date', None) and v.check_in_date >= seven_days_ago)
    month_visits = sum(1 for v in all_visits if getattr(v, 'check_in_date', None) and v.check_in_date >= month_start)

    weekly_goal = _safe_int(getattr(m, 'weekly_visit_goal', 3), default=3)
    avg_weekly_freq = round(last_30_visits / 4.0, 1)

    if weekly_goal > 0:
        goal_adherence = round((avg_weekly_freq / weekly_goal) * 100, 1)
    else:
        goal_adherence = 100.0

    # Consistency Grade
    if goal_adherence >= 90:
        grade = "Grade A+ (Elite)"
    elif goal_adherence >= 75:
        grade = "Grade A (Consistent)"
    elif goal_adherence >= 50:
        grade = "Grade B (Moderate)"
    else:
        grade = "Grade C (Low Adherence)"

    # Performance Status Tier
    member_status = str(getattr(m, 'status', 'active') or 'active').lower()
    if member_status == 'churned':
        perf_status = "❌ Dropout / Churned"
    elif goal_adherence >= 85 and last_30_visits >= 10:
        perf_status = "🏆 Elite High Performer"
    elif goal_adherence >= 65 and last_30_visits >= 6:
        perf_status = "🔥 Consistent Athlete"
    elif last_30_visits >= 3:
        perf_status = "⚡ Moderate Engagement"
    else:
        perf_status = "⚠️ At Risk / Low Activity"

    # Physical vitals & progress
    weight_kg = _safe_float(getattr(m, 'weight_kg', None))
    target_weight_kg = _safe_float(getattr(m, 'target_weight_kg', None))
    height_cm = _safe_float(getattr(m, 'height_cm', None))
    bmi_val = _safe_float(getattr(m, 'bmi', None))

    # Weight delta to target
    if weight_kg > 0 and target_weight_kg > 0:
        delta = round(target_weight_kg - weight_kg, 1)
        delta_str = f"{'+' if delta > 0 else ''}{delta:g} kg to target"
    else:
        delta_str = "N/A"

    # BMI Classification
    if bmi_val > 0:
        if bmi_val < 18.5:
            bmi_cat = f"{bmi_val:.1f} (Underweight)"
        elif bmi_val < 25.0:
            bmi_cat = f"{bmi_val:.1f} (Normal / Fit)"
        elif bmi_val < 30.0:
            bmi_cat = f"{bmi_val:.1f} (Overweight)"
        else:
            bmi_cat = f"{bmi_val:.1f} (Obese)"
    else:
        bmi_cat = "Not Recorded"

    # Churn tier and diagnosis
    risk_level = str(getattr(pred, 'risk_level', None) or getattr(m, 'risk_level', 'Low') or 'Low').upper()
    churn_prob = _safe_float(getattr(pred, 'churn_probability', None) or getattr(m, 'churn_probability', 0.0))
    retention_score = max(0.0, round((1.0 - churn_prob) * 100, 1))

    # Actionable AI Trainer Diagnosis
    top_reason = _safe_str(getattr(pred, 'top_reason', None) or getattr(m, 'top_reason', ''))
    if "Elite" in perf_status or "Consistent" in perf_status:
        trainer_action = "Outstanding gym adherence. Nutrition protocol active. Ready for advanced progression."
    elif member_status == 'churned':
        trainer_action = "Membership lapsed/churned. Send win-back discount offer."
    elif "At Risk" in perf_status or risk_level == 'HIGH':
        trainer_action = f"Workout frequency dropping. High churn likelihood ({churn_prob:.1%}). Urgent trainer check-in call required."
    else:
        trainer_action = "Steady progress. Encourage booking trainer assessment to improve weekly consistency."
    if top_reason:
        trainer_action += f" [Note: {top_reason}]"

    # Plan details
    plan_name = plan.name if plan and hasattr(plan, 'name') else 'No Plan'
    tenure = _safe_int(getattr(m, 'tenure_months', 0))

    return {
        'Member ID': f"GRM-{m.id:04d}",
        'Athlete Name': _safe_str(getattr(u, 'name', '')) or _safe_str(getattr(m, 'name', '')),
        'Phone Number': _safe_str(getattr(m, 'phone', '')) or 'N/A',
        'Email Address': _safe_str(getattr(u, 'email', '')) or _safe_str(getattr(m, 'email', '')),
        'Membership Plan': plan_name,
        'Tenure (Months)': f"{tenure} Mo",
        'Gym Performance Status': perf_status,
        'Weekly Goal (Days)': f"{weekly_goal} days/wk",
        'Actual Frequency (Avg)': f"{avg_weekly_freq} days/wk",
        'Goal Completion Rate': f"{goal_adherence:.1f}%",
        'Consistency Grade': grade,
        'Visits (Last 30 Days)': last_30_visits,
        'Visits (This Month)': month_visits,
        'Total Lifetime Visits': total_visits,
        'Training Goal': _safe_str(getattr(m, 'goal', 'General Fitness')).replace('_', ' ').title(),
        'Diet Preference': _safe_str(getattr(m, 'diet_preference', 'Veg')).replace('_', ' ').title(),
        'Current Weight (kg)': f"{weight_kg:g} kg" if weight_kg > 0 else 'N/A',
        'Target Weight (kg)': f"{target_weight_kg:g} kg" if target_weight_kg > 0 else 'N/A',
        'Progress Delta': delta_str,
        'BMI & Classification': bmi_cat,
        'Daily Target (kcal)': f"{_safe_float(getattr(m, 'target_calories', 0)):,.0f} kcal" if getattr(m, 'target_calories', None) else 'N/A',
        'Daily Protein (g)': f"{_safe_float(getattr(m, 'protein_g', 0)):.0f}g" if getattr(m, 'protein_g', None) else 'N/A',
        'Allergies Protected': _safe_str(getattr(m, 'allergies', 'None')) or 'None',
        'Custom Symptoms Noted': _safe_str(getattr(m, 'allergy_symptoms', 'None')) or 'None',
        'AI Churn Risk Tier': risk_level,
        'Retention Score': f"{retention_score:.1f}%",
        'AI Performance Diagnosis & Trainer Action': trainer_action,
    }


def export_member_performance_excel(members) -> io.BytesIO:
    """
    Exports strictly the gym performance status and analytics of all members:
    - Sheet 1: Member Performance Status Analysis (Workout consistency, Goal completion, Vitals, Diet, AI Diagnosis)
    - Sheet 2: Gym Executive Performance KPI Summary
    """
    today = date.today()
    rows = []
    # Filter out pure admin accounts
    for m in members:
        if not m or getattr(m, 'role', 'member') == 'admin':
            continue
        rows.append(_calculate_member_performance_row(m, today))

    df_perf = pd.DataFrame(rows)

    # Build KPI Summary Sheet
    total_athletes = len(rows)
    elite_count = sum(1 for r in rows if 'Elite' in r['Gym Performance Status'])
    consistent_count = sum(1 for r in rows if 'Consistent' in r['Gym Performance Status'])
    moderate_count = sum(1 for r in rows if 'Moderate' in r['Gym Performance Status'])
    risk_count = sum(1 for r in rows if 'At Risk' in r['Gym Performance Status'])
    churn_count = sum(1 for r in rows if 'Dropout' in r['Gym Performance Status'])

    summary_rows = [
        {'Gym Performance Metric': 'Total Athletes Analyzed', 'Value': total_athletes, 'Analysis / Benchmark': 'Total registered gym athletes'},
        {'Gym Performance Metric': '🏆 Elite High Performers', 'Value': elite_count, 'Analysis / Benchmark': f"{round((elite_count/total_athletes)*100, 1) if total_athletes else 0}% of gym (>= 85% goal adherence)"},
        {'Gym Performance Metric': '🔥 Consistent Athletes', 'Value': consistent_count, 'Analysis / Benchmark': f"{round((consistent_count/total_athletes)*100, 1) if total_athletes else 0}% of gym (65% - 84% goal adherence)"},
        {'Gym Performance Metric': '⚡ Moderate Activity', 'Value': moderate_count, 'Analysis / Benchmark': f"{round((moderate_count/total_athletes)*100, 1) if total_athletes else 0}% of gym (steady periodic visits)"},
        {'Gym Performance Metric': '⚠️ Low Engagement / Slipping', 'Value': risk_count, 'Analysis / Benchmark': f"{round((risk_count/total_athletes)*100, 1) if total_athletes else 0}% of gym (attendance dropping, intervention recommended)"},
        {'Gym Performance Metric': '❌ Inactive / Churned Members', 'Value': churn_count, 'Analysis / Benchmark': f"{round((churn_count/total_athletes)*100, 1) if total_athletes else 0}% of gym (membership expired / dormant)"},
        {'Gym Performance Metric': 'Report Generated On', 'Value': datetime.now().strftime('%d %B %Y, %I:%M %p'), 'Analysis / Benchmark': 'Automated GymRetain AI Intelligence Engine'}
    ]
    df_summary = pd.DataFrame(summary_rows)

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df_perf.to_excel(writer, sheet_name='Member Performance Status', index=False)
        _style_worksheet(writer.sheets['Member Performance Status'], df_perf, header_color='065F46')  # Forest green

        df_summary.to_excel(writer, sheet_name='Gym Performance Summary', index=False)
        _style_worksheet(writer.sheets['Gym Performance Summary'], df_summary, header_color='1E3A8A')  # Deep navy

    output.seek(0)
    return output


# ══════════════════════════════════════════════════════════════════════════════
# 2. DEDICATED ATTENDANCE REPORT ON ALL MEMBERS
# ══════════════════════════════════════════════════════════════════════════════

def export_attendance_report_excel(members, attendances=None) -> io.BytesIO:
    """
    Dedicated comprehensive Attendance Excel Report on all members:
    - Sheet 1: All Members Attendance Summary (Every member's visit metrics, goals, consistency, last seen)
    - Sheet 2: Detailed Check-In Logs (Complete chronological log of check-ins)
    - Sheet 3: Session Slot & Time Analysis (Morning vs Afternoon vs Evening distribution)
    """
    today = date.today()
    thirty_days_ago = today - timedelta(days=30)
    seven_days_ago = today - timedelta(days=7)
    month_start = today.replace(day=1)

    member_rows = []
    slot_counter = Counter()

    for m in members:
        if not m or getattr(m, 'role', 'member') == 'admin':
            continue

        u = getattr(m, 'user', m)
        plan = getattr(m, 'plan', None)

        all_visits = []
        if hasattr(m, 'attendance') and m.attendance is not None:
            try:
                all_visits = list(m.attendance)
            except Exception:
                all_visits = []

        total_visits = len(all_visits)
        month_visits = sum(1 for v in all_visits if getattr(v, 'check_in_date', None) and v.check_in_date >= month_start)
        last_30_visits = sum(1 for v in all_visits if getattr(v, 'check_in_date', None) and v.check_in_date >= thirty_days_ago)
        last_7_visits = sum(1 for v in all_visits if getattr(v, 'check_in_date', None) and v.check_in_date >= seven_days_ago)

        weekly_goal = _safe_int(getattr(m, 'weekly_visit_goal', 3), default=3)
        avg_weekly_freq = round(last_30_visits / 4.0, 1)

        goal_rate = round((avg_weekly_freq / weekly_goal) * 100, 1) if weekly_goal > 0 else 100.0

        # Slot preference & last visit
        member_slots = Counter([getattr(v, 'session_period', 'Morning') for v in all_visits if getattr(v, 'session_period', None)])
        fav_slot = member_slots.most_common(1)[0][0] if member_slots else 'N/A'
        for s, c in member_slots.items():
            slot_counter[s] += c

        # Last visit date and days absent
        dates = [v.check_in_date for v in all_visits if getattr(v, 'check_in_date', None)]
        if dates:
            last_date = max(dates)
            days_ago = (today - last_date).days
            days_ago_str = "Today" if days_ago == 0 else f"{days_ago} day{'s' if days_ago != 1 else ''} ago"
            last_date_str = last_date.strftime('%Y-%m-%d')
        else:
            days_ago = 999
            days_ago_str = "No visits logged"
            last_date_str = "Never"

        # Primary check-in method
        methods = Counter([getattr(v, 'check_in_method', 'qr_scan') for v in all_visits if getattr(v, 'check_in_method', None)])
        top_method = methods.most_common(1)[0][0] if methods else 'qr_scan'
        method_str = 'QR Scanner' if 'qr' in top_method.lower() else 'Desk Manual'

        # Attendance Rating Tier
        if days_ago <= 5 and goal_rate >= 80:
            att_tier = "⭐ Peak Performer (Highly Consistent)"
        elif days_ago <= 7 and goal_rate >= 60:
            att_tier = "🔥 Consistent Athlete"
        elif days_ago <= 14:
            att_tier = "⚡ Moderate Regular"
        elif days_ago <= 30:
            att_tier = "⚠️ Irregular (Attendance Slipping)"
        else:
            att_tier = "🚨 Dormant / High Drop-off"

        member_rows.append({
            'Member ID': f"GRM-{m.id:04d}",
            'Athlete Name': _safe_str(getattr(u, 'name', '')) or _safe_str(getattr(m, 'name', '')),
            'Phone Number': _safe_str(getattr(m, 'phone', '')) or 'N/A',
            'Email Address': _safe_str(getattr(u, 'email', '')) or _safe_str(getattr(m, 'email', '')),
            'Membership Plan': plan.name if plan and hasattr(plan, 'name') else 'No Plan',
            'Member Status': str(getattr(m, 'status', 'active') or 'active').upper(),
            'Weekly Target (Days)': weekly_goal,
            'Total Lifetime Visits': total_visits,
            'Visits (This Month)': month_visits,
            'Visits (Last 30 Days)': last_30_visits,
            'Visits (This Week)': last_7_visits,
            'Avg Frequency (Days/Wk)': avg_weekly_freq,
            'Goal Adherence Rate': f"{goal_rate:.1f}%",
            'Attendance Rating': att_tier,
            'Preferred Workout Slot': fav_slot,
            'Last Check-in Date': last_date_str,
            'Days Since Last Visit': days_ago_str,
            'Primary Check-In Mode': method_str,
        })

    df_members_att = pd.DataFrame(member_rows)

    # Sheet 2: Detailed Check-in logs
    log_rows = []
    if attendances is not None:
        for a in attendances:
            if not a:
                continue
            m = getattr(a, 'member', None)
            u = getattr(m, 'user', m) if m else None

            time_str = ''
            if getattr(a, 'check_in_time', None):
                try:
                    time_str = a.check_in_time.strftime('%I:%M %p')
                except Exception:
                    time_str = str(a.check_in_time)

            dist_val = getattr(a, 'distance_meters', None)
            dist_str = f"{dist_val:.1f} m" if dist_val is not None else 'N/A (Desk Manual)'
            status_verif = "Verified (Geofenced)" if dist_val is not None and dist_val <= 50 else "Desk Admin Override"

            c_date = getattr(a, 'check_in_date', None)
            day_of_week = c_date.strftime('%A') if c_date else ''

            log_rows.append({
                'Log ID': f"ATT-{a.id:05d}",
                'Check-In Date': _format_date(c_date),
                'Day of Week': day_of_week,
                'Check-In Time': time_str,
                'Session Period': _safe_str(getattr(a, 'session_period', 'Morning')),
                'Member ID': f'GRM-{m.id:04d}' if m else f'#{getattr(a, "member_id", "N/A")}',
                'Member Name': _safe_str(getattr(u, 'name', '')) if u else 'N/A',
                'Phone Number': _safe_str(getattr(m, 'phone', '')) if m and getattr(m, 'phone', None) else 'N/A',
                'Check-In Method': _safe_str(getattr(a, 'check_in_method', 'qr_scan')).replace('_', ' ').title(),
                'Geofence Distance': dist_str,
                'Verification Status': status_verif,
            })

    if not log_rows:
        df_logs = pd.DataFrame(columns=[
            'Log ID', 'Check-In Date', 'Day of Week', 'Check-In Time', 'Session Period',
            'Member ID', 'Member Name', 'Phone Number', 'Check-In Method', 'Geofence Distance',
            'Verification Status'
        ])
    else:
        df_logs = pd.DataFrame(log_rows)

    # Sheet 3: Slot Breakdown
    total_slots = sum(slot_counter.values()) or 1
    slot_rows = [
        {'Workout Session Slot': 'Morning (6:00 AM - 12:00 PM)', 'Total Visits Logged': slot_counter.get('Morning', 0), 'Share of Traffic': f"{round((slot_counter.get('Morning', 0)/total_slots)*100, 1)}%"},
        {'Workout Session Slot': 'Afternoon (12:00 PM - 4:00 PM)', 'Total Visits Logged': slot_counter.get('Afternoon', 0), 'Share of Traffic': f"{round((slot_counter.get('Afternoon', 0)/total_slots)*100, 1)}%"},
        {'Workout Session Slot': 'Evening (4:00 PM - 10:00 PM)', 'Total Visits Logged': slot_counter.get('Evening', 0), 'Share of Traffic': f"{round((slot_counter.get('Evening', 0)/total_slots)*100, 1)}%"},
    ]
    df_slots = pd.DataFrame(slot_rows)

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df_members_att.to_excel(writer, sheet_name='Members Attendance Summary', index=False)
        _style_worksheet(writer.sheets['Members Attendance Summary'], df_members_att, header_color='065F46')  # Emerald

        df_logs.to_excel(writer, sheet_name='All Check-In Logs', index=False)
        _style_worksheet(writer.sheets['All Check-In Logs'], df_logs, header_color='1E3A8A')  # Navy

        df_slots.to_excel(writer, sheet_name='Slot & Capacity Analytics', index=False)
        _style_worksheet(writer.sheets['Slot & Capacity Analytics'], df_slots, header_color='7C2D12')  # Amber/Bronze

    output.seek(0)
    return output


# ══════════════════════════════════════════════════════════════════════════════
# 3. FINANCIAL TRANSACTIONS REPORT
# ══════════════════════════════════════════════════════════════════════════════

def export_transactions_excel(payments) -> io.BytesIO:
    """Exports financial payments & receipts list into a styled Excel workbook."""
    rows = []
    for p in payments:
        if not p:
            continue
        m = getattr(p, 'member', None)
        u = getattr(m, 'user', m) if m else None

        status_val = str(getattr(p, 'status', 'PENDING') or 'PENDING').upper()
        amount_val = _safe_float(getattr(p, 'amount', 0))

        rows.append({
            'Transaction ID': _safe_str(getattr(p, 'transaction_id', '')) or f'TXN-{p.id:06d}',
            'Member ID': f'GRM-{m.id:04d}' if m else f'#{getattr(p, "member_id", "N/A")}',
            'Member Name': _safe_str(getattr(u, 'name', '')) if u else 'N/A',
            'Email': _safe_str(getattr(u, 'email', '')) if u else 'N/A',
            'Phone': _safe_str(getattr(m, 'phone', '')) if m and getattr(m, 'phone', None) else 'N/A',
            'Plan': getattr(p, 'plan_name', 'Standard Plan') or 'Standard Plan',
            'Amount (Rs.)': amount_val,
            'Payment Method': _safe_str(getattr(p, 'payment_method', 'UPI')) or 'UPI',
            'Due Date': _format_date(getattr(p, 'due_date', None)),
            'Paid Date': _format_date(getattr(p, 'paid_date', None)) or 'Pending',
            'Status': status_val,
            'Notes': _safe_str(getattr(p, 'notes', '')),
        })

    if not rows:
        df = pd.DataFrame(columns=[
            'Transaction ID', 'Member ID', 'Member Name', 'Email', 'Phone', 'Plan',
            'Amount (Rs.)', 'Payment Method', 'Due Date', 'Paid Date', 'Status', 'Notes'
        ])
    else:
        df = pd.DataFrame(rows)

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Transactions & Dues', index=False)
        _style_worksheet(writer.sheets['Transactions & Dues'], df, header_color='0F172A')

    output.seek(0)
    return output


# ══════════════════════════════════════════════════════════════════════════════
# 4. MASTER REPORT (FULL COMPREHENSIVE INTELLIGENCE WORKBOOK)
# ══════════════════════════════════════════════════════════════════════════════

def export_master_report_excel(members, payments=None, attendances=None) -> io.BytesIO:
    """Exports a comprehensive multi-sheet Master Intelligence Workbook."""
    # Sheet 1: Performance
    today = date.today()
    perf_rows = []
    for m in members:
        if not m or getattr(m, 'role', 'member') == 'admin':
            continue
        perf_rows.append(_calculate_member_performance_row(m, today))
    df_perf = pd.DataFrame(perf_rows)

    # Sheet 2: Attendance Summary
    att_buf = export_attendance_report_excel(members, attendances)
    # Sheet 3: Transactions
    tx_buf = export_transactions_excel(payments if payments is not None else [])

    # Read the dataframes from those specialized builders for consolidation
    df_tx = pd.read_excel(tx_buf, sheet_name='Transactions & Dues')
    df_att_summary = pd.read_excel(att_buf, sheet_name='Members Attendance Summary')
    df_att_logs = pd.read_excel(att_buf, sheet_name='All Check-In Logs')

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df_perf.to_excel(writer, sheet_name='Gym Performance Analysis', index=False)
        _style_worksheet(writer.sheets['Gym Performance Analysis'], df_perf, header_color='065F46')

        df_att_summary.to_excel(writer, sheet_name='Attendance Summary', index=False)
        _style_worksheet(writer.sheets['Attendance Summary'], df_att_summary, header_color='1E3A8A')

        df_tx.to_excel(writer, sheet_name='Financial Ledger', index=False)
        _style_worksheet(writer.sheets['Financial Ledger'], df_tx, header_color='0F172A')

        df_att_logs.to_excel(writer, sheet_name='Check-In History Logs', index=False)
        _style_worksheet(writer.sheets['Check-In History Logs'], df_att_logs, header_color='7C2D12')

    output.seek(0)
    return output
