"""
predict.py
Loads trained RandomForest model and scaler to produce churn predictions
with human-readable reason explanations.
"""
import os
import joblib
import numpy as np

BASE_DIR = os.path.dirname(__file__)
MODEL_PATH = os.path.join(BASE_DIR, 'model.pkl')
SCALER_PATH = os.path.join(BASE_DIR, 'scaler.pkl')

MODEL_VERSION = 'RandomForest_v1'

FEATURES = [
    'days_since_last_checkin',
    'visit_freq_change_pct',
    'tenure_months',
    'plan_type',
    'missed_payments_count',
    'avg_weekly_visits',
]

# Lazy-loaded globals
_model = None
_scaler = None


def _load_model():
    global _model, _scaler
    if _model is None:
        if not os.path.exists(MODEL_PATH):
            raise FileNotFoundError(
                f"Model file not found at {MODEL_PATH}. "
                "Please run app/ml/train_model.py first."
            )
        _model = joblib.load(MODEL_PATH)
        _scaler = joblib.load(SCALER_PATH)
    return _model, _scaler


def _generate_reasons(features: dict) -> list:
    """Generate human-readable top contributing churn risk factors."""
    reasons = []

    days = features.get('days_since_last_checkin', 0)
    freq_change = features.get('visit_freq_change_pct', 0)
    missed = features.get('missed_payments_count', 0)
    weekly_visits = features.get('avg_weekly_visits', 0)
    tenure = features.get('tenure_months', 0)

    # Check each factor with priority ordering
    factor_scores = []

    if days > 30:
        factor_scores.append((0.35, f"{days} days since last gym visit (critical inactivity)"))
    elif days > 14:
        factor_scores.append((0.20, f"{days} days since last gym visit (declining attendance)"))
    elif days > 7:
        factor_scores.append((0.10, f"{days} days since last gym visit"))

    if freq_change < -40:
        factor_scores.append((0.30, f"Visit frequency dropped {abs(freq_change):.0f}% vs last month"))
    elif freq_change < -20:
        factor_scores.append((0.15, f"Visit frequency down {abs(freq_change):.0f}% compared to previous month"))
    elif freq_change < 0:
        factor_scores.append((0.05, f"Slight decline in visit frequency ({abs(freq_change):.0f}% drop)"))

    if missed >= 3:
        factor_scores.append((0.30, f"{missed} missed payment(s) — financial disengagement risk"))
    elif missed == 2:
        factor_scores.append((0.20, f"{missed} missed payment(s) on record"))
    elif missed == 1:
        factor_scores.append((0.10, f"{missed} missed payment — monitor closely"))

    if weekly_visits < 1.0:
        factor_scores.append((0.20, f"Very low visit rate: {weekly_visits:.1f} visits/week on average"))
    elif weekly_visits < 2.0:
        factor_scores.append((0.10, f"Below average visit rate: {weekly_visits:.1f} visits/week"))

    if tenure <= 2:
        factor_scores.append((0.10, f"New member (only {tenure} month(s)) — higher early churn risk"))

    # Sort by impact score descending, return top 3
    factor_scores.sort(key=lambda x: x[0], reverse=True)
    reasons = [r[1] for r in factor_scores[:3]]

    if not reasons:
        reasons = ["Member engagement is within normal range"]

    return reasons


def predict_churn(member_features_dict: dict) -> dict:
    """
    Run churn prediction for a single member.

    Args:
        member_features_dict: dict with keys matching FEATURES list

    Returns:
        {
          'probability': float (0-1),
          'risk_level': 'High' | 'Medium' | 'Low',
          'top_reasons': list[str],
          'model_version': str,
        }
    """
    model, scaler = _load_model()

    # Build feature vector in correct order
    feature_vector = np.array([[
        member_features_dict.get('days_since_last_checkin', 30),
        member_features_dict.get('visit_freq_change_pct', 0.0),
        member_features_dict.get('tenure_months', 1),
        member_features_dict.get('plan_type', 0),
        member_features_dict.get('missed_payments_count', 0),
        member_features_dict.get('avg_weekly_visits', 2.0),
    ]])

    # Scale
    feature_vector_scaled = scaler.transform(feature_vector)

    # Predict
    probability = float(model.predict_proba(feature_vector_scaled)[0][1])

    # Risk level thresholds
    if probability >= 0.70:
        risk_level = 'High'
    elif probability >= 0.40:
        risk_level = 'Medium'
    else:
        risk_level = 'Low'

    reasons = _generate_reasons(member_features_dict)

    return {
        'probability': round(probability, 4),
        'risk_level': risk_level,
        'top_reasons': reasons,
        'model_version': MODEL_VERSION,
    }


def batch_predict(members_features_list: list) -> list:
    """
    Run churn prediction for a list of member feature dicts.
    Returns list of prediction result dicts.
    """
    results = []
    for features in members_features_list:
        result = predict_churn(features)
        result['member_id'] = features.get('member_id')
        results.append(result)
    return results


if __name__ == '__main__':
    # Quick test
    test_features = {
        'days_since_last_checkin': 25,
        'visit_freq_change_pct': -55.0,
        'tenure_months': 4,
        'plan_type': 0,  # Basic
        'missed_payments_count': 2,
        'avg_weekly_visits': 0.8,
    }
    result = predict_churn(test_features)
    print("Test Prediction Result:")
    print(f"  Probability  : {result['probability']:.2%}")
    print(f"  Risk Level   : {result['risk_level']}")
    print(f"  Top Reasons  :")
    for r in result['top_reasons']:
        print(f"    • {r}")
