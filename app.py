import os
import numpy as np
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    confusion_matrix, precision_score, recall_score, f1_score,
    accuracy_score, balanced_accuracy_score, matthews_corrcoef,
    roc_curve, precision_recall_curve, roc_auc_score, average_precision_score
)

# -----------------------------------------------------------------------------
# Page Configuration & Styling
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="Telco Churn Cost & Threshold Optimizer",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .metric-card {
        background-color: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        padding: 16px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    }
    .metric-value {
        font-size: 1.8rem;
        font-weight: 700;
        color: #1e293b;
        margin-bottom: 4px;
    }
    .metric-label {
        font-size: 0.85rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #64748b;
        font-weight: 600;
    }
    .metric-delta {
        font-size: 0.9rem;
        font-weight: 600;
    }
    .positive-delta { color: #16a34a; }
    .negative-delta { color: #dc2626; }
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        padding: 10px 20px;
        border-radius: 6px;
    }
</style>
""", unsafe_allow_html=True)


# -----------------------------------------------------------------------------
# Data Loading & Pipeline Model Caching
# -----------------------------------------------------------------------------
@st.cache_resource
def load_and_train_pipeline():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_file = os.path.join(base_dir, "Telco-Customer-Churn.csv")
    
    df = pd.read_csv(data_file)
    if 'customerID' in df.columns:
        df = df.drop(columns=['customerID'])
        
    df['TotalCharges'] = pd.to_numeric(df['TotalCharges'].replace(r'^\s*$', np.nan, regex=True))
    df['Churn'] = df['Churn'].map({'Yes': 1, 'No': 0})
    
    X = df.drop(columns=['Churn'])
    y = df['Churn']
    
    # 60-20-20 Stratified split (same seed as experiment)
    X_train_val, X_test, y_train_val, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )
    X_train, X_val, y_train, y_val = train_test_split(
        X_train_val, y_train_val, test_size=0.25, random_state=42, stratify=y_train_val
    )
    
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
    
    model = Pipeline([
        ('prep', transformer),
        ('clf', LogisticRegression(max_iter=1000, random_state=42))
    ])
    model.fit(X_train, y_train)
    
    val_probs = model.predict_proba(X_val)[:, 1]
    test_probs = model.predict_proba(X_test)[:, 1]
    
    # Extract feature importance (odds ratios)
    cat_encoder = model.named_steps['prep'].named_transformers_['cat']
    encoded_cat_names = cat_encoder.get_feature_names_out(cat_features).tolist()
    all_features = num_features + encoded_cat_names
    coefficients = model.named_steps['clf'].coef_[0]
    
    coef_df = pd.DataFrame({
        'Feature': all_features,
        'Coefficient': coefficients,
        'Odds_Ratio': np.exp(coefficients)
    }).sort_values(by='Coefficient', ascending=False)
    
    return {
        'model': model,
        'X_train': X_train,
        'X_val': X_val,
        'X_test': X_test,
        'y_val': y_val.values,
        'y_test': y_test.values,
        'val_probs': val_probs,
        'test_probs': test_probs,
        'coef_df': coef_df,
        'raw_df': df
    }

data_bundle = load_and_train_pipeline()
y_test = data_bundle['y_test']
test_probs = data_bundle['test_probs']
y_val = data_bundle['y_val']
val_probs = data_bundle['val_probs']
coef_df = data_bundle['coef_df']
model = data_bundle['model']


# -----------------------------------------------------------------------------
# Sidebar: Business Parameters & Controls
# -----------------------------------------------------------------------------
st.sidebar.title("💼 Business Economics")
st.sidebar.markdown("Configure unit costs for customer classification errors:")

cost_fn = st.sidebar.slider(
    "Missed Churner Cost ($C_{FN}$)",
    min_value=100.0, max_value=1000.0, value=500.0, step=25.0,
    help="Loss of Customer Lifetime Value (CLV) when a churner leaves undetected."
)

cost_fp = st.sidebar.slider(
    "False Alarm Cost ($C_{FP}$)",
    min_value=5.0, max_value=150.0, value=45.0, step=5.0,
    help="Cost of unnecessary retention discount given to a customer who wasn't going to leave."
)

cost_tp = st.sidebar.slider(
    "Retained Churner Cost ($C_{TP}$)",
    min_value=20.0, max_value=300.0, value=100.0, step=10.0,
    help="Cost of retention promotion and campaign communication when churner is retained."
)

cost_tn = 0.0  # Retained customer left alone incurs $0

acceptance_rate = st.sidebar.slider(
    "Retention Offer Acceptance Rate",
    min_value=0.20, max_value=1.00, value=1.00, step=0.05,
    help="Fraction of identified churners who accept the offer and stay."
)

# Effective TP and FN adjustment if acceptance rate < 1.0
effective_cost_fn = cost_fn
effective_cost_tp = (acceptance_rate * cost_tp) + ((1.0 - acceptance_rate) * (cost_tp + cost_fn))

# Calculate Theoretical Bayes-Optimal Threshold (Elkan, 2001)
denom = (cost_fp - cost_tn) + (effective_cost_fn - effective_cost_tp)
bayes_tau = (cost_fp - cost_tn) / denom if denom > 0 else 0.50
bayes_tau = float(np.clip(bayes_tau, 0.01, 0.99))

st.sidebar.markdown("---")
st.sidebar.subheader("🎯 Decision Threshold ($\tau$)")

col_btn1, col_btn2 = st.sidebar.columns(2)
if col_btn1.button("Default 0.50"):
    st.session_state['threshold'] = 0.50
if col_btn2.button(f"Bayes-Opt {bayes_tau:.2f}"):
    st.session_state['threshold'] = round(bayes_tau, 2)

col_btn3, col_btn4 = st.sidebar.columns(2)
if col_btn3.button("Max F1 (0.38)"):
    st.session_state['threshold'] = 0.38
if col_btn4.button("Recall ≥ 80% (0.25)"):
    st.session_state['threshold'] = 0.25

if 'threshold' not in st.session_state:
    st.session_state['threshold'] = round(bayes_tau, 2)

tau = st.sidebar.slider(
    "Classification Threshold (τ)",
    min_value=0.01, max_value=0.99,
    value=float(st.session_state['threshold']),
    step=0.01,
    help="Customers with P(Churn) ≥ τ will be classified as Churn and contacted for retention."
)


# -----------------------------------------------------------------------------
# Core Metrics Computation
# -----------------------------------------------------------------------------
def compute_metrics(y_true, probs, threshold, c_fn, c_tp, c_fp, c_tn):
    preds = (probs >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, preds, labels=[0, 1]).ravel()
    total_cost = (fn * c_fn) + (tp * c_tp) + (fp * c_fp) + (tn * c_tn)
    return {
        'threshold': threshold,
        'accuracy': accuracy_score(y_true, preds),
        'precision': precision_score(y_true, preds, zero_division=0),
        'recall': recall_score(y_true, preds, zero_division=0),
        'specificity': tn / (tn + fp) if (tn + fp) > 0 else 0.0,
        'f1': f1_score(y_true, preds, zero_division=0),
        'mcc': matthews_corrcoef(y_true, preds),
        'cost': total_cost,
        'tp': int(tp), 'fp': int(fp), 'tn': int(tn), 'fn': int(fn),
        'contacted': int(tp + fp),
        'total': len(y_true)
    }

current_res = compute_metrics(y_test, test_probs, tau, effective_cost_fn, effective_cost_tp, cost_fp, cost_tn)
default_res = compute_metrics(y_test, test_probs, 0.50, effective_cost_fn, effective_cost_tp, cost_fp, cost_tn)
bayes_res = compute_metrics(y_test, test_probs, bayes_tau, effective_cost_fn, effective_cost_tp, cost_fp, cost_tn)

net_savings = default_res['cost'] - current_res['cost']
pct_savings = (net_savings / default_res['cost']) * 100 if default_res['cost'] > 0 else 0.0


# -----------------------------------------------------------------------------
# Main Dashboard Header & KPI Cards
# -----------------------------------------------------------------------------
st.title("📞 Telco Customer Churn: Cost-Sensitive Threshold Optimizer")
st.markdown("""
Standard machine learning models default to a **0.50 threshold**, assuming false alarms and missed churners carry equal cost. 
This decision simulator optimizes the probability threshold $\\tau$ against real business costs without retraining the model.
""")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">Total Out-of-Sample Cost</div>
        <div class="metric-value">${current_res['cost']:,.0f}</div>
        <div class="metric-delta {'positive-delta' if net_savings >= 0 else 'negative-delta'}">
            {'▼ Saved' if net_savings >= 0 else '▲ Loss'} ${abs(net_savings):,.0f} ({abs(pct_savings):.1f}%)
        </div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">Missed Churners (False Negatives)</div>
        <div class="metric-value">{current_res['fn']} <span style="font-size:1.1rem;color:#64748b;">/ {current_res['fn']+current_res['tp']}</span></div>
        <div class="metric-delta {'positive-delta' if current_res['fn'] < default_res['fn'] else 'negative-delta'}">
            {default_res['fn'] - current_res['fn']:+d} vs Default 0.50 ({default_res['fn']})
        </div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">Customers Contacted</div>
        <div class="metric-value">{current_res['contacted']:,} <span style="font-size:1.1rem;color:#64748b;">({current_res['contacted']/current_res['total']*100:.1f}%)</span></div>
        <div class="metric-delta" style="color:#64748b;">
            Precision: {current_res['precision']*100:.1f}% | Recall: {current_res['recall']*100:.1f}%
        </div>
    </div>
    """, unsafe_allow_html=True)

