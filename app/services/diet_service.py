"""
diet_service.py
AI Nutrition & Daily Meal Chart Prediction Engine
Calculates scientific BMR, TDEE, macro distributions, and generates
personalized 8-stage day diet charts based on member weight and fitness goals.
"""
from typing import Dict, Any, List


def calculate_nutrition_profile(
    weight_kg: float,
    height_cm: float,
    age: int,
    gender: str = 'male',
    activity_level: str = 'moderate',
    goal: str = 'weight_loss',
    diet_preference: str = 'veg',
    target_weight_kg: float = None,
    allergies: Any = None,
    allergy_notes: str = None
) -> Dict[str, Any]:
    """
    Computes BMI, BMR, TDEE, Target Calories, Macros (P/C/F),
    Hydration, and generates a structured Day Diet Schedule with intelligent
    allergy detection & symptom-based ingredient substitutions.
    """
    # 0. Process allergies and manual typed symptoms
    allergen_info = _process_allergies_and_symptoms(allergies, allergy_notes)

    # 1. BMI calculation
    height_m = max(height_cm / 100.0, 0.5)
    bmi = round(weight_kg / (height_m ** 2), 1)

    if bmi < 18.5:
        bmi_category = "Underweight"
        bmi_color = "#3b82f6"  # Blue
    elif 18.5 <= bmi <= 24.9:
        bmi_category = "Healthy / Normal"
        bmi_color = "#22c55e"  # Green
    elif 25.0 <= bmi <= 29.9:
        bmi_category = "Overweight"
        bmi_color = "#f59e0b"  # Amber
    else:
        bmi_category = "Obese"
        bmi_color = "#ef4444"  # Red

    # 2. BMR (Mifflin-St Jeor)
    if gender.lower() == 'female':
        bmr = round((10 * weight_kg) + (6.25 * height_cm) - (5 * age) - 161)
    else:
        bmr = round((10 * weight_kg) + (6.25 * height_cm) - (5 * age) + 5)

    # 3. TDEE based on activity level
    multipliers = {
        'sedentary': 1.2,
        'light': 1.375,
        'moderate': 1.55,
        'very_active': 1.725
    }
    act_mult = multipliers.get(activity_level.lower(), 1.55)
    tdee = round(bmr * act_mult)

    # 4. Target Calories based on Goal
    if goal == 'weight_loss':
        target_calories = round(tdee - 500)
        min_cals = 1200 if gender.lower() == 'female' else 1450
        target_calories = max(target_calories, min_cals)
        protein_factor = 2.1
    elif goal == 'muscle_gain':
        target_calories = round(tdee + 350)
        protein_factor = 2.2
    elif goal == 'endurance':
        target_calories = round(tdee + 200)
        protein_factor = 1.8
    else:  # maintenance
        target_calories = round(tdee)
        protein_factor = 1.7

    # 5. Macronutrient Distribution
    if diet_preference == 'keto':
        # Keto: 25% Protein, 70% Fat, 5% Carbs
        protein_g = round((target_calories * 0.25) / 4)
        fats_g = round((target_calories * 0.70) / 9)
        carbs_g = round((target_calories * 0.05) / 4)
    else:
        # Standard Athletic / Fitness split
        protein_g = round(weight_kg * protein_factor)
        # Cap protein calories to max 35% of total
        if (protein_g * 4) > (target_calories * 0.35):
            protein_g = round((target_calories * 0.32) / 4)

        # Fats: ~22-25% of calories
        fats_g = round((target_calories * 0.24) / 9)

        # Carbs: remainder
        carb_cals = target_calories - (protein_g * 4 + fats_g * 9)
        carbs_g = max(round(carb_cals / 4), 40)

    # Re-normalize total calories
    calc_total_cals = (protein_g * 4) + (carbs_g * 4) + (fats_g * 9)
    target_calories = round(calc_total_cals)

    # 6. Water intake in Liters
    water_liters = round((weight_kg * 0.035) + 0.5, 1)
    water_liters = max(water_liters, 2.5)

    # 7. Generate Day Meal Chart (with tailored allergy substitutions)
    meal_plan = _generate_day_meal_schedule(
        weight_kg=weight_kg,
        target_calories=target_calories,
        protein_g=protein_g,
        carbs_g=carbs_g,
        fats_g=fats_g,
        diet_preference=diet_preference,
        goal=goal,
        allergen_info=allergen_info
    )

    # 8. Supplements & Guidelines
    supplements = _get_recommended_supplements(goal, diet_preference, allergen_info=allergen_info)

    return {
        'weight_kg': weight_kg,
        'target_weight_kg': target_weight_kg,
        'height_cm': height_cm,
        'age': age,
        'gender': gender,
        'activity_level': activity_level,
        'goal': goal,
        'diet_preference': diet_preference,
        'allergies': allergen_info.get('raw_allergies_str', ''),
        'allergy_notes': allergen_info.get('allergy_notes', ''),
        'allergen_info': allergen_info,
        'bmi': bmi,
        'bmi_category': bmi_category,
        'bmi_color': bmi_color,
        'bmr': bmr,
        'tdee': tdee,
        'target_calories': target_calories,
        'protein_g': protein_g,
        'carbs_g': carbs_g,
        'fats_g': fats_g,
        'water_liters': water_liters,
        'meal_plan': meal_plan,
        'supplements': supplements
    }


