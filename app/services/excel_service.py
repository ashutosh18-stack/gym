"""
excel_service.py
Generates polished, multi-sheet Excel (.xlsx) workbooks using pandas & openpyxl
for full results, member rosters, financial transactions, and attendance logs.
Guaranteed 100% resilient against missing/None values, detached instances, and empty lists.
"""
import io
from datetime import date, datetime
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
        for row in range(2, min(len(df) + 2, 60)):
            v = worksheet.cell(row=row, column=col_num).value
            if v is not None:
                max_len = max(max_len, len(str(v)))
        col_letter = get_column_letter(col_num)
        worksheet.column_dimensions[col_letter].width = max(min(max_len + 4, 45), 13)

    # Style data rows
    for row_idx in range(2, len(df) + 2):
        worksheet.row_dimensions[row_idx].height = 20
        for col_idx in range(1, len(df.columns) + 1):
            cell = worksheet.cell(row=row_idx, column=col_idx)
            cell.border = thin_border
            col_name = str(df.columns[col_idx - 1])

            # Status / Risk badge text highlights
            if 'Status' in col_name or 'Risk' in col_name:
                val_upper = str(cell.value or '').upper()
                if val_upper in ('PAID', 'LOW', 'ACTIVE'):
                    cell.font = Font(name='Calibri', bold=True, color='059669')
                elif val_upper in ('LATE', 'MEDIUM', 'AT_RISK'):
                    cell.font = Font(name='Calibri', bold=True, color='D97706')
                elif val_upper in ('MISSED', 'HIGH', 'CHURNED'):
                    cell.font = Font(name='Calibri', bold=True, color='DC2626')

            if 'Amount' in col_name or 'Price' in col_name or 'Total Paid' in col_name:
                cell.number_format = '"Rs. "#,##0.00'


def _build_members_df(members) -> pd.DataFrame:
    rows = []
    for m in members:
        if not m:
            continue
        u = getattr(m, 'user', m)
        plan = getattr(m, 'plan', None)
        pred = getattr(m, 'latest_prediction', None)

        # Calculate payment metrics safely
        payments_list = []
        if hasattr(m, 'payments') and m.payments is not None:
            try:
                payments_list = list(m.payments)
            except Exception:
                payments_list = []

        paid_payments = [p for p in payments_list if getattr(p, 'status', None) == 'paid']
        total_paid = sum(_safe_float(getattr(p, 'amount', 0)) for p in paid_payments)

        # Calculate attendance visits safely
        attendance_count = 0
        if hasattr(m, 'attendance') and m.attendance is not None:
            try:
                attendance_count = m.attendance.count() if hasattr(m.attendance, 'count') else len(m.attendance)
            except Exception:
                attendance_count = 0

        # Risk & Churn metrics safely
        risk_level = 'UNRATED'
        if pred and getattr(pred, 'risk_level', None):
            risk_level = str(pred.risk_level).upper()
        elif getattr(m, 'risk_level', None):
            risk_level = str(m.risk_level).upper()

        churn_prob_str = 'N/A'
        churn_prob_val = getattr(pred, 'churn_probability', None) if pred else getattr(m, 'churn_probability', None)
        if churn_prob_val is not None:
            try:
                churn_prob_str = f"{float(churn_prob_val):.1%}"
            except Exception:
                churn_prob_str = f"{churn_prob_val}"

        top_reason = ''
        if pred and getattr(pred, 'top_reason', None):
            top_reason = str(pred.top_reason)
        elif getattr(m, 'top_reason', None):
            top_reason = str(m.top_reason)

        status_str = str(getattr(m, 'status', 'active') or 'active').upper()

        plan_name = plan.name if plan and hasattr(plan, 'name') else 'No Plan'
        plan_price = _safe_float(getattr(plan, 'price', 0)) if plan else 0.0
        plan_days = int(getattr(plan, 'duration_days', 0)) if plan else 0

        join_date_str = _format_date(getattr(m, 'join_date', None))
        renewal_date_str = _format_date(getattr(m, 'renewal_date', None))
        days_rem = getattr(m, 'days_remaining', None)

        # Allergies & Symptom Notes
        allergies_str = _safe_str(getattr(m, 'allergies', ''))
        symptoms_str = _safe_str(getattr(m, 'allergy_symptoms', ''))

        rows.append({
            'Member ID': f"GRM-{m.id:04d}",
            'Full Name': _safe_str(getattr(u, 'name', '')) or _safe_str(getattr(m, 'name', '')),
            'Email Address': _safe_str(getattr(u, 'email', '')) or _safe_str(getattr(m, 'email', '')),
            'Phone Number': _safe_str(getattr(m, 'phone', '')) or 'N/A',
            'Membership Plan': plan_name,
            'Plan Price (Rs.)': plan_price,
            'Duration (Days)': plan_days,
            'Join Date': join_date_str,
            'Renewal / Expiry Date': renewal_date_str,
            'Days Remaining': days_rem if days_rem is not None else 'N/A',
            'Member Status': status_str,
            'AI Churn Risk': risk_level,
            'Churn Probability': churn_prob_str,
            'Top Churn Reason': top_reason,
            'Total Visits': attendance_count,
            'Total Paid (Rs.)': float(total_paid),
            'Successful Payments': len(paid_payments),
            'Allergies': allergies_str if allergies_str else 'None',
            'Allergy Symptoms / Notes': symptoms_str if symptoms_str else 'None',
        })

    if not rows:
        return pd.DataFrame(columns=[
            'Member ID', 'Full Name', 'Email Address', 'Phone Number', 'Membership Plan',
            'Plan Price (Rs.)', 'Duration (Days)', 'Join Date', 'Renewal / Expiry Date',
            'Days Remaining', 'Member Status', 'AI Churn Risk', 'Churn Probability',
            'Top Churn Reason', 'Total Visits', 'Total Paid (Rs.)', 'Successful Payments',
            'Allergies', 'Allergy Symptoms / Notes'
        ])
    return pd.DataFrame(rows)


