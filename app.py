"""
app.py
This is the main FastAPI application for the Healthcare Data Assistant.
It loads the generated healthcare data and the trained multi-output model,
and exposes REST API endpoints for chat-based querying and future incidence predictions.
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import pandas as pd
import uvicorn
import os

app = FastAPI(title="Healthcare Data Assistant API")

# Add CORS middleware if needed
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- LOAD DATA ---
def load_data():
    try:
        data_path = os.path.join(os.path.dirname(__file__), 'healthcare_data.csv')
        return pd.read_csv(data_path)
    except FileNotFoundError:
        return None

def load_global_stats():
    try:
        data_path = os.path.join(os.path.dirname(__file__), 'Data File', 'Global_Health_Statistics.csv')
        # Use a small sample for metadata if file is huge
        return pd.read_csv(data_path, usecols=['Disease Name', 'Year'], nrows=1000000)
    except Exception:
        return None

df = load_data()
global_stats_df = load_global_stats()

class ChatRequest(BaseModel):
    message: str

class ChatResponse(BaseModel):
    response: str

@app.post("/api/chat", response_model=ChatResponse)
def chat_endpoint(request: ChatRequest):
    user_input = request.message.lower()
    
    if df is None:
        return ChatResponse(response="⚠️ I couldn't find 'healthcare_data.csv'. Please generate the data first.")

    # Simple Keyword Matching for Data Analysis
    if "total bill" in user_input or "revenue" in user_input:
        total = df['Total Bill'].sum()
        return ChatResponse(response=f"💰 The total billing amount across all branches is **${total:,.2f}**.")
    
    elif "surgery" in user_input:
        count = df[df['Treatment'] == 'Surgery'].shape[0]
        return ChatResponse(response=f"🏥 There have been **{count}** surgeries recorded in the dataset.")
    
    elif "pending" in user_input:
        pending = df[df['Payment Status'] == 'Pending Insurance'].shape[0]
        return ChatResponse(response=f"⏳ Currently, **{pending}** cases are pending insurance approval.")
    
    elif "department" in user_input:
        top_dept = df['Department'].value_counts().idxmax()
        return ChatResponse(response=f"📊 The busiest department is **{top_dept}**.")

    elif "hello" in user_input or "hi" in user_input:
        return ChatResponse(response="Hello! I am your Healthcare Data Assistant. Ask me about **Total Revenue**, **Surgeries**, **Department** stats, or ask for **Projections** (e.g., 'What is the projection for Malaria in USA?').")

    elif "project" in user_input or "predict" in user_input or "forecast" in user_input:
        if ml_model is None:
            return ChatResponse(response="⚠️ The ML Prediction Model is currently unavailable.")

        # Very simple entity extraction using actual encoder labels
        country = "USA" # Default
        disease = "Malaria" # Default
        
        lower_input = user_input.lower()
        import re
        import difflib
        
        year_match = re.search(r'\b(20[2-9]\d)\b', lower_input)
        year = int(year_match.group(1)) if year_match else 2024
        
        if 'Country' in label_encoders:
            found_c = False
            valid_countries = [str(c) for c in label_encoders['Country'].classes_]
            for c in valid_countries:
                if re.search(r'\b' + re.escape(c.lower()) + r'\b', lower_input):
                    country = c
                    found_c = True
                    break
            if not found_c:
                words = re.findall(r'\b\w+\b', lower_input)
                for w in words:
                    if len(w) > 3:
                        matches = difflib.get_close_matches(w.title(), valid_countries, n=1, cutoff=0.75)
                        if matches:
                            country = matches[0]
                            break
                            
        if 'Disease Name' in label_encoders:
            found_d = False
            valid_diseases = [str(d) for d in label_encoders['Disease Name'].classes_]
            for d in valid_diseases:
                if re.search(r'\b' + re.escape(d.lower()) + r'\b', lower_input):
                    disease = d
                    found_d = True
                    break
            if not found_d:
                words = re.findall(r'\b\w+\b', lower_input)
                for d in valid_diseases:
                    d_clean = re.sub(r'[^a-z0-9]', '', d.split()[0].lower())
                    for w in words:
                        w_clean = re.sub(r'[^a-z0-9]', '', w.lower())
                        if len(w_clean) >= 4 and difflib.SequenceMatcher(None, w_clean, d_clean).ratio() >= 0.8:
                            disease = d
                            found_d = True
                            break
                    if found_d:
                        break
        # Construct features logic similar to our predict endpoint
        features = {
            'Country': country,
            'Year': year,
            'Disease Name': disease,
            'Disease Category': 'Infectious',
            'Age Group': '36-60',
            'Gender': 'Female',
            'Treatment Type': 'Medication',
            'Availability of Vaccines/Treatment': 'Yes',
            'Prevalence Rate (%)': 1.5,
            'Mortality Rate (%)': 0.2,
            'Healthcare Access (%)': 80.0,
            'Doctors per 1000': 2.5,
            'Education Index': 0.8,
            'Urbanization Rate (%)': 75.0
        }
        
        try:
            input_data = []
            for col in feature_cols:
                val = features.get(col, "")
                if col in label_encoders:
                    try:
                        val_encoded = label_encoders[col].transform([str(val)])[0]
                    except ValueError:
                        val_encoded = 0
                    input_data.append(val_encoded)
                else:
                    try:
                        input_data.append(float(val))
                    except (ValueError, TypeError):
                        input_data.append(0.0)
                    
            input_array = np.array(input_data).reshape(1, -1)
            p = ml_model.predict(input_array)[0]
            
            return ChatResponse(response=f"🔮 **AI Projection for {disease} in {country} ({year}):**\n\n*   **Incidence Rate:** {p[0]:.2f}%\n*   **Expected Cost:** ${p[1]:,.2f}\n*   **Recovery Rate:** {p[2]:.2f}%\n*   **5-Year Improvement:** {p[3]:.2f}%\n*   **Risk Score (DALYs):** {p[4]:.2f}\n\n*(Note: This uses default baseline parameters for unspecified demographics)*")
            
        except Exception as e:
            return ChatResponse(response=f"⚠️ Failed to run prediction: {str(e)}")
    
    else:
        return ChatResponse(response="I can answer questions about your healthcare dataset. Try asking: 'What is the total revenue?', 'How many surgeries?', or 'Predict incidence for Diabetes in India'.")

# --- MODEL LOAD ---
import joblib
import numpy as np

try:
    model_bundle = joblib.load(os.path.join(os.path.dirname(__file__), 'Model', 'multi_output_model.pkl'))
    ml_model = model_bundle['model']
    label_encoders = model_bundle['label_encoders']
    feature_cols = model_bundle['feature_cols']
    feature_importances = model_bundle.get('feature_importances', [])
    target_cols = model_bundle.get('target_cols', [])
except Exception as e:
    print(f"Warning: Could not load ML model. {e}")
    ml_model = None
    feature_importances = []
    target_cols = []

@app.get("/api/feature_importance")
def get_feature_importance():
    if not len(feature_importances):
        return {"error": "Feature importance data not available"}
    
    # Map feature names to importance scores
    importance_map = dict(zip(feature_cols, [float(x) for x in feature_importances]))
    # Sort by importance descending
    sorted_importance = dict(sorted(importance_map.items(), key=lambda item: item[1], reverse=True))
    return sorted_importance

@app.get("/api/diseases")
def get_diseases():
    if global_stats_df is not None:
        diseases = sorted(global_stats_df['Disease Name'].unique().tolist())
        return diseases
    elif 'Disease Name' in label_encoders:
        return sorted([str(d) for d in label_encoders['Disease Name'].classes_])
    return ["Malaria", "Cancer", "Diabetes", "Asthma", "COVID-19", "Heart Disease"]

@app.get("/api/years")
def get_years():
    return [2023, 2024, 2025, 2026, 2027, 2028, 2029, 2030]

@app.get("/api/map_data")
def get_map_data(disease: str = None, year: int = None):
    # Return aggregated data for the heatmap
    try:
        data_path = os.path.join(os.path.dirname(__file__), 'Data File', 'Global_Health_Statistics.csv')
        # Load data (using sample for speed if necessary, but here we filter first)
        map_df = pd.read_csv(data_path, usecols=['Country', 'Year', 'Disease Name', 'Incidence Rate (%)', 'Improvement in 5 Years (%)'])
        
        if year:
            map_df = map_df[map_df['Year'] == year]
        if disease:
            map_df = map_df[map_df['Disease Name'] == disease]

        if map_df.empty:
             return []
        
        # Aggregate by country
        agg_data = map_df.groupby('Country').agg({
            'Incidence Rate (%)': 'mean',
            'Improvement in 5 Years (%)': 'mean'
        }).reset_index()
        
        return agg_data.to_dict(orient='records')
    except Exception as e:
        return {"error": str(e)}

class PredictionRequest(BaseModel):
    features: dict

@app.post("/api/predict")
def predict_endpoint(request: PredictionRequest):
    if ml_model is None:
        raise HTTPException(status_code=500, detail="ML Model not available.")
    
    try:
        # Build the input array based on feature_cols order
        print(f"Prediction requested for features: {request.features}")
        input_data = []
        for col in feature_cols:
            val = request.features.get(col, "")
            if col in label_encoders:
                try:
                    val_encoded = label_encoders[col].transform([str(val)])[0]
                except (ValueError, KeyError):
                    val_encoded = 0 # Fallback 
                input_data.append(val_encoded)
            else:
                try:
                    input_data.append(float(val) if val else 0.0)
                except (ValueError, TypeError):
                    input_data.append(0.0)
                
        # Predict
        input_array = np.array(input_data).reshape(1, -1)
        predictions = ml_model.predict(input_array)[0]
        print(f"Raw predictions: {predictions}")
        
        return {
            "incidence_rate": float(predictions[0]),
            "expected_cost": float(predictions[1]),
            "recovery_rate": float(predictions[2]),
            "improvement": float(predictions[3]),
            "dalys": float(predictions[4])
        }
    except Exception as e:
        print(f"Prediction error: {e}")
        raise HTTPException(status_code=400, detail=str(e))

# Mount static files under / (except /api)
frontend_path = os.path.join(os.path.dirname(__file__), "frontend")
if os.path.exists(frontend_path):
    app.mount("/", StaticFiles(directory=frontend_path, html=True), name="frontend")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)