def _generate_day_meal_schedule(
    weight_kg: float,
    target_calories: float,
    protein_g: float,
    carbs_g: float,
    fats_g: float,
    diet_preference: str,
    goal: str,
    allergen_info: Dict[str, Any] = None
) -> List[Dict[str, Any]]:
    """
    Creates an 8-stage chronological full-day diet chart with exact timings,
    portion sizes, calories, and macros per meal.
    """
    pref = diet_preference.lower()

    def m_cals(pct): return round(target_calories * pct)
    def m_p(pct): return round(protein_g * pct)
    def m_c(pct): return round(carbs_g * pct)
    def m_f(pct): return round(fats_g * pct)

    if pref == 'veg':
        meals = [
            {
                'time': '07:00 AM',
                'title': 'Morning Detox & Hydration',
                'category': 'Pre-Breakfast',
                'badge': 'Hydration',
                'cals': m_cals(0.04),
                'p': m_p(0.03),
                'c': m_c(0.04),
                'f': m_f(0.05),
                'items': [
                    '500ml Warm water with lemon juice & 1 tsp soaked chia seeds',
                    '5 Soaked almonds + 2 whole walnuts',
                    '1 cup Warm Green Tea / Herbal Infusion'
                ],
                'notes': 'Kickstarts metabolism and supports gut microbiome.'
            },
            {
                'time': '08:30 AM',
                'title': 'High-Protein Fuel Breakfast',
                'category': 'Breakfast',
                'badge': 'High Protein',
                'cals': m_cals(0.22),
                'p': m_p(0.24),
                'c': m_c(0.22),
                'f': m_f(0.20),
                'items': [
                    '100g Paneer Bhurji / Sauteed Tofu with bell peppers & tomatoes',
                    '2 Whole Wheat Multi-Grain Rotis (or 60g Rolled Oats with cinnamon)',
                    '1 cup Sprouted Moong Dal Chaat with lemon'
                ],
                'notes': 'Sustained energy and slow-digesting complex carbs.'
            },
            {
                'time': '11:30 AM',
                'title': 'Mid-Morning Vitality Snack',
                'category': 'Snack',
                'badge': 'Micro-Nutrients',
                'cals': m_cals(0.08),
                'p': m_p(0.06),
                'c': m_c(0.10),
                'f': m_f(0.08),
                'items': [
                    '1 Medium Green Apple or Papaya slices (150g)',
                    '1 tbsp Roasted Pumpkin & Sunflower seeds',
                    '1 glass Fresh Buttermilk (Chaas) with roasted jeera'
                ],
                'notes': 'Rich in antioxidants, digestive enzymes, and essential minerals.'
            },
            {
                'time': '01:30 PM',
                'title': 'Nutrient-Dense Power Lunch',
                'category': 'Lunch',
                'badge': 'Balanced Carb-Protein',
                'cals': m_cals(0.26),
                'p': m_p(0.25),
                'c': m_c(0.28),
                'f': m_f(0.22),
                'items': [
                    '1.5 cups Thick Cooked Yellow Dal / Rajma / Chana',
                    '1 cup Steamed Brown Rice or 2 Multigrain Rotis',
                    '100g Fresh Curd (Greek Yogurt) or Grilled Tofu',
                    'Big bowl of mixed Cucumber, Carrot & Beetroot salad'
                ],
                'notes': 'Complete amino acid profile from dal + grain pairing.'
            },
            {
                'time': '04:30 PM',
                'title': 'Pre-Workout Energy Booster',
                'category': 'Pre-Workout',
                'badge': 'Fast Glycogen',
                'cals': m_cals(0.10),
                'p': m_p(0.08),
                'c': m_c(0.14),
                'f': m_f(0.08),
                'items': [
                    '1 Ripe Banana with 1 tbsp Natural Peanut Butter',
                    '1 cup Black Coffee (No Sugar) / Espresso shot',
                    '200ml Coconut Water or electrolyte water'
                ],
                'notes': 'Take 30-45 mins before workout for endurance and power.'
            },
            {
                'time': '06:30 PM',
                'title': 'Post-Workout Anabolic Recovery',
                'category': 'Post-Workout',
                'badge': 'Muscle Repair',
                'cals': m_cals(0.12),
                'p': m_p(0.18),
                'c': m_c(0.08),
                'f': m_f(0.07),
                'items': [
                    '1 Scoop Whey Protein (or Plant Pea/Brown Rice Protein) in water',
                    '30g Roasted Soya Chunks or 50g Roasted Chana',
                    '500ml Electrolyte recovery water'
                ],
                'notes': 'Consumed within 45 minutes of training to trigger protein synthesis.'
            },
            {
                'time': '08:30 PM',
                'title': 'Lean Clean Dinner',
                'category': 'Dinner',
                'badge': 'Easy Digestion',
                'cals': m_cals(0.15),
                'p': m_p(0.14),
                'c': m_c(0.12),
                'f': m_f(0.18),
                'items': [
                    '100g Grilled Paneer Tikka / Herb Tofu with steamed broccoli & zucchini',
                    '1 cup Warm Moong Dal Khichdi or 1 Multigrain Phulka',
                    '1 bowl Clear Vegetable / Mushroom Soup'
                ],
                'notes': 'Low glycemic index to prevent overnight insulin spikes.'
            },
            {
                'time': '10:30 PM',
                'title': 'Bedtime Recovery Elixir',
                'category': 'Night Snack',
                'badge': 'Deep Sleep',
                'cals': m_cals(0.03),
                'p': m_p(0.02),
                'c': m_c(0.02),
                'f': m_f(0.02),
                'items': [
                    '1 cup Warm Turmeric Milk (Haldi Doodh) with pinch of black pepper',
                    'or 1 cup Chamomile Herbal Tea'
                ],
                'notes': 'Reduces muscle soreness and induces deep REM sleep.'
            }
        ]

    elif pref == 'non_veg':
        meals = [
            {
                'time': '07:00 AM',
                'title': 'Morning Detox & Hydration',
                'category': 'Pre-Breakfast',
                'badge': 'Hydration',
                'cals': m_cals(0.04),
                'p': m_p(0.03),
                'c': m_c(0.04),
                'f': m_f(0.05),
                'items': [
                    '500ml Warm lemon water with pink Himalayan salt',
                    '5 Soaked almonds + 2 walnuts',
                    '1 cup Black Coffee / Green Tea'
                ],
                'notes': 'Metabolic primer and hydration.'
            },
            {
                'time': '08:30 AM',
                'title': 'Champion High-Protein Breakfast',
                'category': 'Breakfast',
                'badge': 'Bioavailable Protein',
                'cals': m_cals(0.22),
                'p': m_p(0.26),
                'c': m_c(0.20),
                'f': m_f(0.20),
                'items': [
                    '3 Whole Eggs + 2 Egg Whites scrambled / boiled',
                    '2 Slices Toasted Multi-Grain / Sourdough Bread',
                    '1/2 Avocado or 1 tbsp butter/peanut butter',
                    '1 cup Sliced strawberries or berries'
                ],
                'notes': 'Complete amino acids with choline and essential fats.'
            },
            {
                'time': '11:30 AM',
                'title': 'Mid-Morning Clean Snack',
                'category': 'Snack',
                'badge': 'Micro-Nutrients',
                'cals': m_cals(0.08),
                'p': m_p(0.06),
                'c': m_c(0.10),
                'f': m_f(0.08),
                'items': [
                    '150g Low-fat Greek Yogurt with chia seeds',
                    '1 Whole Fruit (Apple / Pomegranate / Orange)'
                ],
                'notes': 'Gut microbiome reinforcement and sustained blood sugar.'
            },
            {
                'time': '01:30 PM',
                'title': 'Anabolic Power Lunch',
                'category': 'Lunch',
                'badge': 'Lean Mass Fuel',
                'cals': m_cals(0.26),
                'p': m_p(0.26),
                'c': m_c(0.28),
                'f': m_f(0.20),
                'items': [
                    '150g Grilled Chicken Breast / Fish Fillet (Seasoned with garlic & herbs)',
                    '1 cup Steamed Jasmine / Brown Rice or 1 Baked Sweet Potato',
                    '1 cup Steamed Green Beans, Broccoli & Bell Peppers',
                    'Fresh Garden Salad with Olive Oil drizzle'
                ],
                'notes': 'High protein lean fuel for nitrogen balance.'
            },
            {
                'time': '04:30 PM',
                'title': 'Pre-Workout Glycogen Primer',
                'category': 'Pre-Workout',
                'badge': 'Explosive Energy',
                'cals': m_cals(0.10),
                'p': m_p(0.06),
                'c': m_c(0.16),
                'f': m_f(0.07),
                'items': [
                    '1 Large Banana or 40g Instant Oats with berries',
                    '1 Shot Espresso / Double Black Coffee',
                    '1 glass Water with pinch of salt'
                ],
                'notes': 'Provides muscular endurance and mental sharpness.'
            },
            {
                'time': '06:30 PM',
                'title': 'Post-Workout Protein Influx',
                'category': 'Post-Workout',
                'badge': 'Anabolic Window',
                'cals': m_cals(0.12),
                'p': m_p(0.18),
                'c': m_c(0.08),
                'f': m_f(0.08),
                'items': [
                    '1 Scoop 100% Whey Protein Isolate in 300ml cold water',
                    '3 Hard-boiled Egg Whites',
                    '500ml Electrolyte hydration'
                ],
                'notes': 'Maximum leucine delivery for rapid muscle fiber repair.'
            },
            {
                'time': '08:30 PM',
                'title': 'Clean Recovery Dinner',
                'category': 'Dinner',
                'badge': 'Lean Protein',
                'cals': m_cals(0.15),
                'p': m_p(0.13),
                'c': m_c(0.10),
                'f': m_f(0.20),
                'items': [
                    '140g Steamed Salmon / Grilled Chicken Fillet',
                    'Large bowl of Mediterranean salad with feta and greens',
                    '1 cup Clear bone broth or vegetable soup'
                ],
                'notes': 'Rich in Omega-3 fatty acids for anti-inflammatory recovery.'
            },
            {
                'time': '10:30 PM',
                'title': 'Bedtime Muscle Preserver',
                'category': 'Night Snack',
                'badge': 'Sustained Amino Acids',
                'cals': m_cals(0.03),
                'p': m_p(0.02),
                'c': m_c(0.02),
                'f': m_f(0.02),
                'items': [
                    '1 cup Warm Skimmed Milk with cinnamon',
                    'or Chamomile Tea with lemon'
                ],
                'notes': 'Slow-digesting proteins prevent catabolism during sleep.'
            }
        ]

    elif pref == 'eggetarian':
        meals = [
            {
                'time': '07:00 AM',
                'title': 'Morning Detox & Hydration',
                'category': 'Pre-Breakfast',
                'badge': 'Hydration',
                'cals': m_cals(0.04),
                'p': m_p(0.03),
                'c': m_c(0.04),
                'f': m_f(0.05),
                'items': [
                    '500ml Warm water with lemon & chia seeds',
                    '5 Soaked almonds + 2 walnuts',
                    'Green Tea without sugar'
                ],
                'notes': 'Hydration and digestive stimulation.'
            },
            {
                'time': '08:30 AM',
                'title': 'Egg Power Breakfast',
                'category': 'Breakfast',
                'badge': 'High Protein',
                'cals': m_cals(0.22),
                'p': m_p(0.25),
                'c': m_c(0.20),
                'f': m_f(0.20),
                'items': [
                    '3 Whole Eggs Omelette with spinach, mushrooms & onions',
                    '2 Slices Brown / Multigrain Toast with light butter',
                    '1 Glass Fresh Pomegranate or Orange Juice'
                ],
                'notes': 'Rich in bio-available egg protein and iron.'
            },
            {
                'time': '11:30 AM',
                'title': 'Mid-Morning Snack',
                'category': 'Snack',
                'badge': 'Antioxidants',
                'cals': m_cals(0.08),
                'p': m_p(0.06),
                'c': m_c(0.10),
                'f': m_f(0.08),
                'items': [
                    '150g Curd / Greek Yogurt with berries',
                    '1 tbsp Mixed pumpkin & sunflower seeds'
                ],
                'notes': 'Probiotics and gut wellness.'
            },
            {
                'time': '01:30 PM',
                'title': 'Wholesome Power Lunch',
                'category': 'Lunch',
                'badge': 'Balanced Diet',
                'cals': m_cals(0.26),
                'p': m_p(0.25),
                'c': m_c(0.28),
                'f': m_f(0.20),
                'items': [
                    '2 Whole Boiled Eggs with light chaat masala',
                    '1 bowl Thick Dal / Chana Curry',
                    '1 cup Steamed Brown Rice + 1 Roti',
                    'Fresh Greens and Cucumber Salad'
                ],
                'notes': 'Fiber, complex carbs and dual-source proteins.'
            },
            {
                'time': '04:30 PM',
                'title': 'Pre-Workout Energy Snack',
                'category': 'Pre-Workout',
                'badge': 'Clean Fuel',
                'cals': m_cals(0.10),
                'p': m_p(0.07),
                'c': m_c(0.15),
                'f': m_f(0.07),
                'items': [
                    '1 Banana with 1 tbsp peanut butter',
                    'Black Coffee or Green Tea',
                    '200ml Electrolyte water'
                ],
                'notes': 'Fast glycogen replenishment.'
            },
            {
                'time': '06:30 PM',
                'title': 'Post-Workout Anabolic Fuel',
                'category': 'Post-Workout',
                'badge': 'Fast Recovery',
                'cals': m_cals(0.12),
                'p': m_p(0.18),
                'c': m_c(0.07),
                'f': m_f(0.08),
                'items': [
                    '1 Scoop Whey Protein Shake in water',
                    '2 Boiled Egg Whites',
                    'Hydration recovery drink'
                ],
                'notes': 'Quick recovery and muscle rebuilding.'
            },
            {
                'time': '08:30 PM',
                'title': 'Light High-Protein Dinner',
                'category': 'Dinner',
                'badge': 'Restorative',
                'cals': m_cals(0.15),
                'p': m_p(0.14),
                'c': m_c(0.14),
                'f': m_f(0.18),
                'items': [
                    '100g Grilled Paneer / Egg White Bhurji (4 whites)',
                    '1 Multigrain Roti with steamed seasonal vegetables',
                    '1 bowl Clear vegetable soup'
                ],
                'notes': 'Easy on digestion to encourage restful sleep.'
            },
            {
                'time': '10:30 PM',
                'title': 'Bedtime Recovery',
                'category': 'Night Snack',
                'badge': 'Sleep Aid',
                'cals': m_cals(0.03),
                'p': m_p(0.02),
                'c': m_c(0.02),
                'f': m_f(0.02),
                'items': [
                    '1 cup Warm Golden Milk (Turmeric + Milk + Cinnamon)'
                ],
                'notes': 'Reduces inflammation and promotes sound sleep.'
            }
        ]

    elif pref == 'vegan':
        meals = [
            {
                'time': '07:00 AM',
                'title': 'Morning Alkaline Detox',
                'category': 'Pre-Breakfast',
                'badge': 'Alkalizing',
                'cals': m_cals(0.04),
                'p': m_p(0.03),
                'c': m_c(0.04),
                'f': m_f(0.05),
                'items': [
                    '500ml Warm water with lemon & 1 tbsp soaked chia seeds',
                    '6 Raw almonds + 2 walnuts',
                    'Fresh Matcha / Green Tea'
                ],
                'notes': 'Cellular hydration and antioxidant flush.'
            },
            {
                'time': '08:30 AM',
                'title': 'Power Plant Protein Breakfast',
                'category': 'Breakfast',
                'badge': '100% Plant Power',
                'cals': m_cals(0.22),
                'p': m_p(0.24),
                'c': m_c(0.22),
                'f': m_f(0.20),
                'items': [
                    '120g Scrambled Organic Tofu with turmeric, nutritional yeast & spinach',
                    '2 Slices Toasted Sourdough with 1/2 mashed avocado',
                    '1 bowl Sprouted Moong & Kala Chana salad'
                ],
                'notes': 'Rich in plant sterols, healthy fats, and complete amino acids.'
            },
            {
                'time': '11:30 AM',
                'title': 'Mid-Morning Boost',
                'category': 'Snack',
                'badge': 'Clean Carbs',
                'cals': m_cals(0.08),
                'p': m_p(0.06),
                'c': m_c(0.10),
                'f': m_f(0.08),
                'items': [
                    '1 cup Mixed Seasonal Berries or Papaya',
                    '20g Roasted Pumpkin and Hemp seeds'
                ],
                'notes': 'Packed with essential Omega-3 (ALA) and zinc.'
            },
            {
                'time': '01:30 PM',
                'title': 'High-Fiber Plant Power Lunch',
                'category': 'Lunch',
                'badge': 'Gut Friendly',
                'cals': m_cals(0.26),
                'p': m_p(0.25),
                'c': m_c(0.28),
                'f': m_f(0.20),
                'items': [
                    '1 cup Cooked Quinoa or Brown Rice',
                    '1.5 cups Chickpea (Chole) / Black Bean Stew',
                    '100g Steamed Tempeh / Edamame beans',
                    'Rainbow salad with lemon-tahini dressing'
                ],
                'notes': 'Sustained energy and excellent prebiotic fiber.'
            },
            {
                'time': '04:30 PM',
                'title': 'Pre-Workout Fuel',
                'category': 'Pre-Workout',
                'badge': 'Clean Energy',
                'cals': m_cals(0.10),
                'p': m_p(0.06),
                'c': m_c(0.16),
                'f': m_f(0.07),
                'items': [
                    '1 Large Banana with 1 tbsp Almond / Peanut Butter',
                    '1 Shot Black Coffee / Espresso',
                    '250ml Coconut Water'
                ],
                'notes': 'Natural electrolytes (potassium & magnesium).'
            },
            {
                'time': '06:30 PM',
                'title': 'Post-Workout Plant Recovery',
                'category': 'Post-Workout',
                'badge': 'Plant Synthesis',
                'cals': m_cals(0.12),
                'p': m_p(0.19),
                'c': m_c(0.08),
                'f': m_f(0.08),
                'items': [
                    '1 Scoop Pea & Brown Rice Protein Isolate in almond milk',
                    '30g Roasted Soya crisps',
                    'Cold electrolyte water'
                ],
                'notes': 'Delivers 25g+ vegan protein for fast recovery.'
            },
            {
                'time': '08:30 PM',
                'title': 'Restorative Vegan Dinner',
                'category': 'Dinner',
                'badge': 'Light & Clean',
                'cals': m_cals(0.15),
                'p': m_p(0.13),
                'c': m_c(0.12),
                'f': m_f(0.18),
                'items': [
                    '120g Grilled Herb-marinated Tofu / Soya Chunks Curry',
                    '1 cup Steamed Green Vegetables (Broccoli, Asparagus, Zucchini)',
                    '1 bowl Lentil Soup (Shorba)'
                ],
                'notes': 'High protein density with low digestive burden.'
            },
            {
                'time': '10:30 PM',
                'title': 'Bedtime Herbal Tonic',
                'category': 'Night Snack',
                'badge': 'Relaxation',
                'cals': m_cals(0.03),
                'p': m_p(0.02),
                'c': m_c(0.02),
                'f': m_f(0.02),
                'items': [
                    '1 cup Warm Almond / Oat Milk with pinch of nutmeg and turmeric',
                    'Chamomile tea infusion'
                ],
                'notes': 'Enhances melatonin production for deep sleep.'
            }
        ]

    else:  # Keto / High-Protein
        meals = [
            {
                'time': '07:00 AM',
                'title': 'Morning Ketogenic Primer',
                'category': 'Pre-Breakfast',
                'badge': 'Ketosis',
                'cals': m_cals(0.06),
                'p': m_p(0.02),
                'c': m_c(0.02),
                'f': m_f(0.10),
                'items': [
                    'Bulletproof Coffee: 1 cup Fresh Black Coffee + 1 tsp MCT Oil / Ghee',
                    '500ml Water with Himalayan pink salt & electrolytes'
                ],
                'notes': 'Sparks blood ketone production and mental clarity.'
            },
            {
                'time': '08:30 AM',
                'title': 'High-Fat Keto Breakfast',
                'category': 'Breakfast',
                'badge': 'Ultra Low Carb',
                'cals': m_cals(0.24),
                'p': m_p(0.25),
                'c': m_c(0.04),
                'f': m_f(0.26),
                'items': [
                    '3 Whole Eggs scrambled in butter with 50g Cheddar / Paneer',
                    '1/2 Whole Ripe Avocado with lemon and sea salt',
                    'Sauteed Spinach with garlic in extra virgin olive oil'
                ],
                'notes': 'Less than 4g net carbs with high satiety fats.'
            },
            {
                'time': '11:30 AM',
                'title': 'Keto Sustained Energy',
                'category': 'Snack',
                'badge': 'Healthy Fats',
                'cals': m_cals(0.08),
                'p': m_p(0.05),
                'c': m_c(0.02),
                'f': m_f(0.12),
                'items': [
                    '25g Roasted Walnuts & Macadamia nuts',
                    '1 Green tea with lemon'
                ],
                'notes': 'Ketone body preservation.'
            },
            {
                'time': '01:30 PM',
                'title': 'Keto Power Lunch',
                'category': 'Lunch',
                'badge': 'Zero Spike',
                'cals': m_cals(0.26),
                'p': m_p(0.28),
                'c': m_c(0.05),
                'f': m_f(0.26),
                'items': [
                    '160g Grilled Chicken / Salmon / Pan-fried Paneer (120g)',
                    'Generous bowl of Arugula, Cucumber & Olive salad',
                    '2 tbsp Extra Virgin Olive Oil & Lemon dressing',
                    'Steamed Cauliflower Mash with butter'
                ],
                'notes': 'Rich in essential fatty acids and cellular ketones.'
            },
            {
                'time': '04:30 PM',
                'title': 'Pre-Workout Keto Fuel',
                'category': 'Pre-Workout',
                'badge': 'Clean Fats',
                'cals': m_cals(0.08),
                'p': m_p(0.05),
                'c': m_c(0.02),
                'f': m_f(0.08),
                'items': [
                    '1 Black Coffee with 1 tsp Virgin Coconut Oil',
                    '250ml Electrolyte water (Sodium + Potassium + Magnesium)'
                ],
                'notes': 'Prevents keto cramps and powers aerobic endurance.'
            },
            {
                'time': '06:30 PM',
                'title': 'Post-Workout Keto Recovery',
                'category': 'Post-Workout',
                'badge': 'Zero Sugar',
                'cals': m_cals(0.12),
                'p': m_p(0.18),
                'c': m_c(0.02),
                'f': m_f(0.06),
                'items': [
                    '1 Scoop Zero-Carb Whey Isolate in unsweetened almond milk',
                    '2 Hard-boiled Eggs with sea salt'
                ],
                'notes': 'Immediate muscular amino replenishment without insulin spikes.'
            },
            {
                'time': '08:30 PM',
                'title': 'Keto Restorative Dinner',
                'category': 'Dinner',
                'badge': 'Satiety',
                'cals': m_cals(0.14),
                'p': m_p(0.15),
                'c': m_c(0.04),
                'f': m_f(0.18),
                'items': [
                    '140g Grilled Fish / Chicken Thighs or Herb Grilled Paneer',
                    'Steamed Zucchini noodles (Zoodles) tossed in pesto sauce',
                    'Clear rich bone broth or herb broth'
                ],
                'notes': 'Satisfying high fat, zero carb dinner.'
            },
            {
                'time': '10:30 PM',
                'title': 'Night-time Magnesium Elixir',
                'category': 'Night Snack',
                'badge': 'Recovery',
                'cals': m_cals(0.02),
                'p': m_p(0.01),
                'c': m_c(0.01),
                'f': m_f(0.02),
                'items': [
                    '1 cup Warm Chamomile tea with 200mg Magnesium glycinate'
                ],
                'notes': 'Eliminates muscle twitches and promotes deep sleep.'
            }
        ]

    # Apply allergy and symptom ingredient substitutions if any exist
    if allergen_info and allergen_info.get('has_allergies'):
        meals = _adapt_meals_for_allergies(meals, allergen_info)

    return meals