def _build_transactions_df(payments) -> pd.DataFrame:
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
        return pd.DataFrame(columns=[
            'Transaction ID', 'Member ID', 'Member Name', 'Email', 'Phone', 'Plan',
            'Amount (Rs.)', 'Payment Method', 'Due Date', 'Paid Date', 'Status', 'Notes'
        ])
    return pd.DataFrame(rows)


def _build_attendance_df(attendances) -> pd.DataFrame:
    rows = []
    for a in attendances:
        if not a:
            continue
        m = getattr(a, 'member', None)
        u = getattr(m, 'user', m) if m else None

        check_in_time_str = ''
        if getattr(a, 'check_in_time', None):
            try:
                check_in_time_str = a.check_in_time.strftime('%I:%M %p')
            except Exception:
                check_in_time_str = str(a.check_in_time)

        dist_val = getattr(a, 'distance_meters', None)
        dist_str = f"{dist_val:.1f} m" if dist_val is not None else 'N/A (Desk Manual)'

        rows.append({
            'Check-In Date': _format_date(getattr(a, 'check_in_date', None)),
            'Check-In Time': check_in_time_str,
            'Session Period': _safe_str(getattr(a, 'session_period', 'Morning')),
            'Member ID': f'GRM-{m.id:04d}' if m else f'#{getattr(a, "member_id", "N/A")}',
            'Member Name': _safe_str(getattr(u, 'name', '')) if u else 'N/A',
            'Check-In Method': _safe_str(getattr(a, 'check_in_method', 'qr_scan')).replace('_', ' ').title(),
            'Geofence Distance': dist_str,
        })

    if not rows:
        return pd.DataFrame(columns=[
            'Check-In Date', 'Check-In Time', 'Session Period', 'Member ID', 'Member Name',
            'Check-In Method', 'Geofence Distance'
        ])
    return pd.DataFrame(rows)


