# Machine Learning Lab - Project 7
# Exploratory Data Analysis (EDA)
# Dataset: Telco Customer Churn
# Student: Ved Tamhanekar

import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

sns.set_theme(style="whitegrid", palette="muted")
plt.rcParams.update({'font.sans-serif': 'DejaVu Sans', 'font.size': 11})

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "Telco-Customer-Churn.csv")
OUTPUT_DIR = os.path.join(BASE_DIR, "output_results")
os.makedirs(OUTPUT_DIR, exist_ok=True)


def load_and_clean():
    df = pd.read_csv(DATA_FILE)
    if 'customerID' in df.columns:
        df = df.drop(columns=['customerID'])
    
    # TotalCharges has blank spaces for new users (tenure = 0)
    df['TotalCharges'] = df['TotalCharges'].replace(r'^\s*$', np.nan, regex=True)
    df['TotalCharges'] = pd.to_numeric(df['TotalCharges'])
    df['TotalCharges'] = df['TotalCharges'].fillna(df['TotalCharges'].median())
    
    # Map target variable
    df['Churn_Numeric'] = df['Churn'].map({'Yes': 1, 'No': 0})
    return df


def plot_class_balance(df):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    
    counts = df['Churn'].value_counts()
    percentages = df['Churn'].value_counts(normalize=True) * 100
    
    # Bar plot
    bars = ax1.bar(counts.index, counts.values, color=['#4C72B0', '#DD8452'], width=0.55, edgecolor='black', alpha=0.85)
    for bar, pct in zip(bars, percentages.values):
        height = bar.get_height()
        ax1.annotate(f'{height:,}\n({pct:.1f}%)',
                     xy=(bar.get_x() + bar.get_width() / 2, height),
                     xytext=(0, 4), textcoords="offset points",
                     ha='center', va='bottom', fontweight='bold', fontsize=11)
    
    ax1.set_title("Customer Churn Distribution", fontsize=12, fontweight='bold')
    ax1.set_xlabel("Churn Status")
    ax1.set_ylabel("Customer Count")
    ax1.set_ylim(0, max(counts.values) * 1.18)
    
    # Pie chart
    wedges, texts, autotexts = ax2.pie(
        counts.values,
        labels=['Retained (No)', 'Churned (Yes)'],
        autopct='%1.1f%%',
        startangle=140,
        colors=['#4C72B0', '#DD8452'],
        wedgeprops=dict(width=0.45, edgecolor='white', linewidth=2),
        textprops={'fontsize': 11}
    )
    for autotext in autotexts:
        autotext.set_fontweight('bold')
        autotext.set_color('white')
        
    ax2.set_title(f"Class Imbalance Ratio ~ 2.76 : 1\n(Minority Class = {percentages['Yes']:.1f}%)",
                  fontsize=12, fontweight='bold')
    
    plt.suptitle("EDA Figure 1: Target Class Balance", fontsize=13, fontweight='bold', y=1.02)
    plt.tight_layout()
    path = os.path.join(OUTPUT_DIR, "eda_fig1_class_balance.png")
    plt.savefig(path, dpi=200, bbox_inches='tight')
    plt.close()
    print(f"Saved: {path}")


def plot_numerical_distributions(df):
    fig, axes = plt.subplots(1, 3, figsize=(16, 5))
    
    features = [
        ('tenure', 'Customer Tenure (Months)'),
        ('MonthlyCharges', 'Monthly Charges ($)'),
        ('TotalCharges', 'Total Charges ($)')
    ]
    
    for ax, (col, title) in zip(axes, features):
        sns.kdeplot(data=df[df['Churn'] == 'No'], x=col, label='Retained',
                    fill=True, common_norm=False, alpha=0.35, color='#4C72B0', lw=2, ax=ax)
        sns.kdeplot(data=df[df['Churn'] == 'Yes'], x=col, label='Churned',
                    fill=True, common_norm=False, alpha=0.45, color='#DD8452', lw=2, ax=ax)
        ax.set_title(f"{title} by Churn", fontsize=11, fontweight='bold')
        ax.set_xlabel(title)
        ax.set_ylabel("Density")
        ax.legend(title="Status", loc="upper right")
        
    plt.suptitle("EDA Figure 2: Numerical Distributions by Churn Status", fontsize=13, fontweight='bold', y=1.02)
    plt.tight_layout()
    path = os.path.join(OUTPUT_DIR, "eda_fig2_numerical_distributions.png")
    plt.savefig(path, dpi=200, bbox_inches='tight')
    plt.close()
    print(f"Saved: {path}")