with col4:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">Bayes-Optimal Threshold</div>
        <div class="metric-value">τ* = {bayes_tau:.3f}</div>
        <div class="metric-delta" style="color:#0284c7;">
            Current Operating τ: <strong>{tau:.2f}</strong>
        </div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)


# -----------------------------------------------------------------------------
# Navigation Tabs
# -----------------------------------------------------------------------------
tabs = st.tabs([
    "🎛️ Cost & Threshold Simulator",
    "📈 Decision Curves & Plateau",
    "👤 Individual Customer Scorer",
    "🧠 Model Feature Drivers",
    "📖 Executive Summary & Viva Defense"
])


# -----------------------------------------------------------------------------
# TAB 1: Cost & Threshold Simulator
# -----------------------------------------------------------------------------
with tabs[0]:
    st.subheader("Financial Impact & Confusion Breakdown")
    
    sim_col1, sim_col2 = st.columns([1, 1])
    
    with sim_col1:
        st.markdown(f"#### Confusion Matrix at $\\tau = {tau:.2f}$ (Test Set $N=1,409$)")
        cm_data = np.array([
            [current_res['tn'], current_res['fp']],
            [current_res['fn'], current_res['tp']]
        ])
        
        fig, ax = plt.subplots(figsize=(6, 4.2))
        sns.heatmap(
            cm_data, annot=True, fmt='d', cmap='Blues', ax=ax, cbar=False,
            annot_kws={'size': 14, 'weight': 'bold'},
            xticklabels=['Pred Stay (0)', 'Pred Churn (1)'],
            yticklabels=['Actual Stay (0)', 'Actual Churn (1)']
        )
        ax.set_ylabel("Ground Truth", fontweight='bold')
        ax.set_xlabel("Predicted Label", fontweight='bold')
        ax.set_title(f"Confusion Matrix (Cost: ${current_res['cost']:,.0f})", fontsize=11, fontweight='bold')
        st.pyplot(fig)
        plt.close()
        
    with sim_col2:
        st.markdown("#### Where Every Dollar Goes")
        cost_fn_total = current_res['fn'] * effective_cost_fn
        cost_tp_total = current_res['tp'] * effective_cost_tp
        cost_fp_total = current_res['fp'] * cost_fp
        
        cost_breakdown_df = pd.DataFrame({
            'Category': ['Missed Churners (FN)', 'Retention Campaign (TP)', 'False Alarms (FP)'],
            'Count': [current_res['fn'], current_res['tp'], current_res['fp']],
            'Unit Cost': [f"${effective_cost_fn:,.0f}", f"${effective_cost_tp:,.0f}", f"${cost_fp:,.0f}"],
            'Subtotal Cost': [cost_fn_total, cost_tp_total, cost_fp_total],
            'Share of Total': [
                f"{cost_fn_total / current_res['cost'] * 100:.1f}%",
                f"{cost_tp_total / current_res['cost'] * 100:.1f}%",
                f"{cost_fp_total / current_res['cost'] * 100:.1f}%"
            ]
        })
        
        st.dataframe(
            cost_breakdown_df.style.format({'Subtotal Cost': '${:,.0f}'}),
            use_container_width=True, hide_index=True
        )
        
        st.markdown(f"""
        > **Elkan's Bayes-Optimal Theorem (2001):**  
        > $$\\tau^* = \\frac{{C_{{FP}} - C_{{TN}}}}{{(C_{{FP}} - C_{{TN}}) + (C_{{FN}} - C_{{TP}})}} = \\frac{{{cost_fp:.0f} - 0}}{{({cost_fp:.0f} - 0) + ({effective_cost_fn:.0f} - {effective_cost_tp:.0f})}} = \\mathbf{{{bayes_tau:.3f}}}$$
        > When probabilities are properly calibrated, choosing $\\tau^*$ minimizes expected business loss without retraining.
        """)
        
    st.markdown("---")
    st.subheader("Strategy Comparison Matrix")
    
    threshold_grid = np.linspace(0.01, 0.99, 99)
    val_costs = [compute_metrics(y_val, val_probs, t, effective_cost_fn, effective_cost_tp, cost_fp, cost_tn)['cost'] for t in threshold_grid]
    t_val_min = threshold_grid[np.argmin(val_costs)]
    
    comp_records = []
    benchmarks = [
        ("Current Selected Threshold", tau),
        ("Default Baseline", 0.50),
        ("Theoretical Bayes-Optimal", bayes_tau),
        ("Empirical Validation Min", t_val_min),
        ("Max F1 Score", 0.38),
        ("Recall ≥ 80% Constraint", 0.25)
    ]
    
    for name, th in benchmarks:
        m = compute_metrics(y_test, test_probs, th, effective_cost_fn, effective_cost_tp, cost_fp, cost_tn)
        savings = default_res['cost'] - m['cost']
        comp_records.append({
            'Strategy': name,
            'Threshold (τ)': f"{th:.2f}",
            'Accuracy': f"{m['accuracy']*100:.1f}%",
            'Precision': f"{m['precision']*100:.1f}%",
            'Recall': f"{m['recall']*100:.1f}%",
            'F1-Score': f"{m['f1']:.3f}",
            'Missed Churners': m['fn'],
            'Contacted': m['contacted'],
            'Total Cost': f"${m['cost']:,.0f}",
            'Net Savings': f"${savings:+,.0f}"
        })
        
    st.dataframe(pd.DataFrame(comp_records), use_container_width=True, hide_index=True)


