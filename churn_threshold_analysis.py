# Machine Learning Lab - Project 7
# Topic: Decision Threshold Optimization for Imbalanced Classification
# Dataset: Telco Customer Churn
# Student: Ved Tamhanekar

import os
import urllib.request
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.compose import ColumnTransformer
from sklearn.base import clone
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    precision_score, recall_score, f1_score, balanced_accuracy_score,
    accuracy_score, roc_auc_score, average_precision_score,
    matthews_corrcoef, roc_curve, precision_recall_curve, confusion_matrix
)

# Plot settings
sns.set_theme(style="whitegrid")
plt.rcParams.update({'font.sans-serif': 'DejaVu Sans', 'font.size': 11})

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_URL = "https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d/master/data/Telco-Customer-Churn.csv"
DATA_FILE = os.path.join(BASE_DIR, "Telco-Customer-Churn.csv")
OUTPUT_DIR = os.path.join(BASE_DIR, "output_results")

# Business cost parameters:
# - Missed churner (False Negative): loss of customer lifetime value (~$500)
# - Retained churner (True Positive): retention discount + campaign cost (~$100)
# - False alarm (False Positive): unnecessary retention offer to loyal customer (~$45)
# - True negative: no action taken ($0)
COST_FN = 500.0
COST_TP = 100.0
COST_FP = 45.0
COST_TN = 0.0


def load_telco_data():
    if not os.path.exists(DATA_FILE):
        print("Dataset not found locally. Downloading from source...")
        urllib.request.urlretrieve(DATA_URL, DATA_FILE)
        print("Download finished.")
    else:
        print(f"Loading data from: {DATA_FILE}")
    return pd.read_csv(DATA_FILE)


def clean_data(df):
    print(f"Raw data shape: {df.shape}")

    # Drop customerID since it has no predictive power
    if 'customerID' in df.columns:
        df = df.drop(columns=['customerID'])

    # TotalCharges has 11 blank spaces for customers with tenure = 0
    # Convert blanks to NaN so SimpleImputer in the pipeline imputes 0.0 (unbilled customers)
    df['TotalCharges'] = pd.to_numeric(df['TotalCharges'].replace(r'^\s*$', np.nan, regex=True))
    num_missing = df['TotalCharges'].isna().sum()
    print(f"Found {num_missing} unbilled entries in TotalCharges (tenure=0). Handled via SimpleImputer(fill_value=0.0) in Pipeline.")

    # Map target variable (1 = Churn, 0 = Retained)
    df['Churn'] = df['Churn'].map({'Yes': 1, 'No': 0})
    counts = df['Churn'].value_counts()
    print(f"Target distribution:\n{counts}")
    print(f"Churn percentage: {counts[1] / len(df) * 100:.2f}%\n")

    return df


def calculate_cost(y_true, y_pred):
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    total = (fn * COST_FN) + (tp * COST_TP) + (fp * COST_FP) + (tn * COST_TN)
    return total, (tn, fp, fn, tp)


