"""
pdf_diet_service.py
Generates an executive, branded PDF Day Diet Chart for gym members
using FPDF with MuscleVault branding, member vitals, and structured meals.
"""
from datetime import datetime
from flask import current_app
from fpdf import FPDF


class PremiumGymDietPDF(FPDF):
    def __init__(self, gym_info):
        super().__init__(orientation='P', unit='mm', format='A4')
        self.gym_info = gym_info

    def header(self):
        # 1. Midnight Header
        self.set_fill_color(11, 17, 32)
        self.rect(0, 0, 210, 38, 'F')

        # 2. Emerald Accent Bar
        self.set_fill_color(16, 185, 129)  # Emerald
        self.rect(0, 38, 210, 2, 'F')

        # 3. Gym Emblem / Badge
        self.set_fill_color(30, 41, 59)
        self.set_draw_color(16, 185, 129)
        self.set_line_width(0.5)
        self.rect(14, 8, 13, 13, 'FD')

        self.set_font('Helvetica', 'B', 8.5)
        self.set_text_color(16, 185, 129)
        self.set_xy(14, 12)
        self.cell(13, 5, 'DIET', 0, 0, 'C')

        # 4. Gym Name & Tagline
        gym_name = self.gym_info.get('name', 'MUSCLEVAULT FITNESS').upper()
        self.set_font('Helvetica', 'B', 15)
        self.set_text_color(255, 255, 255)
        self.set_xy(30, 8)
        self.cell(110, 7, gym_name, 0, 0, 'L')

        self.set_font('Helvetica', '', 8)
        self.set_text_color(148, 163, 184)
        self.set_xy(30, 15)
        self.cell(110, 4, 'Elite Sports Nutrition & Athletic Dietetics Protocol', 0, 0, 'L')

        gst_str = f"{self.gym_info.get('address', 'Vault Tower, Prime Sector 18, Cyber City 400001')} | {self.gym_info.get('phone', '+91 98765 43210')}"
        self.set_xy(30, 19)
        self.set_font('Helvetica', '', 7)
        self.cell(110, 4, gst_str[:70], 0, 0, 'L')

        # 5. Right Banner
        self.set_xy(130, 8)
        self.set_font('Helvetica', 'B', 12)
        self.set_text_color(255, 107, 0)
        self.cell(66, 6, 'CUSTOM DAY DIET CHART', 0, 1, 'R')

        self.set_xy(130, 14)
        self.set_font('Helvetica', 'B', 8)
        self.set_text_color(255, 160, 64)
        self.cell(66, 5, 'AI-POWERED NUTRITION TARGETS', 0, 1, 'R')

        self.set_xy(130, 19)
        self.set_font('Helvetica', '', 7)
        self.set_text_color(148, 163, 184)
        self.cell(66, 4, f"Prescribed: {datetime.now().strftime('%d %B %Y')}", 0, 1, 'R')

    def footer(self):
        self.set_y(-14)
        self.set_font('Helvetica', '', 7)
        self.set_text_color(148, 163, 184)
        self.cell(0, 4, 'This dietary protocol is scientifically calculated by MuscleVault AI Nutrition System. Consult our in-house nutritionists for medical allergies.', 0, 1, 'C')
        self.set_font('Helvetica', 'I', 6.5)
        self.cell(0, 3, f'Page {self.page_no()} | MUSCLEVAULT FITNESS · Official Member Document', 0, 0, 'C')