def plot_categorical_drivers(df):
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    cat_cols = ['Contract', 'InternetService', 'PaymentMethod', 'TechSupport']
    
    axes = axes.flatten()
    for ax, col in zip(axes, cat_cols):
        churn_pct = df.groupby(col)['Churn_Numeric'].mean() * 100
        churn_counts = df.groupby(col)['Churn_Numeric'].sum()
        total_counts = df.groupby(col)['Churn_Numeric'].count()
        
        bars = ax.bar(churn_pct.index, churn_pct.values, color='#DD8452', edgecolor='black', alpha=0.85, width=0.55)
        for bar, count, tot in zip(bars, churn_counts, total_counts):
            h = bar.get_height()
            ax.annotate(f'{h:.1f}%\n({count}/{tot})',
                        xy=(bar.get_x() + bar.get_width() / 2, h),
                        xytext=(0, 3), textcoords="offset points",
                        ha='center', va='bottom', fontsize=9.5, fontweight='bold')
            
        ax.set_title(f"Churn Rate by {col}", fontsize=11, fontweight='bold')
        ax.set_ylabel("Churn Rate (%)")
        ax.set_ylim(0, max(churn_pct.values) * 1.25)
        ax.axhline(df['Churn_Numeric'].mean() * 100, color='red', linestyle='--', alpha=0.7, label=f"Avg Churn ({df['Churn_Numeric'].mean()*100:.1f}%)")
        ax.legend(loc='upper right', fontsize=9)
        ax.tick_params(axis='x', rotation=15)
        
    plt.suptitle("EDA Figure 3: Churn Rate Across Key Categorical Features", fontsize=13, fontweight='bold', y=1.01)
    plt.tight_layout()
    path = os.path.join(OUTPUT_DIR, "eda_fig3_categorical_drivers.png")
    plt.savefig(path, dpi=200, bbox_inches='tight')
    plt.close()
    print(f"Saved: {path}")


def plot_correlation_heatmap(df):
    plt.figure(figsize=(8, 6))
    num_df = df[['tenure', 'MonthlyCharges', 'TotalCharges', 'Churn_Numeric']].copy()
    num_df = num_df.rename(columns={'Churn_Numeric': 'Churn'})
    corr = num_df.corr()
    
    mask = np.triu(np.ones_like(corr, dtype=bool))
    sns.heatmap(corr, annot=True, fmt=".3f", cmap="vlag", vmin=-1, vmax=1,
                linewidths=1, linecolor='white', square=True, cbar_kws={"shrink": 0.8})
    plt.title("EDA Figure 4: Numerical Feature Correlation Heatmap", fontsize=12, fontweight='bold', pad=12)
    plt.tight_layout()
    path = os.path.join(OUTPUT_DIR, "eda_fig4_correlation_heatmap.png")
    plt.savefig(path, dpi=200, bbox_inches='tight')
    plt.close()
    print(f"Saved: {path}")


def generate_dataset_summary_table(df):
    summary_data = []
    for col in df.columns:
        if col == 'Churn_Numeric':
            continue
        n_missing = df[col].isna().sum()
        dtype = str(df[col].dtype)
        unique_vals = df[col].nunique()
        sample_vals = str(list(df[col].dropna().unique()[:3]))
        summary_data.append({
            'Feature': col,
            'Data Type': dtype,
            'Missing': n_missing,
            'Unique Count': unique_vals,
            'Sample Values': sample_vals
        })
    summary_df = pd.DataFrame(summary_data)
    csv_path = os.path.join(OUTPUT_DIR, "eda_dataset_schema.csv")
    summary_df.to_csv(csv_path, index=False)
    print(f"Saved schema table to: {csv_path}")


def main():
    print("Running Exploratory Data Analysis...")
    df = load_and_clean()
    plot_class_balance(df)
    plot_numerical_distributions(df)
    plot_categorical_drivers(df)
    plot_correlation_heatmap(df)
    generate_dataset_summary_table(df)
    print("EDA completed successfully.")


if __name__ == '__main__':
    main()
