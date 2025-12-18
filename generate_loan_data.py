#!/usr/bin/env python3
"""
Generate 100 sample loan records for the Bank Loan System.
Run: python generate_loan_data.py
"""

import pandas as pd
import random
import os

def generate_loan_data(num_records=100):
    """Generate sample loan dataset."""
    loan_records = []
    
    for i in range(1, num_records + 1):
        record = {
            "LoanID": f"LOAN{i:05d}",
            "Age": random.randint(25, 65),
            "Income": random.randint(25000, 200000),
            "LoanAmount": random.randint(100000, 5000000),
            "CreditScore": random.randint(550, 850),
            "EmploymentYears": round(random.uniform(0.5, 30), 1),
            "LoanTerm": random.randint(1, 30),
            "ExistingEMI": random.randint(0, 100000),
            "Education": random.choice(["Graduate", "Post-Graduate", "Under-Graduate", "High School"]),
            "Employment": random.choice(["Salaried", "Self-Employed", "Business", "Retired"]),
            "Dependents": random.randint(0, 5),
            "Married": random.choice([0, 1]),
            "PropertyArea": random.choice(["Urban", "Semi-Urban", "Rural"]),
            "LoanStatus": random.choice(["Y", "N"]),
            "Gender": random.choice(["Male", "Female"]),
        }
        loan_records.append(record)
    
    return pd.DataFrame(loan_records)

if __name__ == "__main__":
    # Create data directory
    os.makedirs("data", exist_ok=True)
    
    # Generate records
    print("🔄 Generating 100 loan records...")
    df = generate_loan_data(100)
    
    # Save to CSV
    csv_path = "data/loan_data.csv"
    df.to_csv(csv_path, index=False)
    
    # Print summary
    print(f"✓ Successfully generated {len(df)} records")
    print(f"✓ Saved to: {csv_path}")
    print(f"✓ File size: {os.path.getsize(csv_path):,} bytes")
    print(f"\nDataset Columns:")
    for idx, col in enumerate(df.columns, 1):
        print(f"  {idx}. {col}")
    
    print(f"\nDataset Statistics:")
    print(f"  • Total Records: {len(df)}")
    print(f"  • Age Range: {df['Age'].min()} - {df['Age'].max()} years")
    print(f"  • Income Range: ₹{df['Income'].min():,} - ₹{df['Income'].max():,}")
    print(f"  • Loan Amount Range: ₹{df['LoanAmount'].min():,} - ₹{df['LoanAmount'].max():,}")
    print(f"  • Credit Score Range: {df['CreditScore'].min()} - {df['CreditScore'].max()}")
    print(f"  • Approved Loans (Y): {(df['LoanStatus'] == 'Y').sum()}")
    print(f"  • Rejected Loans (N): {(df['LoanStatus'] == 'N').sum()}")
    
    print(f"\nFirst 5 records:")
    print(df.head().to_string())