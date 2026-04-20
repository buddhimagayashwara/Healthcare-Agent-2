"""
generate_data.py
This script generates a random synthetic healthcare dataset with rows 
 detailing dates, hospital branches, departments, treatments, and costs.
It outputs the generated data into a csv file: 'healthcare_data.csv'.
"""
import pandas as pd
import random
from datetime import datetime, timedelta

def generate_healthcare_dataset(rows=10000):
    # HEALTHCARE SPECIFIC CATEGORIES
    treatments = ['General Consultation', 'MRI Scan', 'Surgery', 'Blood Test', 'Emergency Room', 'Physiotherapy']
    branches = ['Downtown Hospital', 'North Wing Clinic', 'Westside Medical Center', 'City Health Hub']
    payment_status = ['Paid', 'Pending Insurance', 'Denied', 'Partially Paid']
    departments = ['Cardiology', 'Neurology', 'Pediatrics', 'Orthopedics', 'General Practice']
    
    data = []
    start_date = datetime(2023, 1, 1)
        
    print(f"Generating {rows} rows of Healthcare data...")
    
    for _ in range(rows):
        # Random date within the last year
        date = start_date + timedelta(days=random.randint(0, 365))
        
        # Random selections
        treatment = random.choice(treatments)
        branch = random.choice(branches)
        status = random.choice(payment_status)
        dept = random.choice(departments)
        
        # LOGIC: Set realistic costs based on the treatment type
        if treatment == 'Surgery':
            bill_amount = random.randint(5000, 50000)
            insurance_coverage = random.uniform(0.70, 0.90) # Insurance usually covers 70-90% of surgery
        elif treatment in ['MRI Scan', 'Emergency Room']:
            bill_amount = random.randint(500, 3000)
            insurance_coverage = random.uniform(0.50, 0.80)
        else: # Consultations, Blood Tests, etc.
            bill_amount = random.randint(50, 300)
            insurance_coverage = random.uniform(0.00, 0.50) # Lower coverage for small visits
            
        covered_amount = round(bill_amount * insurance_coverage, 2)
        patient_cost = round(bill_amount - covered_amount, 2)
        
        data.append([date, branch, dept, treatment, status, bill_amount, covered_amount, patient_cost])

    # Create DataFrame with Healthcare Columns
    columns = ['Date', 'Hospital Branch', 'Department', 'Treatment', 'Payment Status', 'Total Bill', 'Insurance Paid', 'Patient Paid']
    df = pd.DataFrame(data, columns=columns)
    
    # Save to CSV
    df.to_csv('healthcare_data.csv', index=False)
    print("✅ Success! 'healthcare_data.csv' created.")

if __name__ == "__main__":
    generate_healthcare_dataset()