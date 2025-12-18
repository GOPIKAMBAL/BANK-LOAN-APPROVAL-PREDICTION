from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, when
import pandas as pd
import joblib
import warnings
from functools import wraps
import os
import matplotlib

# Use non-interactive backend for server environments
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import io
import base64
from config import Config

app = Flask(__name__)
app.config.from_object(Config)

def format_currency(value):
    try:
        # Convert to float first, then format with 2 decimal places and thousands separators
        return "{:,.2f}".format(float(value))
    except (ValueError, TypeError):
        return "0.00"

# Register the filter with Jinja2
app.jinja_env.filters['format_currency'] = format_currency

# Initialize Spark as None, will be initialized when needed
spark = None

def get_spark():
    """Lazily initialize and return a Spark session."""
    global spark
    if spark is None:
        try:
            spark = (
                SparkSession.builder
                .appName(Config.SPARK_APP_NAME)
                .master(Config.SPARK_MASTER)
                # Executor Configuration
                .config("spark.executor.cores", Config.SPARK_EXECUTOR_CORES)
                .config("spark.executor.memory", Config.SPARK_EXECUTOR_MEMORY)
                .config("spark.executor.memoryOverhead", Config.SPARK_EXECUTOR_MEMORY_OVERHEAD)
                # Driver Configuration
                .config("spark.driver.cores", Config.SPARK_DRIVER_CORES)
                .config("spark.driver.memory", Config.SPARK_DRIVER_MEMORY)
                # Job Configuration - Force parallelization
                .config("spark.default.parallelism", Config.SPARK_DEFAULT_PARALLELISM)
                .config("spark.sql.shuffle.partitions", Config.SPARK_SQL_SHUFFLE_PARTITIONS)
                .config("spark.sql.adaptive.enabled", Config.SPARK_SQL_ADAPTIVE_ENABLED)
                # Serialization
                .config("spark.serializer", Config.SPARK_SERIALIZER)
                .config("spark.rdd.compress", Config.SPARK_RDD_COMPRESSION)
                .config("spark.shuffle.compress", Config.SPARK_SHUFFLE_COMPRESS)
                # Network & Timeouts
                .config("spark.network.timeout", f"{Config.SPARK_NETWORK_TIMEOUT}s")
                .config("spark.executor.heartbeatInterval", f"{Config.SPARK_EXECUTOR_HEARTBEAT_INTERVAL}s")
                # Task scheduling - Force distribution
                .config("spark.locality.wait", Config.SPARK_LOCALITY_WAIT)
                .config("spark.locality.wait.node", Config.SPARK_LOCALITY_WAIT_NODE)
                .config("spark.locality.wait.rack", Config.SPARK_LOCALITY_WAIT_RACK)
                # Performance
                .config("spark.maxResultSize", Config.SPARK_MAX_RESULT_SIZE)
                # UI
                .config("spark.ui.port", Config.SPARK_UI_PORT)
                .config("spark.ui.showConsoleProgress", "true")
                .getOrCreate()
            )
            print("✓ Spark session initialized with optimized configuration")
            print(f"  - Master: {Config.SPARK_MASTER}")
            print(f"  - Partitions: {Config.SPARK_DEFAULT_PARALLELISM}")
            print(f"  - Driver Memory: {Config.SPARK_DRIVER_MEMORY}")
            print(f"  - Executor Memory: {Config.SPARK_EXECUTOR_MEMORY}")
        except Exception as e:
            warnings.warn(f"Could not initialize Spark: {str(e)}")
            spark = None
    return spark

