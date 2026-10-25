"""
train_model.py
Trains LogisticRegression and RandomForestClassifier for churn prediction.
Saves the best model (RandomForest) + scaler to model.pkl and scaler.pkl.
Also saves feature importance chart.
"""
import os
import sys
import joblib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score,
    f1_score, roc_auc_score, confusion_matrix, classification_report
)

# Paths
BASE_DIR = os.path.dirname(__file__)
DATA_PATH = os.path.join(BASE_DIR, 'data', 'synthetic_gym_data.csv')
MODEL_PATH = os.path.join(BASE_DIR, 'model.pkl')
SCALER_PATH = os.path.join(BASE_DIR, 'scaler.pkl')
FEATURE_IMPORTANCE_PATH = os.path.join(
    BASE_DIR, '..', 'static', 'img', 'feature_importance.png'
)

FEATURES = [
    'days_since_last_checkin',
    'visit_freq_change_pct',
    'tenure_months',
    'plan_type',
    'missed_payments_count',
    'avg_weekly_visits',
]
TARGET = 'churn_label'
MODEL_VERSION = 'RandomForest_v1'


def evaluate_model(name, model, X_test, y_test, X_train=None, y_train=None):
    y_pred = model.predict(X_test)
    y_prob = model.predict_proba(X_test)[:, 1]

    acc = accuracy_score(y_test, y_pred)
    prec = precision_score(y_test, y_pred, zero_division=0)
    rec = recall_score(y_test, y_pred, zero_division=0)
    f1 = f1_score(y_test, y_pred, zero_division=0)
    auc = roc_auc_score(y_test, y_prob)

    return {
        'Model': name,
        'Accuracy': round(acc, 4),
        'Precision': round(prec, 4),
        'Recall': round(rec, 4),
        'F1-Score': round(f1, 4),
        'ROC-AUC': round(auc, 4),
    }


def save_feature_importance_chart(rf_model, feature_names, save_path):
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    importances = rf_model.feature_importances_
    indices = np.argsort(importances)[::-1]
    sorted_features = [feature_names[i] for i in indices]
    sorted_importances = importances[indices]

    fig, ax = plt.subplots(figsize=(9, 5))
    colors = ['#ef4444', '#f97316', '#eab308', '#22c55e', '#3b82f6', '#8b5cf6']
    bars = ax.barh(sorted_features[::-1], sorted_importances[::-1],
                   color=colors[:len(sorted_features)][::-1])
    ax.set_xlabel('Feature Importance Score', fontsize=12)
    ax.set_title('RandomForest -- Churn Prediction Feature Importance', fontsize=13, fontweight='bold')
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    for bar, val in zip(bars, sorted_importances[::-1]):
        ax.text(bar.get_width() + 0.002, bar.get_y() + bar.get_height() / 2,
                f'{val:.3f}', va='center', fontsize=10)
    plt.tight_layout()
    plt.savefig(save_path, dpi=120, bbox_inches='tight', facecolor='white')
    plt.close()
    print(f"[OK] Feature importance chart saved to: {save_path}")


def train():
    # --- Load data ---
    if not os.path.exists(DATA_PATH):
        print(f"[ERROR] Dataset not found at {DATA_PATH}")
        print("   Run generate_dataset.py first.")
        sys.exit(1)

    df = pd.read_csv(DATA_PATH)
    print(f"[DATA] Loaded dataset: {len(df)} rows, {df.shape[1]} columns")

    X = df[FEATURES].values
    y = df[TARGET].values

    # --- Split ---
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )
    print(f"   Train: {len(X_train)} | Test: {len(X_test)}")

    # --- Scale features ---
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    # --- Train Logistic Regression ---
    print("\n[TRAIN] Training Logistic Regression...")
    lr_model = LogisticRegression(max_iter=500, random_state=42, C=1.0)
    lr_model.fit(X_train_scaled, y_train)
    lr_metrics = evaluate_model('LogisticRegression', lr_model, X_test_scaled, y_test)

    # --- Train Random Forest ---
    print("[TRAIN] Training Random Forest Classifier...")
    rf_model = RandomForestClassifier(
        n_estimators=200,
        max_depth=10,
        min_samples_split=5,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1
    )
    rf_model.fit(X_train_scaled, y_train)
    rf_metrics = evaluate_model('RandomForest', rf_model, X_test_scaled, y_test)

    # --- Comparison table ---
    comparison_df = pd.DataFrame([lr_metrics, rf_metrics])
    print("\n" + "="*65)
    print("            MODEL COMPARISON TABLE")
    print("="*65)
    print(comparison_df.to_string(index=False))
    print("="*65)

    # --- Confusion matrix for RF ---
    y_pred_rf = rf_model.predict(X_test_scaled)
    cm = confusion_matrix(y_test, y_pred_rf)
    print(f"\nRandomForest Confusion Matrix:\n{cm}")
    print(f"\nClassification Report:\n{classification_report(y_test, y_pred_rf)}")

    # --- Cross-validation score for RF ---
    cv_scores = cross_val_score(rf_model, X_train_scaled, y_train, cv=5, scoring='roc_auc')
    print(f"RandomForest 5-Fold CV ROC-AUC: {cv_scores.mean():.4f} +/- {cv_scores.std():.4f}")

    # --- Save model & scaler ---
    joblib.dump(rf_model, MODEL_PATH)
    joblib.dump(scaler, SCALER_PATH)
    print(f"\n[OK] Model saved to   : {MODEL_PATH}")
    print(f"[OK] Scaler saved to  : {SCALER_PATH}")

    # --- Save feature importance chart ---
    save_feature_importance_chart(rf_model, FEATURES, FEATURE_IMPORTANCE_PATH)

    print(f"\n[DONE] Training complete! Final model: RandomForest (superior non-linear pattern detection)")
    print(f"   ROC-AUC: {rf_metrics['ROC-AUC']} | F1: {rf_metrics['F1-Score']}")

    return rf_model, scaler


if __name__ == '__main__':
    train()