# -----------------------------------------------------------------------------
# TAB 2: Decision Curves & Plateau
# -----------------------------------------------------------------------------
with tabs[1]:
    st.subheader("Threshold Curves & The 5% Cost Plateau")
    
    # Precompute metrics across thresholds for plotting
    grid_records = [compute_metrics(y_val, val_probs, t, effective_cost_fn, effective_cost_tp, cost_fp, cost_tn) for t in threshold_grid]
    grid_df = pd.DataFrame(grid_records)
    
    min_cost = grid_df['cost'].min()
    plateau = grid_df[grid_df['cost'] <= min_cost * 1.05]
    t_lo, t_hi = plateau['threshold'].min(), plateau['threshold'].max()
    
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 8), sharex=True)
    
    # Top Plot: Classification Metrics
    ax1.plot(grid_df['threshold'], grid_df['precision'], label='Precision', color='#2563eb', lw=2)
    ax1.plot(grid_df['threshold'], grid_df['recall'], label='Recall', color='#16a34a', lw=2)
    ax1.plot(grid_df['threshold'], grid_df['f1'], label='F1-Score', color='#d97706', lw=2)
    ax1.axvline(0.50, color='gray', linestyle=':', label='Default 0.50')
    ax1.axvline(tau, color='crimson', linestyle='-', lw=2, label=f'Current τ = {tau:.2f}')
    ax1.axvline(bayes_tau, color='purple', linestyle='--', label=f'Bayes τ* = {bayes_tau:.2f}')
    ax1.set_ylabel("Metric Value")
    ax1.set_title("Classification Metrics vs. Decision Threshold (Validation Split)")
    ax1.legend(loc='lower left', frameon=True)
    
    # Bottom Plot: Total Cost Curve with 5% Plateau
    ax2.plot(grid_df['threshold'], grid_df['cost'], color='#dc2626', lw=2.5, label='Total Expected Cost ($)')
    ax2.axvspan(t_lo, t_hi, color='#e2e8f0', alpha=0.6, label=f'5% Cost Plateau: [{t_lo:.2f}, {t_hi:.2f}]')
    ax2.axvline(tau, color='crimson', linestyle='-', lw=2, label=f'Current τ = {tau:.2f}')
    ax2.axvline(bayes_tau, color='purple', linestyle='--', label=f'Bayes τ* = {bayes_tau:.2f}')
    ax2.axvline(0.50, color='gray', linestyle=':', label='Default 0.50')
    ax2.set_xlabel("Decision Threshold (τ)")
    ax2.set_ylabel("Expected Cost ($)")
    ax2.set_title(f"Business Cost Curve across Thresholds (Minimum: ${min_cost:,.0f})")
    ax2.legend(loc='upper right', frameon=True)
    
    plt.tight_layout()
    st.pyplot(fig)
    plt.close()
    
    # ROC and PR Curves
    st.markdown("---")
    st.subheader("ROC & Precision-Recall Trajectories (Test Set)")
    
    fpr, tpr, _ = roc_curve(y_test, test_probs)
    prec, rec, _ = precision_recall_curve(y_test, test_probs)
    test_roc_auc = roc_auc_score(y_test, test_probs)
    test_pr_auc = average_precision_score(y_test, test_probs)
    
    fig_roc, (ax_r, ax_p) = plt.subplots(1, 2, figsize=(12, 4.8))
    
    # ROC
    ax_r.plot(fpr, tpr, color='#2563eb', lw=2, label=f'Logistic Regression (AUC = {test_roc_auc:.3f})')
    ax_r.plot([0, 1], [0, 1], 'k--', alpha=0.4, label='Random Chance')
    cur_fpr = current_res['fp'] / (current_res['fp'] + current_res['tn'])
    cur_tpr = current_res['tp'] / (current_res['tp'] + current_res['fn'])
    ax_r.scatter([cur_fpr], [cur_tpr], color='crimson', s=100, zorder=5, label=f'Current τ={tau:.2f}')
    ax_r.set_xlabel("False Positive Rate (1 - Specificity)")
    ax_r.set_ylabel("True Positive Rate (Recall)")
    ax_r.set_title("ROC Curve")
    ax_r.legend(loc='lower right')
    
    # PR
    ax_p.plot(rec, prec, color='#d97706', lw=2, label=f'PR Curve (AP = {test_pr_auc:.3f})')
    ax_p.axhline(y_test.mean(), color='k', linestyle='--', alpha=0.4, label=f'Base Rate ({y_test.mean():.2f})')
    ax_p.scatter([current_res['recall']], [current_res['precision']], color='crimson', s=100, zorder=5, label=f'Current τ={tau:.2f}')
    ax_p.set_xlabel("Recall")
    ax_p.set_ylabel("Precision")
    ax_p.set_title("Precision-Recall Curve")
    ax_p.legend(loc='upper right')
    
    plt.tight_layout()
    st.pyplot(fig_roc)
    plt.close()