def generate_diet_plan_pdf(diet_plan) -> bytes:
    """
    Renders a 2-page or 1-page comprehensive PDF Diet Plan document.
    """
    gym_info = {
        'name': current_app.config.get('GYM_NAME', 'MUSCLEVAULT FITNESS') if current_app else 'MUSCLEVAULT FITNESS',
        'address': current_app.config.get('GYM_ADDRESS', 'Vault Tower, Prime Sector 18, Cyber City 400001') if current_app else 'Vault Tower, Prime Sector 18, Cyber City 400001',
        'phone': current_app.config.get('GYM_PHONE', '+91 98765 43210') if current_app else '+91 98765 43210',
        'email': current_app.config.get('GYM_EMAIL', 'contact@musclevault.fit') if current_app else 'contact@musclevault.fit',
    }

    pdf = PremiumGymDietPDF(gym_info=gym_info)
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_page()

    member = diet_plan.member
    user = member.user if member else None

    # ═══════════════════════════════════════════════════════════════
    # 1. MEMBER PROFILE & SCIENTIFIC TARGETS RIBBON
    # ═══════════════════════════════════════════════════════════════
    pdf.set_y(44)

    # Left Box: Member Vitals
    pdf.set_fill_color(248, 250, 252)
    pdf.set_draw_color(226, 232, 240)
    pdf.set_line_width(0.3)
    pdf.rect(14, 44, 88, 30, 'DF')

    pdf.set_xy(18, 46)
    pdf.set_font('Helvetica', 'B', 7.5)
    pdf.set_text_color(16, 185, 129)  # Emerald
    pdf.cell(80, 4, 'ATHLETE / MEMBER PROFILE', 0, 1, 'L')

    member_name = (user.name if user else f'Member #{diet_plan.member_id}').title()
    pdf.set_x(18)
    pdf.set_font('Helvetica', 'B', 10)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(80, 5, member_name, 0, 1, 'L')

    pdf.set_x(18)
    pdf.set_font('Helvetica', '', 7.5)
    pdf.set_text_color(71, 85, 105)
    goal_label = diet_plan.goal.replace('_', ' ').title()
    pref_label = diet_plan.diet_preference.replace('_', ' ').title()
    pdf.cell(80, 4, f"Goal: {goal_label} | Diet: {pref_label}", 0, 1, 'L')

    pdf.set_x(18)
    h_cm = diet_plan.height_cm or 172.0
    total_in = h_cm / 2.54
    f_val = int(total_in // 12)
    i_val = int(round(total_in % 12))
    if i_val >= 12:
        f_val += 1
        i_val = 0
    bmi_str = f"BMI: {diet_plan.bmi:g}" if getattr(diet_plan, 'bmi', None) else "BMI: --"
    pdf.cell(80, 4, f"Weight: {diet_plan.weight_kg:g} kg | Height: {f_val}ft {i_val}in ({h_cm:g} cm) | {bmi_str}", 0, 1, 'L')

    # Right Box: Daily Macro Targets
    pdf.rect(108, 44, 88, 30, 'DF')

    pdf.set_xy(112, 46)
    pdf.set_font('Helvetica', 'B', 7.5)
    pdf.set_text_color(37, 99, 235)  # Royal Blue
    pdf.cell(80, 4, 'DAILY NUTRITION TARGETS', 0, 1, 'L')

    # 4 Macro mini-cards
    macro_items = [
        ("CALORIES", f"{diet_plan.target_calories:,.0f} kcal", "#1E293B"),
        ("PROTEIN", f"{diet_plan.protein_g:,.0f}g", "#2563EB"),
        ("CARBS", f"{diet_plan.carbs_g:,.0f}g", "#D97706"),
        ("FATS", f"{diet_plan.fats_g:,.0f}g", "#059669")
    ]

    for i, (m_lbl, m_val, m_col) in enumerate(macro_items):
        mx = 112 + (i % 2) * 42
        my = 51 + (i // 2) * 10
        pdf.set_xy(mx, my)
        pdf.set_font('Helvetica', 'B', 6.5)
        pdf.set_text_color(100, 116, 139)
        pdf.cell(40, 3, m_lbl, 0, 1, 'L')

        pdf.set_xy(mx, my + 3)
        pdf.set_font('Helvetica', 'B', 9)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(40, 5, m_val, 0, 0, 'L')

    # ═══════════════════════════════════════════════════════════════
    # 2. CHRONOLOGICAL DAY MEAL SCHEDULE
    # ═══════════════════════════════════════════════════════════════
    has_allergies = bool(diet_plan.allergies or diet_plan.allergy_symptoms)
    if has_allergies:
        pdf.set_y(76)
        pdf.set_fill_color(240, 253, 250)
        pdf.set_draw_color(16, 185, 129)
        pdf.set_line_width(0.3)
        pdf.rect(14, 76, 182, 7, 'DF')
        pdf.set_xy(18, 77.5)
        pdf.set_font('Helvetica', 'B', 7)
        pdf.set_text_color(13, 148, 136)
        alg_text = f"ALLERGY-SAFE PROTOCOL: {diet_plan.allergies.replace(',', ', ').title() if diet_plan.allergies else 'Custom Adapted'}"
        if diet_plan.allergy_symptoms:
            alg_text += f" | Symptoms Noted: {diet_plan.allergy_symptoms[:60]}"
        pdf.cell(174, 4, alg_text[:110], 0, 1, 'L')
        pdf.set_y(85)
        y_pos = 92
    else:
        pdf.set_y(78)
        y_pos = 85

    pdf.set_fill_color(15, 23, 42)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font('Helvetica', 'B', 8)

    # Header Row
    pdf.cell(24, 7, 'TIME', 0, 0, 'C', fill=True)
    pdf.cell(90, 7, 'MEAL & RECOMMENDED FOOD ITEMS', 0, 0, 'L', fill=True)
    pdf.cell(42, 7, 'NUTRITIONAL PURPOSE', 0, 0, 'L', fill=True)
    pdf.cell(26, 7, 'CALORIES', 0, 1, 'R', fill=True)

    # Parse meal plan
    meals = diet_plan.get_meal_plan()
    pdf.set_font('Helvetica', '', 7.5)

    for idx, meal in enumerate(meals):
        # Check for page boundary
        if y_pos > 250:
            pdf.add_page()
            y_pos = 46

        time_str = meal.get('time', '')
        title = meal.get('title', '')
        items = meal.get('items', [])
        notes = meal.get('notes', '')
        cals = meal.get('cals', 0)
        p = meal.get('p', 0)
        c = meal.get('c', 0)
        f = meal.get('f', 0)

        # Height depends on item count
        item_h = max(len(items) * 3.8 + 8, 16)

        # Alternating background
        bg_col = 255 if idx % 2 == 0 else 248
        pdf.set_fill_color(bg_col, bg_col, bg_col)
        pdf.set_draw_color(226, 232, 240)
        pdf.rect(14, y_pos, 182, item_h, 'DF')

        # Time
        pdf.set_xy(14, y_pos + 2)
        pdf.set_font('Helvetica', 'B', 7.5)
        pdf.set_text_color(16, 185, 129)
        pdf.cell(24, 4, time_str, 0, 0, 'C')

        pdf.set_xy(14, y_pos + 6)
        pdf.set_font('Helvetica', '', 6)
        pdf.set_text_color(100, 116, 139)
        pdf.cell(24, 3, meal.get('category', ''), 0, 0, 'C')

        # Meal Title & Items
        pdf.set_xy(40, y_pos + 2)
        pdf.set_font('Helvetica', 'B', 8)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(90, 4, title, 0, 1, 'L')

        pdf.set_font('Helvetica', '', 7)
        pdf.set_text_color(51, 65, 85)
        for it in items:
            pdf.set_x(40)
            pdf.cell(90, 3.6, f"- {it[:58]}", 0, 1, 'L')

        # Purpose & Notes
        pdf.set_xy(132, y_pos + 2)
        pdf.set_font('Helvetica', 'I', 6.8)
        pdf.set_text_color(71, 85, 105)
        pdf.multi_cell(40, 3.3, notes[:90], 0, 'L')

        # Calories & Macros
        pdf.set_xy(170, y_pos + 2)
        pdf.set_font('Helvetica', 'B', 8)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(24, 4, f"{cals} kcal", 0, 1, 'R')

        pdf.set_xy(170, y_pos + 6)
        pdf.set_font('Helvetica', '', 6.5)
        pdf.set_text_color(100, 116, 139)
        pdf.cell(24, 3, f"P:{p}g | C:{c}g", 0, 1, 'R')

        y_pos += item_h + 1.5

    # ═══════════════════════════════════════════════════════════════
    # 3. HYDRATION & SUPPLEMENT GUIDELINES FOOTER
    # ═══════════════════════════════════════════════════════════════
    if y_pos > 240:
        pdf.add_page()
        y_pos = 46

    pdf.set_y(y_pos + 2)
    pdf.set_fill_color(240, 253, 250)  # Light Mint
    pdf.set_draw_color(153, 246, 228)
    pdf.rect(14, y_pos + 2, 182, 16, 'DF')

    pdf.set_xy(18, y_pos + 4)
    pdf.set_font('Helvetica', 'B', 8)
    pdf.set_text_color(13, 148, 136)
    pdf.cell(100, 4, f"HYDRATION TARGET: {diet_plan.water_liters:g} Liters Per Day", 0, 1, 'L')

    pdf.set_xy(18, y_pos + 8)
    pdf.set_font('Helvetica', '', 7)
    pdf.set_text_color(15, 118, 110)
    pdf.cell(170, 4, 'Drink 500ml upon waking, sip 200ml every 45 mins during workouts, and stop large water intake 1 hour before sleep.', 0, 1, 'L')

    return bytes(pdf.output())