def _process_allergies_and_symptoms(allergies: Any, allergy_notes: str) -> Dict[str, Any]:
    """
    Parses preset allergies and extracts symptoms/intolerances from manual typing.
    Returns categorized active allergen flags, human-readable labels, and guidelines.
    """
    active_allergens = set()
    raw_allergens_list = []

    if isinstance(allergies, list):
        for a in allergies:
            if a and str(a).strip():
                val = str(a).strip().lower()
                active_allergens.add(val)
                raw_allergens_list.append(val)
    elif isinstance(allergies, str) and allergies.strip():
        for p in allergies.split(','):
            if p.strip():
                val = p.strip().lower()
                active_allergens.add(val)
                raw_allergens_list.append(val)

    notes = (allergy_notes or '').strip()
    notes_lower = notes.lower()
    detected_symptoms = []

    # 1. Lactose / Dairy
    if any(k in notes_lower for k in ['lactose', 'dairy', 'milk', 'paneer', 'whey', 'curd', 'yogurt', 'doodh', 'cheese', 'butter']):
        active_allergens.add('lactose')
        detected_symptoms.append('Lactose / Dairy Sensitivity')

    # 2. Gluten / Wheat / Celiac
    if any(k in notes_lower for k in ['gluten', 'wheat', 'celiac', 'roti', 'bread', 'maida', 'atta']):
        active_allergens.add('gluten')
        detected_symptoms.append('Gluten / Wheat Intolerance')

    # 3. Nuts / Peanuts
    if any(k in notes_lower for k in ['nut', 'peanut', 'almond', 'walnut', 'cashew', 'hazelnut', 'pista']):
        active_allergens.add('nuts')
        detected_symptoms.append('Tree Nut / Peanut Allergy')

    # 4. Eggs
    if any(k in notes_lower for k in ['egg', 'anda', 'omelette', 'albumin']):
        active_allergens.add('eggs')
        detected_symptoms.append('Egg Sensitivity')

    # 5. Soy / Soya
    if any(k in notes_lower for k in ['soy', 'soya', 'tofu', 'edamame']):
        active_allergens.add('soy')
        detected_symptoms.append('Soy Allergy')

    # 6. Seafood / Fish
    if any(k in notes_lower for k in ['fish', 'seafood', 'prawn', 'shrimp', 'crab']):
        active_allergens.add('seafood')
        detected_symptoms.append('Seafood Allergy')

    # 7. Acidity / GERD / Heartburn
    if any(k in notes_lower for k in ['acid', 'acidity', 'gerd', 'heartburn', 'reflux', 'sour burp', 'burning']):
        active_allergens.add('acidity')
        detected_symptoms.append('Acid Reflux / Gastric Irritation')

    # 8. Digestion / Bloating / IBS
    if any(k in notes_lower for k in ['bloat', 'bloating', 'gas', 'indigestion', 'ibs', 'stomach ache', 'cramp']):
        active_allergens.add('bloating')
        detected_symptoms.append('Abdominal Bloating & Gas')

    # 9. Diabetic / High Blood Sugar / Insulin
    if any(k in notes_lower for k in ['diabetic', 'diabetes', 'sugar', 'insulin', 'pcos']):
        active_allergens.add('diabetic')
        detected_symptoms.append('Glycemic Sensitivity / Sugar Control')

    ALLERGEN_TITLES = {
        'lactose': 'Lactose & Dairy Intolerance',
        'gluten': 'Gluten / Wheat Sensitivity',
        'nuts': 'Peanut & Tree Nut Allergy',
        'eggs': 'Egg Allergy / Intolerance',
        'soy': 'Soy & Soya Sensitivity',
        'seafood': 'Fish & Shellfish Allergy',
        'acidity': 'Acidity, Heartburn & GERD',
        'bloating': 'Bloating, Gas & Sensitive Gut',
        'diabetic': 'Sugar Sensitive / Low Glycemic',
    }

    labels = [ALLERGEN_TITLES.get(k, k.replace('_', ' ').title()) for k in sorted(active_allergens)]

    return {
        'active_allergens': list(active_allergens),
        'has_allergies': len(active_allergens) > 0 or bool(notes),
        'raw_allergies_str': ",".join(raw_allergens_list),
        'allergy_notes': notes,
        'detected_symptoms': detected_symptoms,
        'allergen_labels': labels,
    }