# -----------------------------------------------------------------------------
# TAB 3: Individual Customer Risk Scorer
# -----------------------------------------------------------------------------
with tabs[2]:
    st.subheader("Real-Time Customer Churn Risk Scorer")
    st.markdown("Evaluate individual customer profiles and see whether an intervention is triggered under the chosen threshold.")
    
    # Archetype selector
    archetype = st.selectbox(
        "Load a Sample Customer Archetype:",
        [
            "Custom Input",
            "Archetype A: High-Risk Newbie (Month-to-month, Fiber Optic, Electronic Check)",
            "Archetype B: Loyal Long-Tenure Family (Two-year, DSL, Bank Transfer)",
            "Archetype C: Borderline At-Risk Senior (One-year, Fiber Optic, Paperless)"
        ]
    )
    
    # Defaults based on archetype
    if "High-Risk" in archetype:
        default_tenure, default_mc, default_tc = 2, 89.5, 179.0
        default_contract = "Month-to-month"
        default_internet = "Fiber optic"
        default_pay = "Electronic check"
        default_tech = "No"
        default_senior = 0
    elif "Loyal" in archetype:
        default_tenure, default_mc, default_tc = 64, 45.0, 2880.0
        default_contract = "Two year"
        default_internet = "DSL"
        default_pay = "Bank transfer (automatic)"
        default_tech = "Yes"
        default_senior = 0
    elif "Borderline" in archetype:
        default_tenure, default_mc, default_tc = 14, 75.0, 1050.0
        default_contract = "One year"
        default_internet = "Fiber optic"
        default_pay = "Credit card (automatic)"
        default_tech = "No"
        default_senior = 1
    else:
        default_tenure, default_mc, default_tc = 12, 65.0, 780.0
        default_contract = "Month-to-month"
        default_internet = "DSL"
        default_pay = "Electronic check"
        default_tech = "No"
        default_senior = 0
        
    cust_col1, cust_col2, cust_col3 = st.columns(3)
    
    with cust_col1:
        in_tenure = st.number_input("Tenure (months)", min_value=0, max_value=72, value=default_tenure)
        in_mc = st.number_input("Monthly Charges ($)", min_value=18.0, max_value=120.0, value=float(default_mc))
        in_tc = st.number_input("Total Charges ($)", min_value=0.0, max_value=9000.0, value=float(default_tc))
        in_senior = st.selectbox("Senior Citizen", options=[0, 1], index=default_senior, format_func=lambda x: "Yes" if x == 1 else "No")
        
    with cust_col2:
        in_contract = st.selectbox("Contract Type", ["Month-to-month", "One year", "Two year"], index=["Month-to-month", "One year", "Two year"].index(default_contract))
        in_internet = st.selectbox("Internet Service", ["DSL", "Fiber optic", "No"], index=["DSL", "Fiber optic", "No"].index(default_internet))
        in_pay = st.selectbox("Payment Method", [
            "Electronic check", "Mailed check", "Bank transfer (automatic)", "Credit card (automatic)"
        ], index=[
            "Electronic check", "Mailed check", "Bank transfer (automatic)", "Credit card (automatic)"
        ].index(default_pay))
        in_tech = st.selectbox("Tech Support", ["No", "Yes", "No internet service"], index=["No", "Yes", "No internet service"].index(default_tech))
        
    with cust_col3:
        in_partner = st.selectbox("Partner", ["No", "Yes"])
        in_dependents = st.selectbox("Dependents", ["No", "Yes"])
        in_phone = st.selectbox("Phone Service", ["Yes", "No"])
        in_paperless = st.selectbox("Paperless Billing", ["Yes", "No"])
        
    # Build complete customer dataframe
    customer_dict = {
        'gender': 'Male',
        'SeniorCitizen': in_senior,
        'Partner': in_partner,
        'Dependents': in_dependents,
        'tenure': in_tenure,
        'PhoneService': in_phone,
        'MultipleLines': 'No',
        'InternetService': in_internet,
        'OnlineSecurity': 'No',
        'OnlineBackup': 'No',
        'DeviceProtection': 'No',
        'TechSupport': in_tech,
        'StreamingTV': 'No',
        'StreamingMovies': 'No',
        'Contract': in_contract,
        'PaperlessBilling': in_paperless,
        'PaymentMethod': in_pay,
        'MonthlyCharges': in_mc,
        'TotalCharges': in_tc
    }
    customer_df = pd.DataFrame([customer_dict])
    
    pred_prob = model.predict_proba(customer_df)[0, 1]
    is_actionable = pred_prob >= tau
    
    st.markdown("---")
    res_col1, res_col2 = st.columns([1, 1])
    
    with res_col1:
        st.markdown(f"### Predicted Churn Risk: **{pred_prob*100:.1f}%**")
        st.progress(float(pred_prob))
        
        if is_actionable:
            st.error(f"""
            🚨 **INTERVENTION TRIGGERED!**  
            Predicted Probability ({pred_prob:.2f}) $\\ge$ Decision Threshold ($\\tau = {tau:.2f}$).  
            **Action:** Immediately dispatch a personalized **${cost_fp:.0f} retention offer** to protect the ${effective_cost_fn:,.0f} CLV.
            """)
        else:
            st.success(f"""
            ✅ **NO INTERVENTION NEEDED**  
            Predicted Probability ({pred_prob:.2f}) < Decision Threshold ($\\tau = {tau:.2f}$).  
            **Action:** Do not waste marketing spend. Customer is safe under this cost-risk profile.
            """)
            
    with res_col2:
        st.markdown("#### Comparison Across Threshold Policies")
        st.write(f"- Under **Default (0.50)**: {'Intervene 🚨' if pred_prob >= 0.50 else 'Leave alone ✅'}")
        st.write(f"- Under **Theoretical Bayes ({bayes_tau:.2f})**: {'Intervene 🚨' if pred_prob >= bayes_tau else 'Leave alone ✅'}")
        st.write(f"- Under **Max F1 (0.38)**: {'Intervene 🚨' if pred_prob >= 0.38 else 'Leave alone ✅'}")
        st.write(f"- Under **Recall ≥ 80% (0.25)**: {'Intervene 🚨' if pred_prob >= 0.25 else 'Leave alone ✅'}")


