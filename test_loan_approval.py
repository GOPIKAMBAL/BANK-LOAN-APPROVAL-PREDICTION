from app import app, calculate_loan_decision_v2

def test_loan_approval():
    # Test with different credit scores
    test_cases = [
        {"credit_score": 400, "expected": True, "desc": "Minimum score (400)"},
        {"credit_score": 450, "expected": True, "desc": "Low score (450)"},
        {"credit_score": 500, "expected": True, "desc": "Fair score (500)"},
        {"credit_score": 550, "expected": True, "desc": "Below average score (550)"},
        {"credit_score": 600, "expected": True, "desc": "Average score (600)"},
        {"credit_score": 650, "expected": True, "desc": "Fair score (650)"},
        {"credit_score": 700, "expected": True, "desc": "Good score (700)"},
        {"credit_score": 750, "expected": True, "desc": "Excellent score (750)"},
    ]
    
    base_data = {
        "monthly_income": "50000",
        "loan_amount": "500000",
        "loan_duration": "5",
        "employment_years": "3",
        "existing_emi": "0",
        "education": "Graduate",
        "employment": "Salaried",
        "savings": "Medium",
        "property_area": "Urban",
        "dependents": "0"
    }
    
    print("Testing loan approval with different credit scores...\n")
    
    for case in test_cases:
        test_data = base_data.copy()
        test_data["credit_score"] = str(case["credit_score"])
        
        with app.app_context():
            result = calculate_loan_decision_v2(test_data)
            
        status = "APPROVED" if result.get("approved", False) else "REJECTED"
        score = result.get("score", 0)
        interest_rate = result.get("interest_rate", 0)
        
        print(f"{case['desc']} (Score: {case['credit_score']}): {status}")
        print(f"  - Approval Score: {score:.1f}")
        print(f"  - Interest Rate: {interest_rate}%")
        print(f"  - Factors: {', '.join([f'{k}: {v}' for k, v in result.get('factors', {}).items()])}")
        print()

if __name__ == "__main__":
    test_loan_approval()