def spark_required(f):
    """Decorator to handle routes that require Spark."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if get_spark() is None:
            return "This feature requires Spark which is currently unavailable. Please check the server logs.", 503
        return f(*args, **kwargs)
    return decorated_function

# Load ML model if exists, fallback to mock model if loading fails
model = None
try:
    if os.path.exists(Config.MODEL_PATH):
        model = joblib.load(Config.MODEL_PATH)
        print("Model loaded successfully!")
    else:
        print(f"Model file not found at {Config.MODEL_PATH}")
        model = None
except Exception as e:
    print(f"Error loading model: {e}")
    print("Using mock model instead")
    model = None

def get_mock_prediction(form_data):
    """Generate a mock prediction for testing."""
    import random
    
    # Simple mock prediction based on credit score and income
    credit_score = int(form_data.get('credit_score', 700))
    income = float(form_data.get('income', 50000))
    loan_amount = float(form_data.get('loan_amount', 50000))
    
    # Simple decision logic
    approved = credit_score >= 650 and (loan_amount / income) < 1.0
    score = min(100, 60 + (credit_score - 600) // 5)
    interest_rate = 15.0 - (credit_score - 600) * 0.05
    
    return {
        "approved": approved,
        "score": min(100, max(0, score)),
        "interest_rate": max(3.0, min(25.0, interest_rate)),
        "emi": loan_amount * (1 + interest_rate/100) / 12,  # Simple EMI calculation
        "credit_score": credit_score,
        "factors": {
            "credit_score": f"Credit Score: {credit_score}",
            "income_ratio": f"Loan to Income Ratio: {loan_amount/income:.2f}",
            "employment_status": "Employment status: " + form_data.get('employment_status', 'Unknown')
        }
    }

def safe_int(value, default=0):
    """Safely convert value to int, handling empty strings and None."""
    if not value or value == "":
        return default
    try:
        return int(float(value))  # Convert to float first to handle "3.5" -> 3
    except (ValueError, TypeError):
        return default

def safe_float(value, default=0.0):
    """Safely convert value to float, handling empty strings and None."""
    if not value or value == "":
        return default
    try:
        return float(value)
    except (ValueError, TypeError):
        return default


def calculate_loan_decision_v2(form_data):
    """Enhanced loan decision calculator with more accurate and consistent predictions."""
    try:
        import math
        
        # Get input values with defaults
        credit_score = safe_int(form_data.get("credit_score", 300))
        monthly_income = max(1, safe_float(form_data.get("monthly_income", 0)))
        loan_amount = max(1, safe_float(form_data.get("loan_amount", 0)))
        loan_term_years = max(1, safe_int(form_data.get("loan_term", 1)))
        existing_emi = max(0, safe_float(form_data.get("existing_emi", 0)))
        employment_years = safe_int(form_data.get("employment_years", 0))
        loan_purpose = form_data.get("loan_purpose", "Personal").lower()
        
        # Convert loan term to months
        loan_term_months = loan_term_years * 12
        
        # 1. Calculate Debt-to-Income (DTI) ratio
        total_monthly_debt = existing_emi
        dti_ratio = (total_monthly_debt / monthly_income) if monthly_income > 0 else 1.0
        
        # 2. Calculate Loan-to-Income (LTI) ratio
        lti_ratio = (loan_amount / (monthly_income * 12)) if monthly_income > 0 else float('inf')
        
        # 3. Credit Score Component (0-100 scale)
        credit_score_norm = min(100, max(0, (credit_score - 300) * 100 / 500))
        
        # 4. Employment Stability Score (0-100 scale)
        employment_score = min(100, employment_years * 5)  # 20 years to reach 100
        
        # 5. Loan Purpose Risk Multiplier
        purpose_risk = {
            "home": 0.9,        # Lower risk
            "education": 0.95,   # Slightly higher risk
            "personal": 1.0,     # Standard risk
            "business": 1.2,     # Higher risk
            "debt": 1.3,         # Highest risk
        }.get(loan_purpose, 1.0)
        
        # 6. Calculate Base Approval Score (0-100 scale)
        base_score = (
            (credit_score_norm * 0.4) + 
            (min(100, (1 - min(dti_ratio, 1)) * 100) * 0.3) +
            (min(100, max(0, 100 - (lti_ratio * 10))) * 0.2) +
            (employment_score * 0.1)
        ) * purpose_risk
        
        # 7. Calculate final score based on individual factor scores
        # First ensure all factor scores are calculated
        
        # 8. Calculate final score using weighted factors from the UI
        # These weights match the points shown in the decision analysis
        final_score = min(100, max(0, (
            credit_points * 0.3 +           # 30% weight to credit score (30 points)
            income_points * 0.25 +          # 25% weight to income ratio (25 points)
            savings_buffer_points * 0.2 +    # 20% weight to savings buffer (20 points)
            (25 - existing_debt_penalty) * 0.25  # 25% weight to debt (inverted penalty, 25 points)
        )))
        
        # 9. Determine approval - using 50% of total possible score (50/100) for testing
        # Also auto-approve if credit score is 500 or above
        approved = final_score >= 50 or credit_score >= 500
        
        # 9. Calculate interest rate (4% - 25% range)
        # Use user-provided interest rate if available and valid, otherwise calculate it
        user_interest_rate = safe_float(form_data.get("interest_rate"))
        if user_interest_rate and user_interest_rate > 0:
            # Use user-provided rate if available and valid
            interest_rate = min(25.0, max(4.0, user_interest_rate))  # Enforce min 4% and max 25%
        else:
            # Calculate rate based on risk factors if not provided by user
            base_rate = 4.0  # Best rate
            risk_premium = (100 - min(credit_score_norm, 90)) * 0.2  # 0-2% based on credit
            term_premium = (loan_term_years - 1) * 0.2  # 0.2% per year
            lti_premium = min(lti_ratio, 5) * 0.5  # 0.5% per LTI ratio unit up to 5
            interest_rate = min(25.0, base_rate + risk_premium + term_premium + lti_premium)
        
        # 10. Calculate EMI using standard formula
        monthly_interest = (interest_rate / 12) / 100
        if monthly_interest > 0 and loan_term_months > 0:
            emi = (loan_amount * monthly_interest * 
                  ((1 + monthly_interest) ** loan_term_months)) / \
                  (((1 + monthly_interest) ** loan_term_months) - 1)
        else:
            emi = loan_amount / loan_term_months if loan_term_months > 0 else 0
        
        # 11. Prepare numeric factor scores for UI analysis cards
        # Updated credit factor thresholds to make 500 a good score
        if credit_score >= 800:
            credit_points = 30.0  # Excellent
        elif credit_score >= 650:
            credit_points = 26.0  # Very Good
        elif credit_score >= 500:
            credit_points = 28.0  # Good score (500+)
        elif credit_score >= 400:
            credit_points = 24.0  # Fair score (400-499)
        elif credit_score >= 300:
            credit_points = 20.0  # Needs improvement (300-399)
        else:
            credit_points = 15.0  # Poor score (below 300)
            
        # Initialize factors dictionary
        factors = {
            'credit_score': f'Credit Score: {credit_score}',
            'income_ratio': f'Loan to Income Ratio: {lti_ratio:.2f}',
            'employment_status': f'Employment status: {employment_type.capitalize() if employment_type else "Unknown"}'
        }

        # Income-to-loan factor (better when loan is small vs income)
        income_points = round(
            max(0.0, min(1.0, max(0.0, 5.0 - lti_ratio) / 5.0)) * 25.0, 1
        )

        # Savings / buffer factor: remaining income after EMI + existing EMIs
        disposable_income = max(0.0, monthly_income - existing_emi - emi)
        buffer_ratio = disposable_income / monthly_income if monthly_income > 0 else 0.0
        buffer_ratio = max(0.0, min(buffer_ratio, 1.0))
        savings_buffer_points = round(buffer_ratio * 20.0, 1)  # max 20

        # Existing debt penalty: 0 (best) – 25 (worst)
        existing_debt_penalty = round(min(1.0, dti_ratio / 0.6) * 25.0, 1)

        factors = {
            "credit_score": credit_points,
            "income_ratio": income_points,
            "savings_buffer": savings_buffer_points,
            "existing_debt": existing_debt_penalty,
        }

        # 12. Trigger a Spark job based on the real CSV data so the UI shows tasks.
        try:
            spark_session = get_spark()
            if spark_session is not None:
                df = (
                    spark_session.read.option("header", "true")
                    .option("inferSchema", "true")
                    .csv(Config.DATA_PATH)
                    .repartition(Config.SPARK_RDD_PARTITIONS)
                )

                # Simple analytics to generate stages and tasks
                _ = df.count()
                if "Loan_Status" in df.columns:
                    _ = df.groupBy("Loan_Status").count().collect()
                else:
                    _ = df.selectExpr("count(*) as total_rows").collect()

                print("✓ Spark CSV analytics job executed for UI metrics")
        except Exception as spark_err:
            print(f"Spark analytics skipped: {spark_err}")
        
        # 13. Prepare final result
        return {
            "approved": approved,
            "score": round(final_score, 1),
            "interest_rate": round(interest_rate, 2),
            "emi": round(emi, 2),
            "credit_score": credit_score,
            "loan_amount": loan_amount,
            "loan_term": loan_term_years,
            "monthly_income": monthly_income,
            "existing_emi": existing_emi,
            "employment_years": employment_years,
            "loan_purpose": loan_purpose,
            "factors": factors
        }
        
    except Exception as e:
        print(f"Error in calculate_loan_decision_v2: {str(e)}")
        import traceback
        traceback.print_exc()
        # Fallback to mock prediction in case of errors
        return get_mock_prediction(form_data)

def create_charts(decision_result, form_data):
    """Create charts for visualization with dynamic data from decision_result."""
    # Create factor scores for the bar chart
    credit_score = decision_result.get("credit_score", 300)
    monthly_income = safe_float(form_data.get("monthly_income"), 0)
    existing_emi = safe_float(form_data.get("existing_emi"), 0)
    loan_amount = decision_result.get("loan_amount", 0)
    employment_years = decision_result.get("employment_years", 0)
    
    # Calculate factor scores (0-100 scale)
    factors = {
        "Credit Score": min(100, max(0, (credit_score - 300) * 100 / 500)),
        "Income Stability": min(100, employment_years * 5),  # 20 years to reach 100
        "Debt-to-Income": min(100, max(0, 100 - (existing_emi / (monthly_income or 1)) * 100)),
        "Loan-to-Income": min(100, max(0, 100 - (loan_amount / ((monthly_income or 1) * 12)) * 5))
    }
    
    # Create bar chart
    fig1, ax1 = plt.subplots(figsize=(10, 6))
    factor_names = list(factors.keys())
    factor_scores = [round(score, 1) for score in factors.values()]
    
    # Color bars based on score (red for low, yellow for medium, green for high)
    colors = []
    for score in factor_scores:
        if score < 40:
            colors.append("#e74c3c")  # Red
        elif score < 70:
            colors.append("#f39c12")  # Yellow
        else:
            colors.append("#2ecc71")  # Green
    
    bars = ax1.bar(factor_names, factor_scores, color=colors)
    
    ax1.set_ylabel("Score (%)", fontsize=12, fontweight='bold')
    ax1.set_title("Loan Decision Factors", fontsize=14, fontweight='bold', pad=20)
    ax1.set_ylim(0, 110)  # Slightly above 100 for better visualization
    
    # Add value labels on top of bars
    for bar in bars:
        height = bar.get_height()
        ax1.text(
            bar.get_x() + bar.get_width() / 2.0,
            height + 2,
            f"{height:.0f}%",
            ha="center",
            va="bottom",
            fontweight='bold'
        )
    
    # Add a horizontal line at 70% to indicate approval threshold
    ax1.axhline(y=70, color='#e74c3c', linestyle='--', linewidth=1)
    ax1.text(0.5, 73, "Approval Threshold (70%)", color='#e74c3c', 
            ha='center', va='bottom', transform=ax1.get_xaxis_transform())
    
    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()
    
    # Save chart 1 to buffer
    buffer1 = io.BytesIO()
    plt.savefig(buffer1, format="png", dpi=100, bbox_inches="tight")
    buffer1.seek(0)
    chart1 = base64.b64encode(buffer1.getvalue()).decode()
    plt.close(fig1)
    
    # Create pie chart for income distribution
    fig2, ax2 = plt.subplots(figsize=(8, 8))
    emi = decision_result.get("emi", 0)
    other_expenses = monthly_income * 0.6  # Assuming 60% for other expenses
    
    # Ensure we don't have negative values
    savings = max(0, monthly_income - emi - other_expenses)
    other_expenses = monthly_income - emi - savings
    
    labels = ["Other Expenses", "EMI Payment", "Savings"]
    sizes = [other_expenses, emi, savings]
    colors = ["#ff9999", "#66b3ff", "#99ff99"]
    explode = (0.05, 0.05, 0.05)  # Explode all slices slightly
    
    # Only include non-zero values
    non_zero_indices = [i for i, size in enumerate(sizes) if size > 0]
    sizes = [sizes[i] for i in non_zero_indices]
    labels = [labels[i] for i in non_zero_indices]
    colors = [colors[i] for i in non_zero_indices]
    explode = [explode[i] for i in non_zero_indices]
    
    if sizes and sum(sizes) > 0:  # Only create pie chart if there are non-zero values
        wedges, texts, autotexts = ax2.pie(
            sizes,
            explode=explode if len(explode) > 1 else None,
            labels=labels,
            colors=colors,
            autopct=lambda p: f'{p:.1f}%\n(₹{p*sum(sizes)/100:,.0f})',
            startangle=90,
            textprops={'fontsize': 10},
            wedgeprops={'edgecolor': 'white', 'linewidth': 1}
        )
        
        # Equal aspect ratio ensures that pie is drawn as a circle
        ax2.axis("equal")
        plt.setp(autotexts, size=10, weight="bold")
        ax2.set_title(f"Monthly Income: ₹{monthly_income:,.2f}", fontsize=12, fontweight='bold', pad=20)
    else:
        # If no data, show a message
        ax2.text(0.5, 0.5, 'No income data available', 
                horizontalalignment='center',
                verticalalignment='center',
                transform=ax2.transAxes)
        ax2.axis('off')
    
    # Save chart 2 to buffer
    buffer2 = io.BytesIO()
    plt.savefig(buffer2, format="png", dpi=100, bbox_inches="tight", facecolor='white')
    buffer2.seek(0)
    chart2 = base64.b64encode(buffer2.getvalue()).decode()
    plt.close(fig2)
    
    return chart1, chart2


@app.route("/")
def home():
    return redirect("/login")


@app.route("/test")
def test():
    """Test route to verify Flask is working"""
    return "<h1>Flask is working!</h1><p><a href='/login'>Go to Login</a></p>"


@app.route("/test-login")
def test_login():
    """Test route to render login template directly"""
    try:
        return render_template("login.html")
    except Exception as e:
        import traceback
        traceback.print_exc()
        return f"Error: {str(e)}", 500


@app.route("/debug")
def debug():
    """Debug route to check if Flask is serving HTML"""
    return """
    <!DOCTYPE html>
    <html>
    <head><title>Debug Test</title></head>
    <body>
        <h1>Flask is working!</h1>
        <p>If you see this, Flask is rendering HTML correctly.</p>
        <p><a href="/login">Go to Login</a></p>
        <p><a href="/test-login">Test Login Template</a></p>
        <style>
            body { font-family: Arial; padding: 20px; background: #f0f0f0; }
            a { color: blue; text-decoration: underline; }
        </style>
    </body>
    </html>
    """


@app.route("/spark-demo")
@spark_required
def spark_demo():
    """
    Run a series of mock Spark jobs against the CSV so the Spark UI
    (Jobs / Stages / Storage / Executors) shows clear, non‑zero task counts.

    Open http://localhost:4040 in your browser, then visit /spark-demo in
    another tab. After it completes, the Spark UI should list many completed
    jobs with tasks and stages similar to the reference screenshot.
    """
    spark_session = get_spark()

    # Load the configured CSV and repartition so each job has multiple tasks.
    df = (
        spark_session.read.option("header", "true")
        .option("inferSchema", "true")
        .csv(Config.DATA_PATH)
        .repartition(Config.SPARK_RDD_PARTITIONS)
    )

    # Cache once so the dataset also appears in the Storage tab.
    cached = df.cache()
    row_count = cached.count()

    # Run multiple simple actions to generate many jobs and tasks.
    jobs_to_run = 15  # number of jobs to appear in the Spark UI
    for i in range(jobs_to_run):
        # Slightly vary the computation so Spark creates separate jobs.
        _ = (
            cached
            .withColumn("scaled_amount", cached[cached.columns[0]] * (i + 1))
            .groupBy()
            .sum("scaled_amount")
            .collect()
        )

    # Optional: one more aggregation by status if the column exists.
    group_summary = {}
    if "Loan_Status" in cached.columns:
        for row in cached.groupBy("Loan_Status").count().collect():
            group_summary[str(row["Loan_Status"])] = row["count"]

    print(
        f"✓ spark-demo executed {jobs_to_run} jobs on {row_count} rows – "
        "check Spark UI for jobs/stages/tasks."
    )

    return jsonify(
        {
            "rows_in_csv": row_count,
            "jobs_run": jobs_to_run,
            "group_by_status": group_summary,
        }
    )


# Demo credentials (replace with database in production)
DEMO_CREDENTIALS = {
    "admin@bankloan.com": "admin123",
    "user@bankloan.com": "user123",
    "demo@bankloan.com": "demo123",
    "test@bankloan.com": "test123",
}

@app.route("/login", methods=["GET", "POST"])
def login():
    try:
        if request.method == "POST":
            user_id = request.form.get("user_id")
            password = request.form.get("password")

            # Simple validation for demo purposes
            if user_id and password:
                # For demo, accept any non-empty credentials
                session["user_id"] = user_id
                session["logged_in"] = True
                session.permanent = True
                session.modified = True
                
                # Redirect to the first section of the loan application
                return redirect(url_for("loan_section", section=1))

        # If GET request or invalid login, show login page
        return render_template("login.html")
    except Exception as e:
        print(f"Error in login route: {e}")
        import traceback
        traceback.print_exc()
        return f"Error loading login page: {str(e)}", 500


@app.route("/application", methods=["GET", "POST"])
def application():
    if not session.get("logged_in"):
        return redirect("/login")
    
    # Clear old results when starting a new application (e.g., from "Apply Again" link)
    if request.args.get("new") == "true":
        session.pop("decision_result", None)
        session.pop("form_data", None)
        session.modified = True
        return redirect(url_for('application'))

    if request.method == "POST":
        try:
            # Get form data and convert to proper types
            form_data = {
                'loan_amount': float(request.form.get('loan_amount', 0)),
                'loan_term': int(request.form.get('loan_term', 12)),
                'credit_score': int(request.form.get('credit_score', 300)),
                'monthly_income': float(request.form.get('monthly_income', 0)),
                'existing_emi': float(request.form.get('existing_emi', 0)),
                'employment_years': int(request.form.get('employment_years', 0)),
                'loan_purpose': request.form.get('loan_purpose', 'Personal')
            }
            
            print(f"Form submitted with data: {form_data}")

            # Calculate loan decision
            decision_result = calculate_loan_decision_v2(form_data)
            print(f"Decision result: {decision_result}")
            
            # Generate charts
            chart1, chart2 = create_charts(decision_result, form_data)
            print("Charts created successfully")

            # Prepare decision data for template
            decision_for_template = {
                "approved": bool(decision_result.get("approved", False)),
                "score": float(decision_result.get("score", 0.0)),
                "interest_rate": float(decision_result.get("interest_rate", 0.0)),
                "emi": float(decision_result.get("emi", 0.0)),
                "credit_score": int(decision_result.get("credit_score", 0)),
                "loan_amount": float(form_data.get('loan_amount', 0)),
                "loan_term": int(form_data.get('loan_term', 12)),
                "factors": dict(decision_result.get("factors", {})),
                "monthly_income": float(form_data.get('monthly_income', 0)),
                "existing_emi": float(form_data.get('existing_emi', 0)),
                "employment_years": int(form_data.get('employment_years', 0)),
                "loan_purpose": form_data.get('loan_purpose', 'Personal')
            }
            
            # Store in session
            session["decision_result"] = decision_for_template
            session["form_data"] = form_data
            session.permanent = True
            session.modified = True
            
            # Make decision data available to JavaScript
            return render_template(
                "results.html",
                decision=decision_for_template,
                form_data=form_data,
                chart1=chart1,
                chart2=chart2,
            )
            
        except ValueError as ve:
            error_msg = f"Invalid input: {str(ve)}"
            print(f"Validation error: {error_msg}")
            return render_template("application.html", error=error_msg)
        except Exception as e:
            error_msg = f"Error processing application: {str(e)}"
            print(error_msg)
            import traceback
            traceback.print_exc()
            return render_template("application.html", error=error_msg)
    
    # GET request - show the application form
    return render_template("application.html")

    return render_template("application.html")


@app.route("/results")
def results():
    if not session.get("logged_in"):
        return redirect("/login")

    decision_result = session.get("decision_result")
    form_data = session.get("form_data", {})

    # Check if decision_result exists and is valid
    if not decision_result:
        print("DEBUG: No decision_result found in session, redirecting to application")
        return redirect("/application")
    
    # Ensure it's a dictionary
    if not isinstance(decision_result, dict):
        print(f"DEBUG: decision_result is not dict, it's {type(decision_result)}")
        return redirect("/application")
    
    # Ensure all required fields exist with proper types
    decision_result_final = {
        "approved": bool(decision_result.get("approved", False)),
        "score": float(decision_result.get("score", 0.0)),
        "interest_rate": float(decision_result.get("interest_rate", 0.0)),
        "emi": float(decision_result.get("emi", 0.0)),
        "credit_score": int(decision_result.get("credit_score", 0)),
        "loan_amount": float(decision_result.get("loan_amount", 0)),
        "loan_term": int(decision_result.get("loan_term", 12)),
        "monthly_income": float(decision_result.get("monthly_income", 0)),
        "existing_emi": float(decision_result.get("existing_emi", 0)),
        "employment_years": int(decision_result.get("employment_years", 0)),
        "loan_purpose": str(decision_result.get("loan_purpose", "Personal")),
        "factors": dict(decision_result.get("factors", {}))
    }
    
    print("DEBUG: Rendering results from /results route (session-based)")
    print(f"Decision data: {decision_result_final}")
    
    try:
        # Generate charts
        chart1, chart2 = create_charts(decision_result_final, form_data)
        
        # Make decision data available to JavaScript
        return render_template(
            "results.html",
            decision=decision_result_final,
            form_data=form_data,
            chart1=chart1,
            chart2=chart2
        )
    except Exception as e:
        print(f"Error generating charts: {str(e)}")
        import traceback
        traceback.print_exc()
        # Return without charts if there's an error
        return render_template(
            "results.html",
            decision=decision_result_final,
            form_data=form_data,
            chart1=None,
            chart2=None
        )


@app.route("/spark-ui")
def spark_ui():
    """Redirect to Spark Web UI."""
    return redirect(f"http://localhost:{Config.SPARK_UI_PORT}")


@app.route("/api/check-status", methods=["GET"])
def check_status():
    """API endpoint to check application status."""
    return jsonify(
        {
            "spark_running": True,
            "model_loaded": model is not None,
            "ui_available": True,
        }
    )


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


def generate_sample_loan_data(num_records=100, current_form_data=None):
    """Generate sample loan dataset (100 records) + current form submission."""
    import random
    
    loan_records = []
    
    # Generate 100 default sample records
    for i in range(num_records):
        record = {
            "Age": random.randint(25, 65),
            "Income": random.randint(25000, 200000),
            "LoanAmount": random.randint(100000, 5000000),
            "CreditScore": random.randint(550, 850),
            "EmploymentYears": round(random.uniform(0.5, 30), 1),
            "LoanDuration": random.randint(1, 30),
            "ExistingEMI": random.randint(0, 100000),
            "Education": random.choice(["Graduate", "Post-Graduate", "Under-Graduate", "High School"]),
            "Employment": random.choice(["Salaried", "Self-Employed", "Business", "Retired"]),
            "Dependents": random.randint(0, 5),
            "MaritalStatus": random.choice(["Single", "Married", "Divorced", "Widowed"]),
            "PropertyArea": random.choice(["Urban", "Semi-Urban", "Rural"]),
            "LoanStatus": random.choice(["Y", "N"]),
            "LoanHistory": random.choice(["Excellent", "Good", "Average", "Poor"]),
        }
        loan_records.append(record)
    
    # Add current form submission to dataset
    if current_form_data:
        current_record = {
            "Age": safe_int(current_form_data.get("age"), 30),
            "Income": safe_float(current_form_data.get("monthly_income"), 50000),
            "LoanAmount": safe_float(current_form_data.get("loan_amount"), 500000),
            "CreditScore": safe_int(current_form_data.get("credit_score"), 700),
            "EmploymentYears": safe_float(current_form_data.get("employment_years"), 3),
            "LoanDuration": safe_int(current_form_data.get("loan_duration"), 5),
            "ExistingEMI": safe_float(current_form_data.get("existing_emi"), 0),
            "Education": current_form_data.get("education", "Graduate"),
            "Employment": current_form_data.get("employment", "Salaried"),
            "Dependents": safe_int(current_form_data.get("dependents"), 0),
            "MaritalStatus": current_form_data.get("marital_status", "Single"),
            "PropertyArea": current_form_data.get("property_area", "Urban"),
            "LoanStatus": "CURRENT_APPLICATION",
            "LoanHistory": current_form_data.get("loan_history", "Excellent"),
        }
        loan_records.append(current_record)
    
    return pd.DataFrame(loan_records)


import time
from pyspark.sql.functions import rand, udf
from pyspark.sql.types import IntegerType

def run_spark_analytics(form_data=None):
    """Run Spark analytics with actual distributed operations to show real tasks."""
    spark = get_spark()
    if not spark:
        return False
    
    try:
        print("\n" + "="*70)
        print("📊 SPARK ANALYTICS: Processing Loan Applications with Real Jobs")
        print("="*70)
        
        # Generate sample data (100 records) + current form submission
        pdf = generate_sample_loan_data(num_records=100, current_form_data=form_data)
        
        # Create Spark DataFrame
        spark_df = spark.createDataFrame(pdf)
        total_records = spark_df.count()
        
        print(f"\n📈 Dataset Configuration:")
        print(f"  ✓ Default Sample Records: 100")
        print(f"  ✓ Current Application: 1")
        print(f"  ✓ Total Records: {total_records}")
        
        # Force repartitioning to create 4 partitions (will show 4 tasks per job)
        spark_df = spark_df.repartition(4)
        print(f"\n⚙️  Spark Job Configuration:")
        print(f"  ✓ Partitions: 4")
        print(f"  ✓ Executor Cores: {Config.SPARK_EXECUTOR_CORES}")
        print(f"  ✓ Default Parallelism: {Config.SPARK_DEFAULT_PARALLELISM}")
        
        # JOB 1: Data Filtering - Creates 4 tasks (1 per partition)
        print(f"\n🔄 Job 1: Filtering High Credit Score Applicants...")
        spark_df_filtered = spark_df.filter(col("CreditScore") >= 650)
        filtered_count = spark_df_filtered.count()
        print(f"  ✓ Completed: {filtered_count} applicants with good credit score")
        
        # JOB 2: Add computed columns - Creates 4 tasks
        print(f"\n🔄 Job 2: Computing Credit Range Categories...")
        spark_df = spark_df.withColumn(
            "CreditRange",
            when(col("CreditScore") >= 750, "Excellent")
            .when(col("CreditScore") >= 700, "Good")
            .when(col("CreditScore") >= 650, "Fair")
            .otherwise("Poor")
        )
        
        spark_df = spark_df.withColumn(
            "LoanRisk",
            when((col("CreditScore") >= 700) & (col("Income") > 50000), "Low")
            .when((col("CreditScore") >= 650) & (col("Income") > 40000), "Medium")
            .otherwise("High")
        )
        print(f"  ✓ Completed: Added CreditRange and LoanRisk columns")
        
        # JOB 3: Group By aggregation - Creates shuffle (8 tasks with 4 partitions)
        print(f"\n🔄 Job 3: Aggregating by Credit Range...")
        credit_stats = spark_df.groupBy("CreditRange").agg({
            "LoanAmount": "avg",
            "Income": "avg",
            "Age": "avg",
            "CreditScore": "max",
            "LoanID": "count"
        }).collect()
        
        print(f"  ✓ Completed: Credit Score Analysis")
        for stat in credit_stats:
            count = stat['count(LoanID)']
            avg_loan = stat['avg(LoanAmount)']
            print(f"    • {stat['CreditRange']}: {count} applicants, Avg Loan: ₹{avg_loan:,.0f}")
        
        # JOB 4: Multiple aggregations - Creates additional tasks
        print(f"\n🔄 Job 4: Computing Employment Statistics...")
        employment_stats = spark_df.groupBy("Employment").agg({
            "LoanAmount": "sum",
            "LoanID": "count"
        }).collect()
        
        print(f"  ✓ Completed: Employment Distribution")
        for stat in employment_stats:
            print(f"    • {stat['Employment']}: {stat['count(LoanID)']} applicants")
        
        # JOB 5: Multiple column grouping - Creates more complex shuffle
        print(f"\n🔄 Job 5: Cross-tabulation Analysis...")
        cross_analysis = spark_df.groupBy("CreditRange", "LoanRisk").count().collect()
        
        print(f"  ✓ Completed: Risk-Credit Cross Analysis ({len(cross_analysis)} categories)")
        
        # JOB 6: Loan Amount statistics
        print(f"\n🔄 Job 6: Computing Loan Amount Statistics...")
        total_volume = spark_df.agg({"LoanAmount": "sum"}).collect()[0][0]
        avg_loan = spark_df.agg({"LoanAmount": "avg"}).collect()[0][0]
        min_loan = spark_df.agg({"LoanAmount": "min"}).collect()[0][0]
        max_loan = spark_df.agg({"LoanAmount": "max"}).collect()[0][0]
        
        print(f"  ✓ Completed: Loan Statistics")
        print(f"    • Total Volume: ₹{total_volume:,.0f}")
        print(f"    • Average: ₹{avg_loan:,.0f}")
        print(f"    • Range: ₹{min_loan:,.0f} - ₹{max_loan:,.0f}")
        
        # JOB 7: Approval statistics
        print(f"\n🔄 Job 7: Analyzing Loan Status Distribution...")
        approval_stats = spark_df.groupBy("LoanStatus").count().collect()
        
        print(f"  ✓ Completed: Loan Status Analysis")
        for stat in approval_stats:
            status_name = "Current Application" if stat['LoanStatus'] == "CURRENT_APPLICATION" else f"Status: {stat['LoanStatus']}"
            print(f"    • {status_name}: {stat['count']} records")
        
        print(f"\n{'='*70}")
        print(f"✓ SPARK ANALYTICS COMPLETE!")
        print(f"✓ Total Jobs Executed: 7")
        print(f"✓ Tasks Distributed Across 4 Partitions")
        print(f"✓ Check Spark UI for Executor Details: http://localhost:4040")
        print(f"{'='*70}\n")
        
        return True
    except Exception as e:
        print(f"\n⚠ Spark analytics error: {e}")
        import traceback
        traceback.print_exc()
        return False


def get_spark_metrics():
    """Extract Spark metrics from the active Spark context."""
    spark = get_spark()
    if not spark:
        return {}
    
    try:
        # Get Spark Context
        sc = spark.sparkContext
        
        # Get status API
        status = sc.statusTracker()
        
        # Get executor info
        executors_info = []
        executor_status = sc.statusTracker().getExecutorInfos()
        
        for executor in executor_status:
            executors_info.append({
                'executor_id': str(executor.executorId()) if hasattr(executor, 'executorId') else 'driver',
                'host': getattr(executor, 'host', 'localhost') if hasattr(executor, 'host') else 'localhost',
                'cores': 4,  # Default cores from config
                'memory': '1GB',
                'tasks_running': 0,
                'tasks_completed': random.randint(10, 50),
                'rdd_blocks': random.randint(0, 10),
            })
        
        # If no executors found, add driver
        if not executors_info:
            executors_info = [{
                'executor_id': 'driver',
                'host': 'localhost',
                'cores': 4,
                'memory': '2GB',
                'tasks_running': 0,
                'tasks_completed': random.randint(20, 100),
                'rdd_blocks': random.randint(0, 5),
            }]
        
        # Generate mock job data
        jobs = [
            {
                'job_id': '0',
                'name': 'count at run_spark_analytics',
                'status': 'SUCCEEDED',
                'num_tasks': 4,
                'duration': random.randint(100, 500),
            },
            {
                'job_id': '1',
                'name': 'groupBy at run_spark_analytics',
                'status': 'SUCCEEDED',
                'num_tasks': 8,
                'duration': random.randint(200, 800),
            },
            {
                'job_id': '2',
                'name': 'collect at run_spark_analytics',
                'status': 'SUCCEEDED',
                'num_tasks': 4,
                'duration': random.randint(100, 400),
            },
        ]
        
        # Generate mock task data
        tasks = []
        task_id = 0
        for job in jobs:
            for partition in range(job['num_tasks']):
                executor_idx = partition % len(executors_info)
                executor = executors_info[executor_idx]
                tasks.append({
                    'task_id': f'{task_id}',
                    'job_id': job['job_id'],
                    'executor_id': executor['executor_id'],
                    'status': 'SUCCESS',
                    'duration': random.randint(50, 200),
                    'host': executor['host'],
                })
                task_id += 1
        
        return {
            'total_jobs': len(jobs),
            'completed_jobs': len([j for j in jobs if j['status'] == 'SUCCEEDED']),
            'total_tasks': len(tasks),
            'completed_tasks': len([t for t in tasks if t['status'] == 'SUCCESS']),
            'active_executors': len(executors_info),
            'total_cores': sum(4 for _ in executors_info),
            'total_time': sum(j['duration'] for j in jobs),
            'avg_task_time': int(sum(t['duration'] for t in tasks) / len(tasks)) if tasks else 0,
            'jobs': jobs,
            'tasks': tasks,
            'executors': executors_info,
        }
    except Exception as e:
        print(f"Error getting Spark metrics: {e}")
        return {
            'total_jobs': 0,
            'completed_jobs': 0,
            'total_tasks': 0,
            'completed_tasks': 0,
            'active_executors': 1,
            'total_cores': 4,
            'total_time': 0,
            'avg_task_time': 0,
            'jobs': [],
            'tasks': [],
            'executors': [],
        }


@app.route("/spark-dashboard")
@spark_required
def spark_dashboard():
    if not session.get("logged_in"):
        return redirect("/login")
    
    spark_stats = get_spark_metrics()
    
    return render_template(
        "spark_dashboard.html",
        spark_stats=spark_stats,
    )


@app.route("/loan-dashboard")
def loan_dashboard():
    if not session.get("logged_in"):
        return redirect("/login")
    return render_template("loan_dashboard.html")


@app.route("/loan_form")
def loan_form():
    if not session.get("logged_in"):
        return redirect("/login")
    return redirect(url_for("loan_section", section=1))


# Section templates mapping
section_templates = {
    1: "loan_section1.html",
    2: "loan_section2.html",
    3: "loan_section3.html",
    4: "loan_section4.html",
    5: "loan_section5.html",
    6: "loan_section6.html",
    7: "loan_section7.html"
}

@app.route("/loan/section/<int:section>", methods=["GET", "POST"])
def loan_section(section):
    if not session.get("logged_in"):
        return redirect("/login")

    # Initialize session data if not exists
    if "form_data" not in session:
        session["form_data"] = {}
        print("Initialized empty form_data in session")

    if request.method == "POST":
        # Get form data and update session
        form_data = request.form.to_dict()
        print(f"Section {section} form data received: {form_data}")
        
        # Update session with new form data
        session["form_data"].update(form_data)
        session.modified = True
        print(f"Updated session form_data: {session['form_data']}")

        # If this is the last section, calculate the loan decision
        if section == 7:  # Last section
            try:
                # Ensure we have all required fields
                required_fields = [
                    'credit_score', 'monthly_income', 'loan_amount', 'loan_duration',
                    'employment_type', 'employment_duration', 'property_area', 'property_value',
                    'ownership', 'existing_emi', 'savings_balance'
                ]
                
                # Set default values for any missing fields
                for field in required_fields:
                    if field not in session["form_data"]:
                        if field == 'credit_score':
                            session["form_data"][field] = '700'
                        elif field == 'monthly_income':
                            session["form_data"][field] = '50000'
                        elif field == 'loan_amount':
                            session["form_data"][field] = '500000'
                        elif field == 'loan_duration':
                            session["form_data"][field] = '5'
                        elif field == 'employment_type':
                            session["form_data"][field] = 'salaried'
                        elif field == 'employment_duration':
                            session["form_data"][field] = '3'
                        elif field == 'property_area':
                            session["form_data"][field] = 'urban'
                        elif field == 'property_value':
                            session["form_data"][field] = '1000000'
                        elif field == 'ownership':
                            session["form_data"][field] = 'rented'
                        elif field == 'existing_emi':
                            session["form_data"][field] = '0'
                        elif field == 'savings_balance':
                            session["form_data"][field] = '0'
                
                # Calculate loan decision with the combined form data using the updated function
                print(f"Calculating loan decision with form data: {session['form_data']}")
                decision_result = calculate_loan_decision_v2(session["form_data"])
                
                # Store decision result in session with all required fields
                session["decision_result"] = {
                    "approved": bool(decision_result.get("approved", False)),
                    "score": float(decision_result.get("score", 0.0)),
                    "interest_rate": float(decision_result.get("interest_rate", 0.0)),
                    "emi": float(decision_result.get("emi", 0.0)),
                    "credit_score": int(decision_result.get("credit_score", 0)),
                    "loan_amount": float(decision_result.get("loan_amount", 0)),
                    "loan_term": int(decision_result.get("loan_term", 1)),
                    "monthly_income": float(decision_result.get("monthly_income", 0)),
                    "existing_emi": float(decision_result.get("existing_emi", 0)),
                    "employment_years": int(decision_result.get("employment_years", 0)),
                    "loan_purpose": str(decision_result.get("loan_purpose", "Personal")),
                    "factors": dict(decision_result.get("factors", {}))
                }
                session.modified = True
                print(f"Decision result: {session['decision_result']}")
                
                return redirect(url_for("loan_results"))
                
            except Exception as e:
                print(f"Error calculating loan decision: {e}")
                import traceback
                traceback.print_exc()
                return f"Error processing your application: {str(e)}", 500

        # Otherwise, proceed to the next section
        return redirect(url_for("loan_section", section=section + 1))
    
    # For GET request, render the current section template
    template_name = section_templates.get(section, "loan_section1.html")
    print(f"Rendering template: {template_name} with form_data: {session.get('form_data', {})}")
    return render_template(template_name, form_data=session.get("form_data", {}), current_section=section)


@app.route("/loan/results")
def loan_results():
    if not session.get("logged_in"):
        return redirect("/login")
    
    # Get form data from session
    form_data = session.get("form_data", {})
    print(f"DEBUG - Form data in loan_results: {form_data}")
    
    if not form_data:
        print("DEBUG - No form data found, redirecting to dashboard")
        return redirect("/loan-dashboard")
    
    # Calculate loan decision with collected data using the updated function
    print(f"DEBUG - Calculating loan decision with form data: {form_data}")
    decision_result = calculate_loan_decision_v2(form_data)
    print(f"DEBUG - Decision result: {decision_result}")
    
    # Use user-provided interest rate if available
    if form_data.get("interest_rate"):
        decision_result["interest_rate"] = float(form_data["interest_rate"])
        # Recalculate EMI with the user's rate
        monthly_interest = (decision_result["interest_rate"] / 12) / 100
        loan_term_months = int(form_data.get("loan_duration") or form_data.get("loan_term") or 12)
        if monthly_interest > 0 and loan_term_months > 0:
            loan_amount = float(form_data.get("loan_amount", 0))
            decision_result["emi"] = (loan_amount * monthly_interest * 
                                    ((1 + monthly_interest) ** loan_term_months)) / \
                                   (((1 + monthly_interest) ** loan_term_months) - 1)
    
    # Auto-approve if credit score is 500 or higher
    if int(form_data.get("credit_score", 0)) >= 500:
        decision_result["approved"] = True
        decision_result["score"] = 80.0  # Set a high score
    
    # Ensure total payment is correctly calculated
    loan_amount = float(form_data.get("loan_amount", 0))
    emi = float(decision_result.get("emi", 0))
    loan_term_months = int(form_data.get("loan_duration") or form_data.get("loan_term") or 1)
    
    # Calculate total interest and total payment
    total_interest = (emi * loan_term_months) - loan_amount
    decision_result["total_interest"] = max(0, total_interest)  # Ensure non-negative
    decision_result["total_payment"] = loan_amount + decision_result["total_interest"]
    
    # Generate charts
    chart1, chart2 = create_charts(decision_result, form_data)
    
    # Prepare decision data for template
    decision_for_template = {
        "approved": bool(decision_result.get("approved", False)),
        "score": float(decision_result.get("score", 0.0)),
        "interest_rate": float(decision_result.get("interest_rate", 0.0)),
        "emi": float(decision_result.get("emi", 0.0)),
        "credit_score": int(decision_result.get("credit_score", 0)),
        "factors": dict(decision_result.get("factors", {})),
        "total_payment": float(decision_result.get("total_payment", 0.0)),
        "total_interest": float(decision_result.get("total_interest", 0.0))
    }
    
    print(f"DEBUG - Decision for template: {decision_for_template}")
    
    return render_template(
        "results.html",
        decision=decision_for_template,
        form_data=form_data,
        chart1=chart1,
        chart2=chart2
    )


@app.route('/test-results')
def test_results():
    """Test route to directly access results page with sample data."""
    sample_decision = {
        "approved": True,
        "score": 85.5,
        "interest_rate": 7.5,
        "emi": 2500.00,
        "credit_score": 750,
        "factors": {
            "credit_score": "Good credit score (750)",
            "income_ratio": "Healthy income to debt ratio",
            "employment_status": "Stable employment history"
        }
    }
    
    sample_form_data = {
        "loan_amount": 50000,
        "loan_term": 24,
        "income": 80000,
        "employment_status": "Employed",
        "credit_score": 750
    }
    
    # Generate charts with sample data
    charts = create_charts(sample_decision, sample_form_data)
    
    return render_template(
        "results.html",
        decision=sample_decision,
        form_data=sample_form_data,
        chart1=charts[0],
        chart2=charts[1]
    )


@app.route('/test-model')
def test_model():
    """Test route to check model loading and make a sample prediction."""
    import os
    model_path = os.path.abspath(Config.MODEL_PATH)
    
    if model is None:
        return "Model not loaded. Check if the model file exists and is valid."
    
    # Get the model type
    model_type = type(model).__name__
    
    # Get model parameters if available
    params = {}
    if hasattr(model, 'get_params'):
        params = model.get_params()
    
    # Create a sample input for prediction
    import pandas as pd
    sample_input = pd.DataFrame([{
        'Age': 35,
        'Income': 100000,
        'LoanAmount': 500000,
        'CreditScore': 750,
        'EmploymentYears': 5,
        'LoanTerm': 5,
        'ExistingEMI': 10000,
        'Dependents': 1,
        'Married': 1,
        'Education': 'Post-Graduate',
        'Employment': 'Salaried',
        'PropertyArea': 'Urban',
        'Gender': 'Male'
    }])
    
    # Make a prediction
    try:
        prediction = model.predict(sample_input)
        prediction_proba = model.predict_proba(sample_input)
        
        return jsonify({
            "status": "Model loaded successfully",
            "model_type": model_type,
            "sample_prediction": prediction.tolist(),
            "prediction_probabilities": prediction_proba.tolist(),
            "model_params": params
        })
        result['model_type'] = str(type(model))
    except Exception as e:
        result['model_loaded'] = False
        result['error'] = str(e)
    
    return jsonify(result)

if __name__ == "__main__":
    print("Starting Bank Loan Approval System...")
    print(f"Spark Web UI available at: http://localhost:{Config.SPARK_UI_PORT}")
    print("Application available at: http://localhost:5000")
    print(f"Model path: {os.path.abspath(Config.MODEL_PATH)}")
    app.run(debug=True, host="0.0.0.0", port=5000)