# -----------------------------------------------------------------------------
# TAB 4: Model Feature Drivers
# -----------------------------------------------------------------------------
with tabs[3]:
    st.subheader("What Drives Churn in This Dataset?")
    st.markdown("""
    Logistic regression models yield interpretable **Odds Ratios ($e^{\\beta}$)**. An odds ratio $> 1.0$ indicates that the feature increases churn probability, while $< 1.0$ indicates a protective factor.
    """)
    
    top_churn_drivers = coef_df[coef_df['Coefficient'] > 0].head(8)
    top_retention_drivers = coef_df[coef_df['Coefficient'] < 0].tail(8).iloc[::-1]
    
    drv_col1, drv_col2 = st.columns(2)
    
    with drv_col1:
        st.markdown("#### 🚨 Top Risk Drivers (Increases Churn)")
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.barh(top_churn_drivers['Feature'], top_churn_drivers['Odds_Ratio'], color='#ef4444')
        ax.axvline(1.0, color='black', linestyle='--', alpha=0.5)
        ax.set_xlabel("Odds Ratio (Multiplier)")
        ax.set_title("Features Increasing Churn Probability", fontweight='bold')
        ax.invert_yaxis()
        st.pyplot(fig)
        plt.close()
        
    with drv_col2:
        st.markdown("#### 🛡️ Top Protective Drivers (Reduces Churn)")
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.barh(top_retention_drivers['Feature'], top_retention_drivers['Odds_Ratio'], color='#10b981')
        ax.axvline(1.0, color='black', linestyle='--', alpha=0.5)
        ax.set_xlabel("Odds Ratio (Multiplier)")
        ax.set_title("Features Decreasing Churn Probability", fontweight='bold')
        ax.invert_yaxis()
        st.pyplot(fig)
        plt.close()
        
    st.dataframe(coef_df.style.format({'Coefficient': '{:.3f}', 'Odds_Ratio': '{:.3f}'}), use_container_width=True)


