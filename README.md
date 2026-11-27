python -m streamlit run app.py
# Decision Threshold Optimization for Imbalanced Customer Churn Classification

**Course:** B.Tech Third Year — Machine Learning Laboratory (Project 7)  
**Student:** Ved Tamhanekar  
**Dataset:** Telco Customer Churn (IBM Community)  

---

## Overview

In binary classification for customer churn, standard scikit-learn models classify an instance as positive if the predicted probability $P(Y=1|X) \ge 0.50$. However, this default threshold assumes:
1. The dataset is balanced (50:50).
2. The cost of a False Negative (missing a churner) is equal to the cost of a False Positive (false alarm).

In the Telco Churn dataset, only **26.54%** of customers churn. Furthermore, missing a customer who leaves costs approximately **$500** in lost lifetime value, while giving an unnecessary promotional discount to a loyal customer costs only **$45**. 

This project explores how tuning the classification decision threshold $\tau \in [0.01, 0.99]$ on validation data aligns the model with business costs and improves churn detection without retraining.

---

## Project Structure

```text
telco_churn_threshold/
├── app.py                                   # Interactive Streamlit Web Application
├── index.html                               # Standalone Zero-Dependency Web Dashboard (HTML5/Tailwind/Chart.js)
├── build_html_dashboard.py                  # Generator script for standalone web dashboard
├── web_data.json                            # Test set inference data for web simulation
├── README.md                                # Project summary and instructions
├── requirements.txt                         # Dependencies
├── Telco-Customer-Churn.csv                 # Raw dataset (7,043 rows, 21 columns)
├── telco_churn_threshold.ipynb              # Complete Jupyter Notebook
├── eda_analysis.py                          # Exploratory Data Analysis script
├── churn_threshold_analysis.py              # Preprocessing, modeling and threshold tuning script
└── output_results/                          # Generated plots and evaluation tables
    ├── eda_fig1_class_balance.png           # Churn class distribution
    ├── eda_fig2_numerical_distributions.png # Distributions of tenure and charges
    ├── eda_fig3_categorical_drivers.png     # Churn rates by contract, internet, payment
    ├── eda_fig4_correlation_heatmap.png     # Correlation heatmap
    ├── eda_dataset_schema.csv               # Dataset schema and sample values
    ├── fig1_metrics_and_cost_vs_threshold.png # Validation metrics & cost curves
    ├── fig2_roc_and_pr_curves.png           # Test ROC and Precision-Recall curves
    ├── fig3_confusion_matrices_comparison.png # Confusion matrices comparison
    └── test_threshold_comparison.csv        # Metrics summary on test set
```

---

## Setup and Reproduction

### 1. Requirements
Python 3.10+ with standard scientific libraries:
```bash
pip install -r requirements.txt
```

### 2. Run Exploratory Data Analysis
```bash
python eda_analysis.py
```
This generates the four EDA figures and the dataset schema CSV in `output_results/`.

### 3. Run Pipeline and Threshold Search
```bash
python churn_threshold_analysis.py
```
This runs the stratified 60-20-20 split, trains the Logistic Regression baseline, conducts the 99-threshold validation grid search, evaluates the selected thresholds on the test set, and saves `output_results/test_threshold_comparison.csv` along with figures 1, 2, and 3.

### 4. Interactive Notebook
To run or inspect the workflow step-by-step, open `telco_churn_threshold.ipynb` in VS Code or Jupyter Notebook.

### 5. Launch the Interactive Web Apps
You have two easy ways to use and showcase the web interface:

* **Option A: Python Streamlit Application (Recommended for ML demos & viva):**
  ```bash
  streamlit run app.py
  ```
  Opens a full-featured dashboard with live probability inference, customer risk scoring, dynamic threshold sliders, and odds ratio charts.

* **Option B: Standalone Web Dashboard (Zero installation):**
  Double-click `index.html` or open it directly in Chrome, Edge, or Firefox. It runs locally in any browser with instant slider response and Chart.js visualizations, without requiring a Python server. You can also host it directly on GitHub Pages.

---

## Experimental Results (Held-Out Test Set)

The candidate thresholds were selected strictly on the 20% validation split and evaluated on the 20% unseen test split ($N=1,409$, with 374 actual churners and 1,035 retained customers):

| Strategy | Threshold $\tau$ | Accuracy | Precision | Recall | Specificity | $F_1$-Score | MCC | Total Cost | Missed Churners | Total Contacted |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Default Baseline** | 0.50 | 80.2% | 65.1% | 54.8% | 89.4% | 0.595 | 0.468 | $109,950 | 169 | 315 |
| **Alternative High** | 0.70 | 76.1% | 71.8% | 16.3% | 97.7% | 0.266 | 0.259 | $163,680 | 313 | 85 |
| **Max $F_1$ Score** | 0.38 | 77.6% | 56.4% | 68.7% | 80.8% | 0.619 | 0.467 | $93,155 | 117 | 456 |
| **Alternative Low** | 0.30 | 75.4% | 52.6% | 75.7% | 75.4% | 0.621 | 0.464 | $85,275 | 91 | 538 |
| **Recall $\ge 80\%$** | 0.25 | 73.8% | 50.4% | 80.7% | 71.3% | 0.621 | 0.465 | $79,565 | 72 | 599 |
| **Empirical Cost-Optimal** | **0.06** | 55.2% | 37.0% | **97.6%** | 39.9% | 0.536 | 0.361 | **$68,990** | **9** | **987** |
| **Theoretical Bayes (Recommended)** | **0.10** | **62.5%** | **41.0%** | **94.4%** | **51.0%** | **0.572** | **0.411** | **$68,615** | **21** | **860** |

---

## Key Observations

1. **Default Threshold Fails on Churn:** The default 0.50 threshold reports an apparently respectable 80.2% accuracy, but it misses **169 out of 374 churners** (45.2% false negative rate), resulting in high financial losses ($109,950).
2. **Operational Deployment Recommendation ($\tau^* = 0.10$):** We recommend deploying Elkan's theoretical Bayes-optimal threshold ($\tau^* = \frac{45}{445} \approx 0.101$): it slashes missed churners by **87.6%** (from 169 down to 21), contacts **860 customers** (saving 127 unnecessary interventions compared to $\tau = 0.06$), and reduces test cost from **$109,950 down to $68,615** (saving **$41,335 or 37.6%**).
3. **Empirical Cost-Optimal Alternative ($\tau = 0.06$):** For teams prioritizing absolute churner recall regardless of outreach volume, $\tau = 0.06$ eliminates **94.7% of missed churners** (down to 9) for a comparable $68,990 test cost ($40,960 savings).
4. **Validation Plateau & Stability:** Validation costs form a **5% plateau across $\tau \in [0.04, 0.16]$** ($4.4\%$ cost difference between 0.06 and 0.101). A 30-seed repeated split stability analysis shows the empirical validation threshold distribution ($\mu = 0.0997 \pm 0.0324$) **is consistent with** the theoretical Bayes threshold, with theoretical Bayes saving an average of **+$372.00 (std: $991.45)** per split on a paired comparison. Note that because repeated splits share sample overlap, the reported spread is moderately understated (Nadeau & Bengio, 2003).
5. **Operational Capacity Trade-Off:** For organizations facing call-center staffing caps, the **Recall $\ge 80\%$ threshold ($\tau = 0.25$)** captures 80.7% of churners while producing only 297 false alarms, delivering **$30,385 in net savings**.