def _adapt_meals_for_allergies(meals: List[Dict[str, Any]], allergen_info: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Substitutes problematic ingredients with clean, hypoallergenic equivalents
    while maintaining targeted macronutrient densities.
    """
    active = set(allergen_info.get('active_allergens', []))
    adapted_meals = []

    for m in meals:
        new_meal = dict(m)
        new_items = []
        modifications = []

        for item in m.get('items', []):
            mod_item = item

            # 1. Lactose / Dairy substitutes
            if 'lactose' in active:
                if 'Paneer Bhurji' in mod_item:
                    mod_item = '120g Sautéed Organic Tofu Bhurji / Tempeh with bell peppers & tomatoes (Dairy-Free)'
                    modifications.append('Tofu for Paneer')
                elif 'Paneer Tikka' in mod_item:
                    mod_item = '120g Grilled Herb Tofu Tikka / Soya Cutlets with broccoli & zucchini (Dairy-Free)'
                    modifications.append('Tofu for Paneer')
                elif 'Grilled Paneer' in mod_item:
                    mod_item = '120g Grilled Organic Tofu / Soya Tikka (Lactose-Free)'
                    modifications.append('Tofu for Paneer')
                elif 'Paneer' in mod_item:
                    mod_item = mod_item.replace('Paneer', 'Organic Tofu') + ' (Dairy-Free)'
                    modifications.append('Tofu for Paneer')

                if 'Whey Protein' in mod_item:
                    mod_item = '1 Scoop 100% Plant Pea & Brown Rice Protein Isolate in water (Dairy-Free)'
                    modifications.append('Plant Protein for Whey')

                if 'Curd (Greek Yogurt)' in mod_item or 'Curd' in mod_item or 'Greek Yogurt' in mod_item:
                    mod_item = '120g Coconut Yogurt / Soya Curd or Fresh Lime Chia Water (Dairy-Free)'
                    modifications.append('Coconut Yogurt for Curd')

                if 'Buttermilk (Chaas)' in mod_item:
                    mod_item = '1 glass Spiced Fresh Tender Coconut Water with roasted jeera (Dairy-Free & Soothing)'
                    modifications.append('Coconut Water for Chaas')

                if any(x in mod_item for x in ['Turmeric Milk (Haldi Doodh)', 'Warm Skimmed Milk', 'Warm Golden Milk']):
                    mod_item = '1 cup Warm Golden Almond Milk (Haldi Badam Doodh) / Oat Milk with turmeric & cinnamon'
                    modifications.append('Almond Milk for Cow Milk')

                if 'Cheddar' in mod_item:
                    mod_item = mod_item.replace('Cheddar', 'Avocado & Nutritional Yeast')
                    modifications.append('Avocado for Cheese')

            # 2. Gluten / Wheat substitutes
            if 'gluten' in active:
                if any(x in mod_item for x in ['Whole Wheat Multi-Grain Rotis', 'Multigrain Rotis', 'Multigrain Roti', 'Phulka', '1 Roti']):
                    mod_item = '2 Gluten-Free Jowar / Bajra / Ragi Rotis (100% Wheat-Free)'
                    modifications.append('Jowar/Bajra Rotis for Wheat')
                elif 'Rolled Oats' in mod_item or 'Instant Oats' in mod_item:
                    mod_item = '60g Certified Gluten-Free Rolled Oats / Quinoa Porridge with cinnamon'
                    modifications.append('GF Oats for Standard Oats')
                elif 'Bread' in mod_item or 'Toast' in mod_item or 'Sourdough' in mod_item:
                    mod_item = '2 Slices Gluten-Free Seed Bread / Steamed Sweet Potato slices (Gluten-Free)'
                    modifications.append('GF Seed Bread for Wheat Toast')

            # 3. Nuts / Peanut substitutes
            if 'nuts' in active:
                if 'almonds' in mod_item.lower() or 'walnuts' in mod_item.lower() or 'macadamia' in mod_item.lower():
                    mod_item = '1 tbsp Roasted Pumpkin Seeds, Sunflower Seeds & Watermelon Seeds (100% Nut-Free)'
                    modifications.append('Seeds for Tree Nuts')
                if 'Peanut Butter' in mod_item or 'Almond / Peanut Butter' in mod_item:
                    mod_item = '1 tbsp Sunflower Seed Butter (SunButter) / Sesame Tahini (Nut-Free)'
                    modifications.append('Sunflower Butter for Peanut Butter')

            # 4. Egg substitutes
            if 'eggs' in active:
                if any(x in mod_item for x in ['3 Whole Eggs', 'Boiled Eggs', 'Egg Whites', 'Eggs scrambled', 'Egg Power', 'Omelette']):
                    mod_item = '120g Sprouted Moong Dal & Besan Chilla / Sautéed Tofu Scramble with greens (Egg-Free)'
                    modifications.append('Moong Chilla/Tofu for Eggs')

            # 5. Soy substitutes (if allergic to soy)
            if 'soy' in active:
                if any(x in mod_item for x in ['Tofu', 'Soya Chunks', 'Soya crisps', 'Tempeh', 'Edamame']):
                    if 'lactose' not in active:
                        mod_item = '100g Fresh Low-Fat Paneer / Thick Moong Dal Curry (Soy-Free)'
                    else:
                        mod_item = '1.5 cups Thick Sprouted Lentils / Chickpea (Chole) & Hemp seeds (Soy-Free & Dairy-Free)'
                    modifications.append('Lentils/Paneer for Soy')

            # 6. Seafood substitutes
            if 'seafood' in active:
                if any(x in mod_item for x in ['Salmon', 'Fish Fillet', 'Fish']):
                    mod_item = '140g Herb-Grilled Lean Chicken Breast / Grilled Herb Paneer (Seafood-Free)'
                    modifications.append('Chicken/Paneer for Seafood')

            # 7. Acidity / GERD / Bloating gut-soothing substitutes
            if 'acidity' in active or 'bloating' in active:
                if 'Black Coffee' in mod_item or 'Espresso' in mod_item:
                    mod_item = '1 cup Soothing Chamomile Herbal Infusion / Fresh Coconut Water (Acid-Free)'
                    modifications.append('Chamomile/Coconut for Coffee')
                if 'lemon juice' in mod_item.lower() or 'lemon water' in mod_item.lower():
                    mod_item = '500ml Lukewarm Cumin (Jeera) & Fennel (Saunf) Soaked Water with soaked chia seeds'
                    modifications.append('Jeera-Saunf Water for Lemon Water')

            # 8. Diabetic / Sugar sensitivity
            if 'diabetic' in active:
                if 'Banana' in mod_item:
                    mod_item = '1 Medium Green Apple or 100g Fresh Berries / Guava (Low Glycemic Index)'
                    modifications.append('Low-GI Fruit for Banana')
                if 'Juice' in mod_item:
                    mod_item = '1 cup Fresh Cucumber, Mint & Lemon Detox Water (Sugar-Free)'
                    modifications.append('Detox Water for Fruit Juice')

            new_items.append(mod_item)

        new_meal['items'] = new_items
        if modifications:
            unique_mods = list(dict.fromkeys(modifications))
            new_meal['notes'] = (new_meal.get('notes', '') + f" (Allergy Safe: {', '.join(unique_mods)})").strip()
            new_meal['badge'] = 'Allergy-Safe'

        adapted_meals.append(new_meal)

    return adapted_meals


def _get_recommended_supplements(goal: str, diet_preference: str, allergen_info: Dict[str, Any] = None) -> List[Dict[str, str]]:
    """Generates tailored supplement recommendations based on goal, diet, and allergies."""
    active = set(allergen_info.get('active_allergens', [])) if allergen_info else set()

    # Determine protein powder recommendation based on dairy/lactose status
    if 'lactose' in active or diet_preference == 'vegan':
        protein_name = '100% Plant Pea & Brown Rice Protein Isolate (Lactose & Dairy Free)'
        protein_benefit = 'Hypoallergenic plant protein supporting muscle repair without gastrointestinal distress or bloating.'
    else:
        protein_name = 'Whey Protein Isolate / Hydrolysate'
        protein_benefit = 'Accelerates muscle tissue repair and meets daily protein thresholds with ultra-low lactose.'

    supps = [
        {
            'name': protein_name,
            'dosage': '1 Scoop (25g Protein)',
            'timing': 'Post-Workout (within 45 mins)',
            'benefit': protein_benefit
        },
        {
            'name': 'Creatine Monohydrate',
            'dosage': '3g to 5g Daily',
            'timing': 'Post-Workout or Morning with water',
            'benefit': 'Increases ATP phosphagen energy, muscular power output, and cell hydration.'
        },
        {
            'name': 'Electrolytes (Sodium + Potassium + Magnesium)',
            'dosage': '1 Sachet / Pinch',
            'timing': 'During or Pre-Workout in water',
            'benefit': 'Maintains cellular hydration, prevents cramping, and optimizes nerve impulses.'
        }
    ]

    # Omega 3 recommendation based on seafood allergy
    if 'seafood' in active or diet_preference in ('veg', 'vegan'):
        supps.append({
            'name': 'Algae-based Omega-3 (EPA / DHA) / Cold-Pressed Flaxseed Oil',
            'dosage': '1000mg Daily',
            'timing': 'With Lunch or Dinner',
            'benefit': '100% Seafood-free Omega-3 to reduce systemic inflammation and support joint health.'
        })
    else:
        supps.append({
            'name': 'Omega-3 Fish Oil (EPA / DHA)',
            'dosage': '1000mg (300mg active EPA/DHA)',
            'timing': 'With Lunch or Dinner',
            'benefit': 'Supports cardiovascular health, brain function, and post-exercise recovery.'
        })

    if diet_preference in ('veg', 'vegan') or 'lactose' in active:
        supps.append({
            'name': 'Vitamin B12 & Vitamin D3',
            'dosage': '1500 mcg B12 (weekly) / 2000 IU D3 (daily)',
            'timing': 'With Breakfast',
            'benefit': 'Essential for red blood cell synthesis, hormonal health, and nervous system.'
        })

    if 'acidity' in active or 'bloating' in active:
        supps.append({
            'name': 'L-Glutamine & Digestive Enzymes',
            'dosage': '5g L-Glutamine Daily on empty stomach',
            'timing': 'Morning or Post-Workout',
            'benefit': 'Heals intestinal mucosal lining, eliminates bloating, and neutralizes acid reflux.'
        })

    if goal == 'weight_loss' and 'acidity' not in active:
        supps.append({
            'name': 'Green Tea Extract / Caffeine',
            'dosage': '200mg Caffeine or 1 cup Green Tea',
            'timing': '30 mins before workout',
            'benefit': 'Increases lipolysis and metabolic rate during high-intensity training.'
        })

    return supps
