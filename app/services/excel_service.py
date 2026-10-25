"""
excel_service.py
Generates polished Excel (.xlsx) spreadsheets using pandas & openpyxl
for full results and transaction records download.
"""
import io
import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter


def export_transactions_excel(payments) -> io.BytesIO:
    """
    Exports a list of Payment models into a styled Excel workbook.
    """
    rows = []
    for p in payments:
        m = p.member
        u = m.user if m else None
        plan = m.plan if m else None
        
        rows.append({
            'Transaction ID': p.transaction_id or f'TXN-{p.id:06d}',
            'Member ID': f'GRM-{m.id:04d}' if m else f'#{p.member_id}',
            'Member Name': u.name if u else 'N/A',
            'Email': u.email if u else 'N/A',
            'Phone': m.phone if m and m.phone else 'N/A',
            'Plan': p.plan_name,
            'Amount (Rs.)': float(p.amount),
            'Payment Method': p.payment_method or 'UPI',
            'Due Date': p.due_date.strftime('%Y-%m-%d') if p.due_date else '',
            'Paid Date': p.paid_date.strftime('%Y-%m-%d') if p.paid_date else 'Pending',
            'Status': p.status.upper(),
            'Notes': p.notes or '',
        })
        
    df = pd.DataFrame(rows)
    
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Transactions', index=False)
        worksheet = writer.sheets['Transactions']
        
        # Style the header
        header_fill = PatternFill(start_color='0F172A', end_color='0F172A', fill_type='solid') # Navy
        header_font = Font(name='Calibri', size=11, bold=True, color='FFFFFF')
        
        for col_num, col_name in enumerate(df.columns, 1):
            cell = worksheet.cell(row=1, column=col_num)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center', vertical='center')
            
            # Auto-adjust column width
            max_len = max(df[col_name].astype(str).map(len).max() if not df.empty else 0, len(col_name)) + 4
            col_letter = get_column_letter(col_num)
            worksheet.column_dimensions[col_letter].width = max(max_len, 12)
            
        # Format rows
        for row_idx in range(2, len(df) + 2):
            worksheet.row_dimensions[row_idx].height = 20
            status_cell = worksheet.cell(row=row_idx, column=df.columns.get_loc('Status') + 1)
            amount_cell = worksheet.cell(row=row_idx, column=df.columns.get_loc('Amount (Rs.)') + 1)
            
            amount_cell.number_format = '"Rs. "#,##0.00'
            
            # Color code status
            if status_cell.value == 'PAID':
                status_cell.font = Font(bold=True, color='10B981')
            elif status_cell.value == 'LATE':
                status_cell.font = Font(bold=True, color='F59E0B')
            else:
                status_cell.font = Font(bold=True, color='EF4444')
                
    output.seek(0)
    return output


def export_members_excel(members) -> io.BytesIO:
    """
    Exports full gym management results: all members, active plans,
    subscription validity, financial lifetime value, and churn risk metrics.
    """
    rows = []
    for m in members:
        u = m.user
        plan = m.plan
        pred = m.latest_prediction
        
        # Calculate payment metrics
        paid_payments = [p for p in m.payments if p.status == 'paid']
        total_paid = sum(p.amount for p in paid_payments)
        attendance_count = m.attendance.count()
        
        rows.append({
            'Member ID': f'GRM-{m.id:04d}',
            'Full Name': u.name if u else '',
            'Email Address': u.email if u else '',
            'Phone Number': m.phone or '',
            'Membership Plan': plan.name if plan else 'None',
            'Plan Price (Rs.)': float(plan.price) if plan else 0.0,
            'Duration (Days)': plan.duration_days if plan else 0,
            'Join Date': m.join_date.strftime('%Y-%m-%d') if m.join_date else '',
            'Renewal / Expiry Date': m.renewal_date.strftime('%Y-%m-%d') if m.renewal_date else '',
            'Days Remaining': m.days_remaining,
            'Member Status': m.status.upper(),
            'AI Churn Risk': pred.risk_level.upper() if pred else 'UNRATED',
            'Churn Probability': f"{pred.churn_probability:.1%}" if pred else 'N/A',
            'Top Churn Reason': pred.top_reason if pred else '',
            'Total Visits': attendance_count,
            'Total Paid (Rs.)': float(total_paid),
            'Successful Payments': len(paid_payments),
        })
        
    df = pd.DataFrame(rows)
    
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='All Members Records', index=False)
        worksheet = writer.sheets['All Members Records']
        
        header_fill = PatternFill(start_color='1E3A8A', end_color='1E3A8A', fill_type='solid') # Deep blue
        header_font = Font(name='Calibri', size=11, bold=True, color='FFFFFF')
        
        for col_num, col_name in enumerate(df.columns, 1):
            cell = worksheet.cell(row=1, column=col_num)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center', vertical='center')
            
            max_len = max(df[col_name].astype(str).map(len).max() if not df.empty else 0, len(col_name)) + 4
            col_letter = get_column_letter(col_num)
            worksheet.column_dimensions[col_letter].width = max(max_len, 14)
            
        for row_idx in range(2, len(df) + 2):
            worksheet.row_dimensions[row_idx].height = 20
            risk_cell = worksheet.cell(row=row_idx, column=df.columns.get_loc('AI Churn Risk') + 1)
            price_cell = worksheet.cell(row=row_idx, column=df.columns.get_loc('Plan Price (Rs.)') + 1)
            total_cell = worksheet.cell(row=row_idx, column=df.columns.get_loc('Total Paid (Rs.)') + 1)
            
            price_cell.number_format = '"Rs. "#,##0.00'
            total_cell.number_format = '"Rs. "#,##0.00'
            
            if risk_cell.value == 'HIGH':
                risk_cell.font = Font(bold=True, color='EF4444')
            elif risk_cell.value == 'MEDIUM':
                risk_cell.font = Font(bold=True, color='F59E0B')
            elif risk_cell.value == 'LOW':
                risk_cell.font = Font(bold=True, color='10B981')
                
    output.seek(0)
    return output
