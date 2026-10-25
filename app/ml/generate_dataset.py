"""
generate_dataset.py
Generates synthetic gym member data for churn prediction model training.
Saves to app/ml/data/synthetic_gym_data.csv
"""
import os
import numpy as np
import pandas as pd

# Reproducibility
np.random.seed(42)

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), 'data')
OUTPUT_FILE = os.path.join(OUTPUT_DIR, 'synthetic_gym_data.csv')

os.makedirs(OUTPUT_DIR, exist_ok=True)

N_SAMPLES = 700


def generate_dataset():
    # Plan encoding: Basic=0, Standard=1, Premium=2
    plan_types = np.random.choice([0, 1, 2], size=N_SAMPLES, p=[0.40, 0.35, 0.25])

    # Tenure in months (1-48)
    tenure_months = np.random.randint(1, 49, size=N_SAMPLES)

    # Average weekly visits (0.5 to 7)
    avg_weekly_visits = np.round(np.random.uniform(0.5, 7.0, size=N_SAMPLES), 2)

    # Days since last check-in (1 to 90)
    days_since_last_checkin = np.random.exponential(scale=14, size=N_SAMPLES).astype(int)
    days_since_last_checkin = np.clip(days_since_last_checkin, 1, 90)

    # Visit frequency change % (last 4 weeks vs prior 4 weeks, -100 to +100)
    # More negative = worse (dropping off)
    visit_freq_change_pct = np.random.normal(loc=0, scale=30, size=N_SAMPLES)
    visit_freq_change_pct = np.clip(visit_freq_change_pct, -100, 100)
    visit_freq_change_pct = np.round(visit_freq_change_pct, 1)

    # Missed payments count (0-5)
    missed_payments_count = np.random.choice(
        [0, 1, 2, 3, 4, 5],
        size=N_SAMPLES,
        p=[0.55, 0.20, 0.12, 0.07, 0.04, 0.02]
    )

    # ----- Churn probability calculation (realistic baked-in logic) -----
    churn_score = np.zeros(N_SAMPLES)

    # Days since last check-in → strong signal
    churn_score += np.where(days_since_last_checkin > 30, 0.35,
                    np.where(days_since_last_checkin > 14, 0.20,
                    np.where(days_since_last_checkin > 7, 0.10, 0.0)))

    # Visit frequency drop → strong signal
    churn_score += np.where(visit_freq_change_pct < -40, 0.30,
                    np.where(visit_freq_change_pct < -20, 0.15,
                    np.where(visit_freq_change_pct < 0, 0.05, 0.0)))

    # Missed payments → high signal
    churn_score += missed_payments_count * 0.10

    # Low weekly visits → moderate signal
    churn_score += np.where(avg_weekly_visits < 1.0, 0.20,
                    np.where(avg_weekly_visits < 2.0, 0.10, 0.0))

    # Short tenure (first 2 months) → higher early churn risk
    churn_score += np.where(tenure_months <= 2, 0.10, 0.0)

    # Premium plan members are slightly less likely to churn (investment sunk-cost)
    churn_score -= np.where(plan_types == 2, 0.05, 0.0)

    # Clip to [0, 1]
    churn_score = np.clip(churn_score, 0.0, 1.0)

    # Add realistic noise
    noise = np.random.normal(0, 0.08, size=N_SAMPLES)
    churn_score = np.clip(churn_score + noise, 0.0, 1.0)

    # Binary label: churn if probability > 0.45
    churn_label = (churn_score > 0.45).astype(int)

    df = pd.DataFrame({
        'days_since_last_checkin': days_since_last_checkin,
        'visit_freq_change_pct': visit_freq_change_pct,
        'tenure_months': tenure_months,
        'plan_type': plan_types,
        'missed_payments_count': missed_payments_count,
        'avg_weekly_visits': avg_weekly_visits,
        'churn_probability': np.round(churn_score, 4),
        'churn_label': churn_label,
    })

    df.to_csv(OUTPUT_FILE, index=False)
    print(f"[OK] Dataset saved to: {OUTPUT_FILE}")
    print(f"   Total records : {len(df)}")
    print(f"   Churned (1)   : {churn_label.sum()} ({churn_label.mean()*100:.1f}%)")
    print(f"   Retained (0)  : {(churn_label == 0).sum()} ({(churn_label == 0).mean()*100:.1f}%)")
    print(f"\nSample rows:\n{df.head()}")
    return df


if __name__ == '__main__':
    generate_dataset()
