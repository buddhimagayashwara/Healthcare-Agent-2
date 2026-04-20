"""
test_api.py
This is a small script manually testing the basic live API endpoints of the 
FastAPI application (e.g. testing the /api/diseases, /api/chat, and 
/api/predict endpoints using the Python requests library).
"""
import requests

def test_api():
    try:
        # Test basic diseases list
        resp = requests.get("http://localhost:8001/api/diseases")
        print(f"Diseases API: {resp.status_code}")
        if resp.status_code == 200:
            print(f"Sample diseases: {resp.json()[:5]}")
        
        # Test Chat API
        chat_data = {"message": "What is the total revenue?"}
        resp = requests.post("http://localhost:8001/api/chat", json=chat_data)
        print(f"Chat API: {resp.status_code}")
        if resp.status_code == 200:
            print(f"Response: {resp.json()['response']}")
            
        # Test Prediction API (if model is loaded)
        predict_data = {
            "features": {
                "Country": "USA",
                "Year": 2025,
                "Disease Name": "Malaria"
            }
        }
        resp = requests.post("http://localhost:8001/api/predict", json=predict_data)
        print(f"Predict API: {resp.status_code}")
        if resp.status_code == 200:
            print(f"Prediction: {resp.json()}")
        else:
            print(f"Predict Error: {resp.text}")

    except Exception as e:
        print(f"Test failed: {e}")

if __name__ == "__main__":
    test_api()
