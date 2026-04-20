"""
Benchmark.py
This script is used to benchmark different machine learning models 
(Logistic Regression, Decision Tree, Random Forest) on global health statistics 
data to compare their accuracy, recall, and F1-score.
"""
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.multioutput import MultiOutputClassifier
from sklearn.metrics import accuracy_score, recall_score, f1_score
import warnings

# Ignore warnings for clean output
warnings.filterwarnings('ignore')

def main():
    print("Loading data for Benchmarking...")
    try:
        # Load a random sample to ensure the benchmark finishes in reasonable time
        df = pd.read_csv('Data File/Global_Health_Statistics.csv').sample(n=10000, random_state=42)
    except FileNotFoundError:
        print("Error: Could not find 'Data File/Global_Health_Statistics.csv'. Please make sure the data file exists.")
        return
    
    # Target and Feature selection
    target_cols = [
        'Incidence Rate (%)', 
        'Average Treatment Cost (USD)', 
        'Recovery Rate (%)', 
        'Improvement in 5 Years (%)',
        'DALYs'
    ]
    
    drop_cols = target_cols + ['Population Affected', 'Hospital Beds per 1000', 'Per Capita Income (USD)']
    feature_cols = [col for col in df.columns if col not in drop_cols]
    
    X = df[feature_cols].copy()
    y = df[target_cols].copy()
    
    # Preprocessing Categorical columns
    categorical_cols = X.select_dtypes(include=['object']).columns
    for col in categorical_cols:
         le = LabelEncoder()
         X[col] = le.fit_transform(X[col].astype(str))
    
    X.fillna(0, inplace=True)
    y.fillna(0, inplace=True)

    # Convert all targeted outputs into categorical/binary (>= median -> 1, < median -> 0)
    # This enables Logistic Regression and true Classification Metrics
    y_binary = pd.DataFrame()
    for col in target_cols:
        median_val = y[col].median()
        y_binary[col] = (y[col] >= median_val).astype(int)

    X_train, X_test, y_train, y_test = train_test_split(X, y_binary, test_size=0.2, random_state=42)
    
    # Scale data (Important for Logistic Regression convergence and performance)
    scaler = StandardScaler()
    X_train = scaler.fit_transform(X_train)
    X_test = scaler.transform(X_test)

    # Dictionary of algorithms to benchmark
    models = {
        "Logistic Regression": MultiOutputClassifier(LogisticRegression(max_iter=1000)),
        "Decision Tree": MultiOutputClassifier(DecisionTreeClassifier(random_state=42)),
        "Random Forest": MultiOutputClassifier(RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1))
    }

    print("\nStarting Benchamarks...\nWait while models are trained...\n")
    print("="*65)
    print(f"{'Algorithm':<25} | {'Overall Accuracy':<15} | {'Recall':<10} | {'F1-Score':<10}")
    print("="*65)

    y_test_arr = np.array(y_test)
    y_test_flat = y_test_arr.flatten()

    for name, model in models.items():
        # Train model
        model.fit(X_train, y_train)
        
        # Predict
        y_pred = model.predict(X_test)
        y_pred_flat = np.array(y_pred).flatten()
        
        # Calculate overall metrics
        acc = accuracy_score(y_test_flat, y_pred_flat)
        rec = recall_score(y_test_flat, y_pred_flat, zero_division=0)
        f1 = f1_score(y_test_flat, y_pred_flat, zero_division=0)
        
        print(f"{name:<25} | {acc:<15.4f} | {rec:<10.4f} | {f1:<10.4f}")
    
    print("="*65)

if __name__ == '__main__':
    main()
