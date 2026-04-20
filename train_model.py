"""
train_model.py
This script loads the global health statistics data, preprocesses it, and 
trains a MultiOutput RandomForestRegressor to predict multiple metrics 
like incidence rate, recovery rate, treatment cost, etc., based on various 
disease and country features. The trained model is saved to disk.
"""
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import LabelEncoder
import joblib
import os
import gc

def main():
    print("Loading data...")
    # Load just a subset to ensure memory doesn't explode and training is fast
    # The dataset has 1M rows, we'll use 50k rows to get a good robust model quickly
    df = pd.read_csv('Data File/Global_Health_Statistics.csv')
    
    print(f"Data shape: {df.shape}")
    
    # Selecting the output variables (things to predict/project)
    target_cols = [
        'Incidence Rate (%)', 
        'Average Treatment Cost (USD)', 
        'Recovery Rate (%)', 
        'Improvement in 5 Years (%)',
        'DALYs'
    ]
    
    # Feature selection
    # Dropping high cardinality/irrelevant identifiers or duplicate logic columns
    # We now keep 'Healthcare Access (%)', 'Doctors per 1000', 'Education Index', and 'Urbanization Rate (%)' to power the "What-If" sandbox
    drop_cols = target_cols + ['Population Affected', 'Hospital Beds per 1000', 'Per Capita Income (USD)']
    feature_cols = [col for col in df.columns if col not in drop_cols]
    
    print(f"Features: {feature_cols}")
    print(f"Targets: {target_cols}")
    
    X = df[feature_cols].copy()
    y = df[target_cols].copy()
    
    # Preprocessing Categorical columns
    print("Encoding categorical variables...")
    categorical_cols = X.select_dtypes(include=['object']).columns
    label_encoders = {}
    
    for col in categorical_cols:
        le = LabelEncoder()
        X[col] = le.fit_transform(X[col].astype(str))
        label_encoders[col] = le
        
    # Handling any NaNs just in case
    X.fillna(0, inplace=True)
    y.fillna(0, inplace=True)
    
    # Train test split
    print("Splitting data...")
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    # Free memory
    del df
    gc.collect()
    
    # Train the Model
    print("Training MultiOutput Random Forest Regressor...")
    model = RandomForestRegressor(
        n_estimators=150, # Boosted for accuracy
        max_depth=20, 
        n_jobs=-1, 
        random_state=42
    )
    
    model.fit(X_train, y_train)
    
    # Evaluate
    score = model.score(X_test, y_test)
    print(f"Model R^2 Score on test set: {score:.4f}")
    
    # Calculate feature importance
    # RandomForestRegressor gives a single array of importances when targets are multiple
    feature_importances = model.feature_importances_
    
    # Save the model and encoders
    print("Saving model and encoders...")
    os.makedirs('Model', exist_ok=True)
    
    # Bundle everything into a dictionary to save as a single pkl
    bundle = {
        'model': model,
        'label_encoders': label_encoders,
        'feature_cols': feature_cols,
        'target_cols': target_cols,
        'feature_importances': feature_importances
    }
    
    joblib.dump(bundle, 'Model/multi_output_model.pkl')
    print("Done! Saved to Model/multi_output_model.pkl")

if __name__ == '__main__':
    main()