# -----------------------------------------------------------------------------
# TAB 5: Executive Summary & Viva Defense
# -----------------------------------------------------------------------------
with tabs[4]:
    st.subheader("Academic Project Overview & Viva Defense Guide")
    
    st.markdown(f"""
    ### 1. The Core Scientific Contribution
    In asymmetric cost classification problems, optimizing the decision threshold is a **zero-retraining post-processing framework** that directly maximizes expected financial return.
    
    * **The Fallacy of Accuracy:** At the default threshold ($\\tau = 0.50$), an 80.2% accuracy model missed **169 out of 374 churners (45.2% false negative rate)**, costing the business **$109,950**.
    * **The Bayes Solution:** Tuning threshold to **$\\tau = {bayes_tau:.2f}$** captures **94.4% of churners** (reducing missed churners from 169 to 21) and delivers **$41,335 in financial savings** ($37.6\\%$ cost reduction) on held-out test data.
    
    ---
    
    ### 2. Frequently Asked Viva Questions:
    
    **Q: Why tune the decision threshold instead of using SMOTE, class weights, or resampling?**  
    *Answer:* Resampling alters class priors and skews probability calibration without guaranteeing alignment with the specific dollar costs of errors. Threshold tuning preserves true posterior probabilities $P(Y=1|X)$ and applies the loss matrix directly at the decision boundary (Elkan, 2001).
    
    **Q: Why does Theoretical Bayes ($\\tau^* = 0.101$) beat Empirical Validation Min ($\\tau = 0.06$) on unseen test data?**  
    *Answer:* Due to the **5% Cost Plateau** ($[0.04, 0.16]$), finite-sample variance on the validation set pushes the empirical point-estimate toward 0.06. However, theoretical Bayes is analytically optimal for well-calibrated probabilities, saves 127 unnecessary interventions, and delivers slightly lower test cost ($68,615 vs $68,990).
    
    **Q: How does this generalize if retention offer acceptance is only 50%?**  
    *Answer:* When acceptance is imperfect, effective $C_{{FN}}$ and $C_{{TP}}$ change, raising the optimal threshold to $\\tau \\approx 0.24$ (as demonstrated in the sidebar slider).
    """)

st.markdown("<br><hr><center style='color:#94a3b8;font-size:0.85rem;'>Developed for B.Tech Machine Learning Laboratory (Project 7) — Telco Customer Churn Decision Threshold Optimization</center>", unsafe_allow_html=True)
