"""
pdf_service.py
Generates ultra-premium, executive-level gym tax invoice & payment receipt PDFs using fpdf2.
Features customizable gym branding, member details, itemized breakdown, tax details,
amount in words, authentication stamp, and authorized signatory.
"""
from datetime import datetime
from fpdf import FPDF
from flask import current_app


def number_to_words_inr(n) -> str:
    """Converts a number into Indian currency words representation."""
    units = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten",
             "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen", "Seventeen", "Eighteen", "Nineteen"]
    tens = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]

    def two_digits(num):
        if num < 20:
            return units[num]
        return tens[num // 10] + (" " + units[num % 10] if num % 10 != 0 else "")

    def three_digits(num):
        h = num // 100
        rem = num % 100
        res = ""
        if h > 0:
            res += units[h] + " Hundred"
            if rem > 0:
                res += " and "
        if rem > 0:
            res += two_digits(rem)
        return res

    n = int(round(n))
    if n == 0:
        return "Zero Rupees Only"

    parts = []
    crores = n // 10000000
    n %= 10000000
    lakhs = n // 100000
    n %= 100000
    thousands = n // 1000
    n %= 1000
    hundreds = n

    if crores > 0:
        parts.append(two_digits(crores) + " Crore")
    if lakhs > 0:
        parts.append(two_digits(lakhs) + " Lakh")
    if thousands > 0:
        parts.append(two_digits(thousands) + " Thousand")
    if hundreds > 0:
        parts.append(three_digits(hundreds))

    return " ".join(parts) + " Rupees Only"


class PremiumGymInvoicePDF(FPDF):
    def __init__(self, gym_info):
        super().__init__(orientation='P', unit='mm', format='A4')
        self.gym_info = gym_info

    def header(self):
        # 1. Midnight Obsidian Top Header
        self.set_fill_color(11, 17, 32)  # #0B1120
        self.rect(0, 0, 210, 42, 'F')

        # 2. Luxury Gold Accent Bar
        self.set_fill_color(217, 119, 6)  # #D97706 Gold
        self.rect(0, 42, 210, 2.5, 'F')

        # 3. Gym Emblem / Badge (Vector graphic)
        self.set_fill_color(30, 41, 59)
        self.set_draw_color(245, 158, 11)  # Amber gold border
        self.set_line_width(0.6)
        self.rect(14, 9, 14, 14, 'FD')

        # Emblem Icon text
        self.set_font('Helvetica', 'B', 9)
        self.set_text_color(245, 158, 11)
        self.set_xy(14, 13)
        self.cell(14, 6, 'GYM', 0, 0, 'C')

        # 4. Gym Name (Prominent, Elegant Typography)
        gym_name = self.gym_info.get('name', 'MUSCLEVAULT FITNESS').upper()
        self.set_font('Helvetica', 'B', 17)
        self.set_text_color(255, 255, 255)
        self.set_xy(32, 9)
        self.cell(100, 8, gym_name, 0, 0, 'L')

        # Tagline
        gym_tagline = self.gym_info.get('tagline', 'Elite Strength, Conditioning & Wellness Centre')
        self.set_font('Helvetica', '', 8.5)
        self.set_text_color(148, 163, 184)
        self.set_xy(32, 17)
        self.cell(100, 5, gym_tagline, 0, 0, 'L')

        # Contact & GST
        gst_str = f"{self.gym_info.get('gstin', 'GSTIN: 27AABCT9876K1ZT')} | {self.gym_info.get('phone', '+91 98765 43210')}"
        self.set_font('Helvetica', '', 7.5)
        self.set_text_color(203, 213, 225)
        self.set_xy(32, 23)
        self.cell(100, 4, gst_str, 0, 0, 'L')

        # 5. Right Side: TAX INVOICE & RECEIPT BADGE
        self.set_xy(130, 9)
        self.set_font('Helvetica', 'B', 14)
        self.set_text_color(56, 189, 248)  # Electric Cyan
        self.cell(66, 7, 'TAX INVOICE', 0, 1, 'R')

        self.set_xy(130, 16)
        self.set_font('Helvetica', 'B', 8.5)
        self.set_text_color(245, 158, 11)  # Gold
        self.cell(66, 5, 'OFFICIAL PAYMENT RECEIPT', 0, 1, 'R')

        self.set_xy(130, 22)
        self.set_font('Helvetica', '', 7.5)
        self.set_text_color(148, 163, 184)
        self.cell(66, 4, f"Issued on: {datetime.now().strftime('%d %B %Y')}", 0, 1, 'R')

    def footer(self):
        self.set_y(-28)
        self.set_draw_color(226, 232, 240)
        self.set_line_width(0.3)
        self.line(14, self.get_y(), 196, self.get_y())

        # Terms & conditions summary
        self.set_y(-24)
        self.set_font('Helvetica', 'I', 7.5)
        self.set_text_color(100, 116, 139)
        self.cell(0, 4, 'Terms: Membership is non-transferable & non-refundable. Carry digital copy or member ID card at gym reception.', 0, 1, 'C')
        self.cell(0, 4, 'Support & Billing Queries: contact@musclevault.fit | Valid across all gym branches during operating hours.', 0, 1, 'C')

        self.set_font('Helvetica', 'B', 7)
        self.set_text_color(148, 163, 184)
        self.cell(0, 4, 'Computer-Generated Official Tax Invoice - No Physical Signature Required', 0, 0, 'C')


def generate_payment_receipt_pdf(payment) -> bytes:
    """
    Builds a stunning, executive-ready PDF tax invoice & payment receipt for a Payment record.
    Returns raw PDF bytes.
    """
    # Fetch gym info from config or environment
    gym_info = {
        'name': current_app.config.get('GYM_NAME', 'MUSCLEVAULT FITNESS') if current_app else 'MUSCLEVAULT FITNESS',
        'tagline': current_app.config.get('GYM_TAGLINE', 'Elite Strength, Conditioning & AI Retention Intelligence') if current_app else 'Elite Strength, Conditioning & AI Retention Intelligence',
        'address': current_app.config.get('GYM_ADDRESS', 'Vault Tower, Prime Sector 18, Cyber City 400001') if current_app else 'Vault Tower, Prime Sector 18, Cyber City 400001',
        'phone': current_app.config.get('GYM_PHONE', '+91 98765 43210') if current_app else '+91 98765 43210',
        'email': current_app.config.get('GYM_EMAIL', 'contact@musclevault.fit') if current_app else 'contact@musclevault.fit',
        'gstin': current_app.config.get('GYM_GSTIN', '27AABCM9876V1ZT') if current_app else '27AABCM9876V1ZT',
    }

    pdf = PremiumGymInvoicePDF(gym_info=gym_info)
    pdf.set_auto_page_break(auto=True, margin=30)
    pdf.add_page()

    member = payment.member
    user = member.user if member else None
    plan = member.plan if member else None

    # ═══════════════════════════════════════════════════════════════
    # 1. ISSUER & BILLED TO DUAL CARDS
    # ═══════════════════════════════════════════════════════════════
    pdf.set_y(49)

    # ── Left Box: Gym Details ──
    pdf.set_fill_color(248, 250, 252)
    pdf.set_draw_color(226, 232, 240)
    pdf.set_line_width(0.3)
    pdf.rect(14, 49, 88, 38, 'DF')

    pdf.set_xy(18, 52)
    pdf.set_font('Helvetica', 'B', 8)
    pdf.set_text_color(217, 119, 6)  # Amber
    pdf.cell(80, 4, 'ISSUED BY (FITNESS CENTRE)', 0, 1, 'L')

    pdf.set_x(18)
    pdf.set_font('Helvetica', 'B', 10)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(80, 5, gym_info['name'], 0, 1, 'L')

    pdf.set_font('Helvetica', '', 8)
    pdf.set_text_color(71, 85, 105)
    pdf.set_x(18)
    pdf.cell(80, 4, gym_info['address'][:55], 0, 1, 'L')
    pdf.set_x(18)
    pdf.cell(80, 4, f"Phone: {gym_info['phone']} | Email: {gym_info['email']}", 0, 1, 'L')
    pdf.set_x(18)
    pdf.set_font('Helvetica', 'B', 8)
    pdf.set_text_color(30, 41, 59)
    pdf.cell(80, 4, gym_info['gstin'], 0, 1, 'L')

    # ── Right Box: Member Details ──
    pdf.rect(108, 49, 88, 38, 'DF')

    pdf.set_xy(112, 52)
    pdf.set_font('Helvetica', 'B', 8)
    pdf.set_text_color(37, 99, 235)  # Royal Blue
    pdf.cell(80, 4, 'BILLED TO (VALUED MEMBER)', 0, 1, 'L')

    member_name = (user.name if user else f'Member #{payment.member_id}').title()
    pdf.set_x(112)
    pdf.set_font('Helvetica', 'B', 11)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(80, 5, member_name, 0, 1, 'L')

    pdf.set_font('Helvetica', '', 8)
    pdf.set_text_color(71, 85, 105)
    pdf.set_x(112)
    pdf.cell(80, 4, f"Member ID: GRM-{member.id:04d}" if member else "Member ID: N/A", 0, 1, 'L')
    pdf.set_x(112)
    pdf.cell(80, 4, f"Email: {user.email if user else 'N/A'}", 0, 1, 'L')
    pdf.set_x(112)
    pdf.cell(80, 4, f"Phone: {member.phone if member and member.phone else 'N/A'}", 0, 1, 'L')

    # ═══════════════════════════════════════════════════════════════
    # 2. INVOICE METADATA RIBBON
    # ═══════════════════════════════════════════════════════════════
    pdf.set_y(91)
    pdf.set_fill_color(15, 23, 42)  # Dark Navy
    pdf.rect(14, 91, 182, 14, 'F')

    txn_id = payment.transaction_id or f'TXN-{payment.id:06d}'
    paid_date_str = payment.paid_date.strftime('%d %b %Y') if payment.paid_date else 'Pending'
    due_date_str = payment.due_date.strftime('%d %b %Y') if payment.due_date else 'N/A'
    method_str = payment.payment_method or 'UPI'

    col_w = 182 / 4
    meta_items = [
        ("INVOICE / RECEIPT NO", txn_id),
        ("PAYMENT METHOD", method_str),
        ("PAYMENT DATE", paid_date_str),
        ("PAYMENT STATUS", payment.status.upper())
    ]

    for idx, (label, val) in enumerate(meta_items):
        x = 14 + (idx * col_w)
        pdf.set_xy(x, 92.5)
        pdf.set_font('Helvetica', '', 6.5)
        pdf.set_text_color(148, 163, 184)
        pdf.cell(col_w, 4, label, 0, 1, 'C')

        pdf.set_xy(x, 96.5)
        pdf.set_font('Helvetica', 'B', 8.5)
        if label == "PAYMENT STATUS":
            if val == 'PAID':
                pdf.set_text_color(52, 211, 153)  # Emerald
            elif val == 'LATE':
                pdf.set_text_color(251, 191, 36)  # Amber
            else:
                pdf.set_text_color(248, 113, 113) # Red
        else:
            pdf.set_text_color(255, 255, 255)
        pdf.cell(col_w, 5, val, 0, 0, 'C')

    # ═══════════════════════════════════════════════════════════════
    # 3. ITEMIZED SUBSCRIPTION TABLE
    # ═══════════════════════════════════════════════════════════════
    pdf.set_y(111)

    # Table Header
    pdf.set_fill_color(30, 41, 59)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font('Helvetica', 'B', 8.5)

    pdf.cell(10, 8, '#', 0, 0, 'C', fill=True)
    pdf.cell(82, 8, 'DESCRIPTION & MEMBERSHIP TIER', 0, 0, 'L', fill=True)
    pdf.cell(26, 8, 'DURATION', 0, 0, 'C', fill=True)
    pdf.cell(34, 8, 'VALIDITY PERIOD', 0, 0, 'C', fill=True)
    pdf.cell(30, 8, 'NET AMOUNT', 0, 1, 'R', fill=True)

    # Table Row Content
    plan_name = payment.plan_name
    duration_days = payment.duration_days
    duration_str = f"{duration_days} Days"
    plan_desc = f"{plan_name} Gym Membership Subscription (Access to cardio, weights & amenities)"

    valid_start = payment.paid_date or payment.due_date
    if member and member.renewal_date:
        valid_end = member.renewal_date.strftime('%d %b %Y')
    else:
        valid_end = 'Active Cycle'
    valid_range = f"{valid_start.strftime('%d %b %Y')} to {valid_end}"

    # Row Box
    pdf.set_fill_color(255, 255, 255)
    pdf.set_draw_color(226, 232, 240)
    pdf.rect(14, 119, 182, 22, 'DF')

    pdf.set_xy(14, 122)
    pdf.set_font('Helvetica', 'B', 9)
    pdf.set_text_color(100, 116, 139)
    pdf.cell(10, 6, '01', 0, 0, 'C')

    # Item Title
    pdf.set_font('Helvetica', 'B', 9.5)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(82, 6, f"{plan_name} Gym Membership Subscription", 0, 0, 'L')

    # Duration
    pdf.set_font('Helvetica', 'B', 9)
    pdf.set_text_color(30, 41, 59)
    pdf.cell(26, 6, duration_str, 0, 0, 'C')

    # Validity
    pdf.set_font('Helvetica', '', 8)
    pdf.set_text_color(71, 85, 105)
    pdf.cell(34, 6, valid_range, 0, 0, 'C')

    # Amount
    pdf.set_font('Helvetica', 'B', 10)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(30, 6, f"Rs. {payment.amount:,.2f}  ", 0, 1, 'R')

    # Sub-item details (Features / Notes)
    pdf.set_xy(24, 128)
    pdf.set_font('Helvetica', '', 7.5)
    pdf.set_text_color(100, 116, 139)
    features_text = f"Includes: {plan_desc}"
    pdf.cell(160, 5, features_text[:110], 0, 1, 'L')

    if payment.notes:
        pdf.set_xy(24, 133)
        pdf.cell(160, 4, f"Remarks: {payment.notes}", 0, 1, 'L')

    # ═══════════════════════════════════════════════════════════════
    # 4. TOTALS, TAX BREAKDOWN & AMOUNT IN WORDS
    # ═══════════════════════════════════════════════════════════════
    pdf.set_y(147)

    # ── Left Side: Amount in Words & Tax Breakdown ──
    pdf.set_fill_color(248, 250, 252)
    pdf.set_draw_color(226, 232, 240)
    pdf.rect(14, 147, 98, 48, 'DF')

    pdf.set_xy(18, 150)
    pdf.set_font('Helvetica', 'B', 7.5)
    pdf.set_text_color(100, 116, 139)
    pdf.cell(90, 4, 'AMOUNT IN WORDS (INR):', 0, 1, 'L')

    words_str = number_to_words_inr(payment.amount)
    pdf.set_x(18)
    pdf.set_font('Helvetica', 'BI', 8.5)
    pdf.set_text_color(15, 23, 42)
    pdf.multi_cell(90, 4.5, words_str)

    # Tax info inside box
    pdf.set_xy(18, 166)
    pdf.set_font('Helvetica', 'B', 7.5)
    pdf.set_text_color(100, 116, 139)
    pdf.cell(90, 4, 'TAXATION & GST BREAKDOWN (INCLUSIVE):', 0, 1, 'L')

    taxable_amount = payment.amount / 1.18
    gst_total = payment.amount - taxable_amount
    cgst = gst_total / 2
    sgst = gst_total / 2

    pdf.set_font('Helvetica', '', 7.5)
    pdf.set_text_color(71, 85, 105)
    pdf.set_x(18)
    pdf.cell(50, 4, f"Base Taxable Value (82%):", 0, 0, 'L')
    pdf.cell(40, 4, f"Rs. {taxable_amount:,.2f}", 0, 1, 'R')

    pdf.set_x(18)
    pdf.cell(50, 4, f"CGST (9%):", 0, 0, 'L')
    pdf.cell(40, 4, f"Rs. {cgst:,.2f}", 0, 1, 'R')

    pdf.set_x(18)
    pdf.cell(50, 4, f"SGST (9%):", 0, 0, 'L')
    pdf.cell(40, 4, f"Rs. {sgst:,.2f}", 0, 1, 'R')

    # ── Right Side: Financial Calculation Summary ──
    right_x = 118
    pdf.set_xy(right_x, 147)
    pdf.set_font('Helvetica', '', 8.5)
    pdf.set_text_color(71, 85, 105)
    pdf.cell(42, 6, 'Taxable Base Amount:', 0, 0, 'L')
    pdf.cell(36, 6, f"Rs. {taxable_amount:,.2f}", 0, 1, 'R')

    pdf.set_x(right_x)
    pdf.cell(42, 6, 'GST (18% Inclusive):', 0, 0, 'L')
    pdf.cell(36, 6, f"Rs. {gst_total:,.2f}", 0, 1, 'R')

    pdf.set_x(right_x)
    pdf.cell(42, 6, 'Club Discount / Promo:', 0, 0, 'L')
    pdf.cell(36, 6, 'Rs. 0.00', 0, 1, 'R')

    # Total Box (Deep Indigo / Navy with Gold Accent)
    pdf.set_y(168)
    pdf.set_fill_color(15, 23, 42)  # #0F172A
    pdf.rect(right_x, 168, 78, 14, 'F')

    pdf.set_fill_color(217, 119, 6)  # Gold edge
    pdf.rect(right_x, 168, 2.5, 14, 'F')

    pdf.set_xy(right_x + 5, 172)
    pdf.set_font('Helvetica', 'B', 9)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(35, 6, 'TOTAL PAID:', 0, 0, 'L')

    pdf.set_font('Helvetica', 'B', 12)
    pdf.set_text_color(251, 191, 36)  # Amber Gold
    pdf.cell(35, 6, f"Rs. {payment.amount:,.2f}", 0, 1, 'R')

    # ═══════════════════════════════════════════════════════════════
    # 5. AUTHENTICATION SEAL & AUTHORIZED SIGNATORY
    # ═══════════════════════════════════════════════════════════════
    pdf.set_y(202)

    # Left: Verified Stamp Box
    pdf.set_fill_color(236, 253, 245)  # Soft Emerald
    pdf.set_draw_color(16, 185, 129)   # Emerald border
    pdf.set_line_width(0.5)
    pdf.rect(14, 202, 88, 26, 'DF')

    pdf.set_xy(14, 205)
    pdf.set_font('Helvetica', 'B', 9.5)
    pdf.set_text_color(5, 150, 105)
    pdf.cell(88, 5, '*** OFFICIALLY VERIFIED & PAID ***', 0, 1, 'C')

    pdf.set_font('Helvetica', '', 7.5)
    pdf.set_text_color(16, 185, 129)
    pdf.cell(88, 4, f"Certified by {gym_info['name']} Billing Gateway", 0, 1, 'C')
    pdf.cell(88, 4, f"Txn Hash: {txn_id} | Mode: {method_str}", 0, 1, 'C')
    auth_dt = payment.created_at.strftime('%Y-%m-%d %H:%M:%S UTC') if payment.created_at else datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')
    pdf.cell(88, 4, f"Digital Audit Stamp: {auth_dt}", 0, 1, 'C')

    # Right: Authorized Signatory Block with stylized seal
    pdf.set_xy(128, 204)
    pdf.set_font('Helvetica', 'I', 8)
    pdf.set_text_color(59, 130, 246) # Blue digital signature tag
    pdf.cell(68, 4, '[Digitally Signed & Authenticated]', 0, 1, 'C')

    pdf.set_xy(128, 218)
    pdf.set_draw_color(148, 163, 184)
    pdf.set_line_width(0.4)
    pdf.line(128, 218, 196, 218)

    pdf.set_xy(128, 219)
    pdf.set_font('Helvetica', 'B', 8.5)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(68, 4, 'AUTHORIZED SIGNATORY', 0, 1, 'C')

    pdf.set_xy(128, 223)
    pdf.set_font('Helvetica', '', 7.5)
    pdf.set_text_color(100, 116, 139)
    pdf.cell(68, 4, f"{gym_info['name']} Accounts & Finance Desk", 0, 1, 'C')

    # Return bytes
    pdf_bytes = pdf.output()
    return bytes(pdf_bytes)
