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
    target_weight_kg: float = None
) -> Dict[str, Any]:
    """
    Computes BMI, BMR, TDEE, Target Calories, Macros (P/C/F),
    Hydration, and generates a structured Day Diet Schedule.
    """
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

    # 7. Generate Day Meal Chart
    meal_plan = _generate_day_meal_schedule(
        weight_kg=weight_kg,
        target_calories=target_calories,
        protein_g=protein_g,
        carbs_g=carbs_g,
        fats_g=fats_g,
        diet_preference=diet_preference,
        goal=goal
    )

    # 8. Supplements & Guidelines
    supplements = _get_recommended_supplements(goal, diet_preference)

    return {
        'weight_kg': weight_kg,
        'target_weight_kg': target_weight_kg,
        'height_cm': height_cm,
        'age': age,
        'gender': gender,
        'activity_level': activity_level,
        'goal': goal,
        'diet_preference': diet_preference,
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
    goal: str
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

    return meals


def _get_recommended_supplements(goal: str, diet_preference: str) -> List[Dict[str, str]]:
    """Generates tailored supplement recommendations based on goal and diet."""
    supps = [
        {
            'name': 'Whey / Plant Protein Isolate',
            'dosage': '1 Scoop (25g Protein)',
            'timing': 'Post-Workout (within 45 mins)',
            'benefit': 'Accelerates muscle tissue repair and meets daily protein thresholds.'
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

    if diet_preference in ('veg', 'vegan'):
        supps.append({
            'name': 'Vitamin B12 & Vitamin D3',
            'dosage': '1500 mcg B12 (weekly) / 2000 IU D3 (daily)',
            'timing': 'With Breakfast',
            'benefit': 'Essential for red blood cell synthesis, hormonal health, and nervous system.'
        })
        supps.append({
            'name': 'Algae-based Omega-3 / Flaxseed Oil',
            'dosage': '1000mg Daily',
            'timing': 'With Lunch or Dinner',
            'benefit': 'Reduces systemic joint inflammation and improves cardiovascular performance.'
        })
    else:
        supps.append({
            'name': 'Omega-3 Fish Oil (EPA / DHA)',
            'dosage': '1000mg (300mg active EPA/DHA)',
            'timing': 'With Lunch or Dinner',
            'benefit': 'Supports cardiovascular health, brain function, and post-exercise recovery.'
        })

    if goal == 'weight_loss':
        supps.append({
            'name': 'Green Tea Extract / Caffeine',
            'dosage': '200mg Caffeine or 1 cup Green Tea',
            'timing': '30 mins before workout',
            'benefit': 'Increases lipolysis and metabolic rate during high-intensity training.'
        })

    return supps