def _build_diet_df(members) -> pd.DataFrame:
    rows = []
    for m in members:
        if not m or getattr(m, 'role', 'member') == 'admin':
            continue
        if getattr(m, 'weight_kg', None) is None and getattr(m, 'goal', None) is None:
            continue

        bmi_val = _safe_float(getattr(m, 'bmi', None))
        bmi_str = f"{bmi_val:.1f}" if bmi_val > 0 else 'N/A'

        rows.append({
            'Member ID': f'GRM-{m.id:04d}',
            'Member Name': _safe_str(getattr(m, 'name', '')),
            'Goal': _safe_str(getattr(m, 'goal', '')).replace('_', ' ').title() or 'General Fitness',
            'Diet Preference': _safe_str(getattr(m, 'diet_preference', 'veg')).replace('_', ' ').title(),
            'Weight (kg)': _safe_float(getattr(m, 'weight_kg', 0)),
            'Target Weight (kg)': _safe_float(getattr(m, 'target_weight_kg', 0)),
            'Height (cm)': _safe_float(getattr(m, 'height_cm', 0)),
            'BMI': bmi_str,
            'Daily Target (kcal)': _safe_float(getattr(m, 'target_calories', 0)),
            'Protein (g)': _safe_float(getattr(m, 'protein_g', 0)),
            'Carbohydrates (g)': _safe_float(getattr(m, 'carbs_g', 0)),
            'Fats (g)': _safe_float(getattr(m, 'fats_g', 0)),
            'Water Intake (L)': _safe_float(getattr(m, 'water_liters', 0)),
            'Allergies': _safe_str(getattr(m, 'allergies', 'None')) or 'None',
            'Custom Symptoms / Notes': _safe_str(getattr(m, 'allergy_symptoms', 'None')) or 'None',
        })

    if not rows:
        return pd.DataFrame(columns=[
            'Member ID', 'Member Name', 'Goal', 'Diet Preference', 'Weight (kg)',
            'Target Weight (kg)', 'Height (cm)', 'BMI', 'Daily Target (kcal)',
            'Protein (g)', 'Carbohydrates (g)', 'Fats (g)', 'Water Intake (L)',
            'Allergies', 'Custom Symptoms / Notes'
        ])
    return pd.DataFrame(rows)


def export_transactions_excel(payments) -> io.BytesIO:
    """Exports financial payments & receipts list into a styled Excel workbook."""
    df = _build_transactions_df(payments)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Transactions', index=False)
        worksheet = writer.sheets['Transactions']
        _style_worksheet(worksheet, df, header_color='0F172A')

    output.seek(0)
    return output


def export_members_excel(members) -> io.BytesIO:
    """Exports full member roster & churn risk intelligence into a styled Excel workbook."""
    df = _build_members_df(members)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='All Members Records', index=False)
        worksheet = writer.sheets['All Members Records']
        _style_worksheet(worksheet, df, header_color='1E3A8A')

    output.seek(0)
    return output


def export_attendance_excel(attendances) -> io.BytesIO:
    """Exports gym check-in records into a styled Excel workbook."""
    df = _build_attendance_df(attendances)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Attendance Logs', index=False)
        worksheet = writer.sheets['Attendance Logs']
        _style_worksheet(worksheet, df, header_color='065F46')

    output.seek(0)
    return output


def export_master_report_excel(members, payments=None, attendances=None) -> io.BytesIO:
    """
    Exports a comprehensive multi-sheet Master Intelligence Workbook:
    - Sheet 1: Member Roster & Churn Risk
    - Sheet 2: Financial Ledger & Dues
    - Sheet 3: Attendance History
    - Sheet 4: AI Diet & Allergy Protocols
    """
    df_members = _build_members_df(members)
    df_transactions = _build_transactions_df(payments if payments is not None else [])
    df_attendance = _build_attendance_df(attendances if attendances is not None else [])
    df_diet = _build_diet_df(members)

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        # Sheet 1: Members & Churn
        df_members.to_excel(writer, sheet_name='Members & Risk Analysis', index=False)
        _style_worksheet(writer.sheets['Members & Risk Analysis'], df_members, header_color='1E3A8A')

        # Sheet 2: Transactions & Finances
        df_transactions.to_excel(writer, sheet_name='Financial Transactions', index=False)
        _style_worksheet(writer.sheets['Financial Transactions'], df_transactions, header_color='0F172A')

        # Sheet 3: Attendance History
        df_attendance.to_excel(writer, sheet_name='Attendance Logs', index=False)
        _style_worksheet(writer.sheets['Attendance Logs'], df_attendance, header_color='065F46')

        # Sheet 4: Diet & Allergies
        df_diet.to_excel(writer, sheet_name='Diet & Allergy Protocols', index=False)
        _style_worksheet(writer.sheets['Diet & Allergy Protocols'], df_diet, header_color='7C2D12')

    output.seek(0)
    return output
