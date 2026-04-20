"""
Metrics.py
This script evaluates the trained multi-output machine learning model 
on test data. It calculates and prints overall regression and classification 
metrics (R^2, MAE, RMSE, Accuracy, Precision, Recall, F1-Score).
"""
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
import joblib
import warnings

# Ignore warnings for clean output
warnings.filterwarnings('ignore')

def main():
    print("Loading data for evaluation...")
    try:
        df = pd.read_csv('Data File/Global_Health_Statistics.csv')
    except FileNotFoundError:
        print("Error: Could not find 'Data File/Global_Health_Statistics.csv'. Please make sure the data file exists.")
        return

    try:
        # Load the saved model and encoders
        bundle = joblib.load('Model/multi_output_model.pkl')
        model = bundle['model']
        label_encoders = bundle['label_encoders']
        feature_cols = bundle['feature_cols']
        target_cols = bundle['target_cols']
    except FileNotFoundError:
        print("Error: Could not find model file. Did you run train_model.py first?")
        return

    # Extract features and targets
    X = df[feature_cols].copy()
    y = df[target_cols].copy()

    # Preprocess categorical features identically to training phase
    for col in label_encoders:
        # We use transform since classes were fitted during training
        if col in X.columns:
            X[col] = label_encoders[col].transform(X[col].astype(str))

    X.fillna(0, inplace=True)
    y.fillna(0, inplace=True)

    # Split using the exact same random state and test setup to ensure we test on same test data
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    print("Making predictions using the test set...")
    y_pred = model.predict(X_test)

    # Variables for overall metrics
    overall_r2 = []
    overall_mae = []
    overall_rmse = []

    overall_acc = []
    overall_prec = []
    overall_rec = []
    overall_f1 = []

    for i, col in enumerate(target_cols):
        y_test_col = y_test[col]
        y_pred_col = y_pred[:, i]
        
        # Regression Metrics
        overall_r2.append(r2_score(y_test_col, y_pred_col))
        overall_mae.append(mean_absolute_error(y_test_col, y_pred_col))
        overall_rmse.append(np.sqrt(mean_squared_error(y_test_col, y_pred_col)))
        
        # Classification Metrics (Derived via median thresholding)
        threshold = y_test_col.median()
        y_test_bin = (y_test_col >= threshold).astype(int)
        y_pred_bin = (y_pred_col >= threshold).astype(int)
        
        overall_acc.append(accuracy_score(y_test_bin, y_pred_bin))
        overall_prec.append(precision_score(y_test_bin, y_pred_bin, zero_division=0))
        overall_rec.append(recall_score(y_test_bin, y_pred_bin, zero_division=0))
        overall_f1.append(f1_score(y_test_bin, y_pred_bin, zero_division=0))

    # ==========================================
    # PRINT ONLY THE OVERALL PERFORMANCE
    # ==========================================
    print("\n" + "="*50)
    print("OVERALL MODEL PERFORMANCE")
    print("="*50)
    
    print("\n--- Regression Metrics (Averaged) ---")
    print(f"  Overall R^2 Score: {np.mean(overall_r2):.4f}")
    print(f"  Overall MAE:       {np.mean(overall_mae):.4f}")
    print(f"  Overall RMSE:      {np.mean(overall_rmse):.4f}")

    print("\n--- Classification Metrics (Averaged) ---")
    print(f"  Overall Accuracy:  {np.mean(overall_acc):.4f}")
    print(f"  Overall Precision: {np.mean(overall_prec):.4f}")
    print(f"  Overall Recall:    {np.mean(overall_rec):.4f}")
    print(f"  Overall F1-Score:  {np.mean(overall_f1):.4f}")
    print("==================================================")

if __name__ == '__main__':
    main()