def get_metrics_at_threshold(y_true, probs, threshold):
    preds = (probs >= threshold).astype(int)
    cost, (tn, fp, fn, tp) = calculate_cost(y_true, preds)
    specificity = tn / (tn + fp) if (tn + fp) > 0 else 0.0
    return {
        'threshold': round(threshold, 2),
        'accuracy': accuracy_score(y_true, preds),
        'balanced_accuracy': balanced_accuracy_score(y_true, preds),
        'precision': precision_score(y_true, preds, zero_division=0),
        'recall': recall_score(y_true, preds, zero_division=0),
        'specificity': specificity,
        'f1': f1_score(y_true, preds, zero_division=0),
        'mcc': matthews_corrcoef(y_true, preds),
        'cost': cost,
        'cost_per_customer': cost / len(y_true),
        'tp': tp, 'fp': fp, 'tn': tn, 'fn': fn
    }


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # 1. Load and clean data
    raw_df = load_telco_data()
    df = clean_data(raw_df)

    X = df.drop(columns=['Churn'])
    y = df['Churn']

    # 2. Stratified 60-20-20 Train, Validation, Test Split
    # Split out test set first (20%)
    X_train_val, X_test, y_train_val, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )
    # Split remaining 80% into Train (60% of total) and Val (20% of total)
    X_train, X_val, y_train, y_val = train_test_split(
        X_train_val, y_train_val, test_size=0.25, random_state=42, stratify=y_train_val
    )

    print(f"Train samples:      {X_train.shape[0]} ({y_train.mean()*100:.1f}% churn)")
    print(f"Validation samples: {X_val.shape[0]} ({y_val.mean()*100:.1f}% churn)")
    print(f"Test samples:       {X_test.shape[0]} ({y_test.mean()*100:.1f}% churn)\n")

    # 3. Preprocessing pipeline with leak-proof SimpleImputer
    num_features = ['tenure', 'MonthlyCharges', 'TotalCharges']
    cat_features = [col for col in X.columns if col not in num_features]

    num_pipeline = Pipeline([
        ('imputer', SimpleImputer(strategy='constant', fill_value=0.0)),
        ('scaler', StandardScaler())
    ])

    transformer = ColumnTransformer([
        ('num', num_pipeline, num_features),
        ('cat', OneHotEncoder(drop='first', sparse_output=False, handle_unknown='ignore'), cat_features)
    ])

    # 4. Train baseline Logistic Regression
    model = Pipeline([
        ('prep', transformer),
        ('clf', LogisticRegression(max_iter=1000, random_state=42))
    ])

    print("Fitting Logistic Regression model...")
    model.fit(X_train, y_train)

    val_probs = model.predict_proba(X_val)[:, 1]
    test_probs = model.predict_proba(X_test)[:, 1]

    val_roc = roc_auc_score(y_val, val_probs)
    val_pr = average_precision_score(y_val, val_probs)
    test_roc = roc_auc_score(y_test, test_probs)
    test_pr = average_precision_score(y_test, test_probs)

    print(f"Validation ROC-AUC: {val_roc:.4f} | PR-AUC: {val_pr:.4f}")
    print(f"Test ROC-AUC:       {test_roc:.4f} | PR-AUC: {test_pr:.4f}\n")

    # 5. Threshold search on validation split (grid from 0.01 to 0.99)
    threshold_grid = np.linspace(0.01, 0.99, 99)
    val_records = [get_metrics_at_threshold(y_val, val_probs, t) for t in threshold_grid]
    val_df = pd.DataFrame(val_records)

    # Strategy 1: Default threshold 0.50
    t_default = 0.50

    # Strategy 2: Best F1 threshold
    t_f1 = val_df.loc[val_df['f1'].idxmax(), 'threshold']

    # Strategy 3: Recall constraint (Recall >= 80% with highest precision)
    high_recall = val_df[val_df['recall'] >= 0.80]
    t_recall = high_recall.sort_values(by='precision', ascending=False).iloc[0]['threshold']

    # Strategy 4: Cost optimal threshold (empirical validation minimum)
    t_cost = val_df.loc[val_df['cost'].idxmin(), 'threshold']

    # Strategy 5: Theoretical Bayes-Optimal threshold (Elkan, 2001)
    # tau* = (C_FP - C_TN) / ((C_FP - C_TN) + (C_FN - C_TP))
    t_bayes = (COST_FP - COST_TN) / ((COST_FP - COST_TN) + (COST_FN - COST_TP))

    strategies = {
        'Default (0.50)': t_default,
        'Alternative Low (0.30)': 0.30,
        'Alternative High (0.70)': 0.70,
        'Max F1 Score': t_f1,
        'Recall >= 80% Constraint': t_recall,
        'Empirical Cost Optimal': t_cost,
        f'Theoretical Bayes ({t_bayes:.3f})': t_bayes
    }

    print("--- Validation Threshold Selection ---")
    for name, th in strategies.items():
        res = get_metrics_at_threshold(y_val, val_probs, th)
        print(f"{name:<30} (th={th:.3f}) -> F1: {res['f1']:.3f}, Recall: {res['recall']:.3f}, Precision: {res['precision']:.3f}, Cost: ${res['cost']:,.0f}")

    # 6. Evaluate chosen thresholds on Test set
    print("\n--- Final Test Set Results ---")
    test_records = []
    for name, th in strategies.items():
        res = get_metrics_at_threshold(y_test, test_probs, th)
        res['Strategy'] = name
        test_records.append(res)

    test_df = pd.DataFrame(test_records)[[
        'Strategy', 'threshold', 'accuracy', 'balanced_accuracy',
        'precision', 'recall', 'specificity', 'f1', 'mcc',
        'cost', 'cost_per_customer', 'tp', 'fp', 'tn', 'fn'
    ]]

    print(test_df.to_string(index=False))
    
    test_csv = os.path.join(OUTPUT_DIR, "test_threshold_comparison.csv")
    test_df.to_csv(test_csv, index=False)
    print(f"\nSaved test results to {test_csv}")

    base_cost = test_df.loc[test_df['Strategy'] == 'Default (0.50)', 'cost'].values[0]
    opt_cost = test_df.loc[test_df['Strategy'] == 'Empirical Cost Optimal', 'cost'].values[0]
    bayes_cost = test_df.loc[test_df['Strategy'].str.startswith('Theoretical Bayes'), 'cost'].values[0]
    print(f"Cost saving (Empirical Optimal {t_cost:.2f} vs Default 0.50): ${base_cost - opt_cost:,.2f} ({(base_cost - opt_cost)/base_cost*100:.1f}%)")
    print(f"Cost saving (Theoretical Bayes {t_bayes:.3f} vs Default 0.50): ${base_cost - bayes_cost:,.2f} ({(base_cost - bayes_cost)/base_cost*100:.1f}%)")
    print(f"Cost difference (Theoretical vs Empirical): ${bayes_cost - opt_cost:+,.2f} ({(bayes_cost - opt_cost)/opt_cost*100:+.2f}%)\n")

    # Multi-split stability analysis (30 random seeds)
    print("--- Multi-Split Stability Analysis (30 Random Seeds) ---")
    seeds = range(1, 31)
    stability_taus = []
    stability_test_costs_emp = []
    stability_test_costs_bayes = []
    stability_test_costs_def = []

    for s in seeds:
        X_tr_val, X_te, y_tr_val, y_te = train_test_split(X, y, test_size=0.20, random_state=s, stratify=y)
        X_tr, X_va, y_tr, y_va = train_test_split(X_tr_val, y_tr_val, test_size=0.25, random_state=s, stratify=y_tr_val)
        
        m_seed = Pipeline([('prep', clone(transformer)), ('clf', LogisticRegression(max_iter=1000, random_state=s))])
        m_seed.fit(X_tr, y_tr)
        
        va_p = m_seed.predict_proba(X_va)[:, 1]
        te_p = m_seed.predict_proba(X_te)[:, 1]
        
        va_costs = [calculate_cost(y_va, (va_p >= t).astype(int))[0] for t in threshold_grid]
        best_t_seed = threshold_grid[np.argmin(va_costs)]
        stability_taus.append(best_t_seed)
        
        stability_test_costs_emp.append(calculate_cost(y_te, (te_p >= best_t_seed).astype(int))[0])
        stability_test_costs_bayes.append(calculate_cost(y_te, (te_p >= t_bayes).astype(int))[0])
        stability_test_costs_def.append(calculate_cost(y_te, (te_p >= 0.50).astype(int))[0])

    diff_costs = np.array(stability_test_costs_emp) - np.array(stability_test_costs_bayes)

    print(f"Selected threshold (tau) distribution across {len(seeds)} splits:")
    print(f"  Mean:   {np.mean(stability_taus):.4f} +/- {np.std(stability_taus):.4f}")
    print(f"  Median: {np.median(stability_taus):.4f}")
    print(f"  Range:  [{np.min(stability_taus):.2f}, {np.max(stability_taus):.2f}] (10th-90th pct: [{np.percentile(stability_taus, 10):.2f}, {np.percentile(stability_taus, 90):.2f}])")
    print(f"Out-of-sample Test Cost across {len(seeds)} splits:")
    print(f"  Empirical tau:       ${np.mean(stability_test_costs_emp):,.0f} +/- ${np.std(stability_test_costs_emp):,.0f}")
    print(f"  Theoretical (0.101): ${np.mean(stability_test_costs_bayes):,.0f} +/- ${np.std(stability_test_costs_bayes):,.0f}")
    print(f"  Default (0.50):      ${np.mean(stability_test_costs_def):,.0f} +/- ${np.std(stability_test_costs_def):,.0f}")
    print(f"  Paired Cost Diff (Emp - Bayes): ${diff_costs.mean():+,.2f} +/- ${diff_costs.std():,.2f}")
    print(f"  * Note: Repeated random splits share sample overlap, so empirical variance is moderately understated.\n")

    # 7. Generate Evaluation Plots
    print("\nSaving evaluation plots...")

    # Compute 5% cost plateau dynamically on validation set
    plateau = val_df[val_df['cost'] <= val_df['cost'].min() * 1.05]
    t_lo, t_hi = plateau['threshold'].min(), plateau['threshold'].max()
    print(f"5% Cost Plateau range: [{t_lo:.2f}, {t_hi:.2f}] (Min Cost: ${val_df['cost'].min():,.0f}, 5% Ceiling: ${val_df['cost'].min() * 1.05:,.0f})")

    # Figure 1: Metrics & Cost vs Threshold
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 8), sharex=True)

    ax1.plot(val_df['threshold'], val_df['precision'], label='Precision', lw=2)
    ax1.plot(val_df['threshold'], val_df['recall'], label='Recall', lw=2)
    ax1.plot(val_df['threshold'], val_df['f1'], label='F1-Score', lw=2)
    ax1.plot(val_df['threshold'], val_df['balanced_accuracy'], label='Balanced Accuracy', linestyle='--', lw=1.5)
    ax1.axvline(t_default, color='gray', linestyle=':', label='Default 0.50')
    ax1.axvline(t_f1, color='green', linestyle='--', label=f'Max F1 ({t_f1:.2f})')
    ax1.axvline(t_cost, color='red', linestyle='-.', label=f'Empirical Min ({t_cost:.2f})')
    ax1.axvline(t_bayes, color='purple', linestyle=':', label=f'Theoretical Bayes ({t_bayes:.2f})')
    ax1.set_ylabel('Metric Score')
    ax1.set_title('Validation Metrics vs. Decision Threshold')
    ax1.legend(loc='lower left')

    ax2.plot(val_df['threshold'], val_df['cost'], color='crimson', lw=2, label='Total Expected Cost ($)')
    ax2.axvspan(t_lo, t_hi, color='lightgray', alpha=0.35, label=f'5% Cost Plateau ([{t_lo:.2f}, {t_hi:.2f}])')
    ax2.axvline(t_cost, color='red', linestyle='-.', label=f'Empirical Min ({t_cost:.2f})')
    ax2.axvline(t_bayes, color='purple', linestyle=':', label=f'Theoretical Bayes ({t_bayes:.2f})')
    ax2.set_xlabel('Decision Threshold')
    ax2.set_ylabel('Total Cost ($)')
    ax2.set_title(f'Business Cost Curve across Thresholds (5% Plateau: [{t_lo:.2f}, {t_hi:.2f}])')
    ax2.legend(loc='upper right')

    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, "fig1_metrics_and_cost_vs_threshold.png"), dpi=200)
    plt.close()

    # Figure 2: ROC and PR Curves
    fpr, tpr, _ = roc_curve(y_test, test_probs)
    prec, rec, _ = precision_recall_curve(y_test, test_probs)

    fig, (ax_roc, ax_pr) = plt.subplots(1, 2, figsize=(12, 5))

    ax_roc.plot(fpr, tpr, label=f'Logistic Regression (AUC = {test_roc:.3f})', lw=2)
    ax_roc.plot([0, 1], [0, 1], 'k--', alpha=0.5, label='Random Chance')

    for name, th, col, marker in [('Default 0.50', t_default, 'black', 'o'), ('F1-Opt', t_f1, 'green', 's'), ('Emp-Opt', t_cost, 'red', '^'), ('Theo-Bayes', t_bayes, 'purple', 'D')]:
        r = get_metrics_at_threshold(y_test, test_probs, th)
        fpr_pt = r['fp'] / (r['fp'] + r['tn'])
        tpr_pt = r['tp'] / (r['tp'] + r['fn'])
        ax_roc.scatter([fpr_pt], [tpr_pt], color=col, s=70, zorder=5, label=f'{name} ({th:.2f})')

    ax_roc.set_xlabel('False Positive Rate (1 - Specificity)')
    ax_roc.set_ylabel('True Positive Rate (Recall)')
    ax_roc.set_title('ROC Curve (Test Data)')
    ax_roc.legend(loc='lower right')

    ax_pr.plot(rec, prec, color='darkorange', label=f'PR Curve (AP = {test_pr:.3f})', lw=2)
    ax_pr.axhline(y_test.mean(), color='k', linestyle='--', alpha=0.5, label=f'Baseline ({y_test.mean():.2f})')

    for name, th, col, marker in [('Default 0.50', t_default, 'black', 'o'), ('F1-Opt', t_f1, 'green', 's'), ('Emp-Opt', t_cost, 'red', '^'), ('Theo-Bayes', t_bayes, 'purple', 'D')]:
        r = get_metrics_at_threshold(y_test, test_probs, th)
        ax_pr.scatter([r['recall']], [r['precision']], color=col, s=70, zorder=5, label=f'{name} ({th:.2f})')

    ax_pr.set_xlabel('Recall')
    ax_pr.set_ylabel('Precision')
    ax_pr.set_title('Precision-Recall Curve (Test Data)')
    ax_pr.legend(loc='upper right')

    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, "fig2_roc_and_pr_curves.png"), dpi=200)
    plt.close()

    # Figure 3: Confusion matrices
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.5))

    matrix_configs = [
        ('Default (0.50)', t_default),
        (f'Empirical Min ({t_cost:.2f})', t_cost),
        (f'Theoretical Bayes ({t_bayes:.2f})', t_bayes)
    ]

    for ax, (title, th) in zip(axes, matrix_configs):
        r = get_metrics_at_threshold(y_test, test_probs, th)
        cm = np.array([[r['tn'], r['fp']], [r['fn'], r['tp']]])
        sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', ax=ax, cbar=False,
                    xticklabels=['Pred Stay', 'Pred Churn'],
                    yticklabels=['Actual Stay', 'Actual Churn'])
        ax.set_title(f"{title}\nRecall: {r['recall']:.2f} | Precision: {r['precision']:.2f}\nCost: ${r['cost']:,.0f}")
        ax.set_xlabel('Predicted')
        ax.set_ylabel('Actual')

    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, "fig3_confusion_matrices_comparison.png"), dpi=200)
    plt.close()

    print("Plots saved in output_results/\n")


if __name__ == '__main__':
    main()
