# Configuration file for Bank Loan System
from datetime import timedelta


class Config:
    # Flask Configuration
    SECRET_KEY = "bank-loan-system-secret-key-2024"
    DEBUG = True

    # Session Configuration
    PERMANENT_SESSION_LIFETIME = timedelta(hours=24)
    SESSION_COOKIE_SECURE = False  # Set to True in production with HTTPS
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'

    # Spark Configuration - Optimized for Bank Loan System
    SPARK_APP_NAME = "BankLoanApprovalSystem"
    SPARK_MASTER = "local[*]"  # Use all available cores
    SPARK_UI_PORT = "4040"

    # Spark Executor Configuration
    SPARK_EXECUTOR_CORES = 1  # 1 core per task in local mode
    SPARK_EXECUTOR_MEMORY = "512m"  # Memory per executor
    SPARK_EXECUTOR_MEMORY_OVERHEAD = "256m"  # Off-heap memory

    # Driver Configuration
    SPARK_DRIVER_CORES = 2
    SPARK_DRIVER_MEMORY = "2g"

    # Job Configuration - Force parallelization even for small data
    SPARK_NUM_EXECUTORS = 4
    SPARK_MAX_RESULT_SIZE = "2g"
    SPARK_DEFAULT_PARALLELISM = 4  # Minimum 4 partitions
    
    # Critical: Force partitioning for small data
    SPARK_SQL_SHUFFLE_PARTITIONS = 4  # Force 4 shuffle partitions
    SPARK_SQL_ADAPTIVE_ENABLED = False  # Disable for consistent metrics
    
    # Repartition configuration
    SPARK_RDD_PARTITIONS = 4  # Force RDD to have 4 partitions minimum

    # Serialization & Compression
    SPARK_SERIALIZER = "org.apache.spark.serializer.KryoSerializer"
    SPARK_RDD_COMPRESSION = True
    SPARK_SHUFFLE_COMPRESS = True

    # Network & Timeout
    SPARK_NETWORK_TIMEOUT = 120  # seconds
    SPARK_EXECUTOR_HEARTBEAT_INTERVAL = 10  # seconds
    
    # Task scheduling for better visibility
    SPARK_LOCALITY_WAIT = "0s"  # Don't wait for data locality (force distribution)
    SPARK_LOCALITY_WAIT_NODE = "0s"
    SPARK_LOCALITY_WAIT_RACK = "0s"

    # ML Model Path
    MODEL_PATH = "data/model.pkl"
    DATA_PATH = "data/loan_data.csv"

    # Loan Decision Thresholds
    MIN_CREDIT_SCORE = 550  # Lowered from 600 to 550
    MIN_INCOME_RATIO = 0.3  # EMI/Income ratio (lowered from 0.4)
    MAX_DEBT_RATIO = 0.6  # Total Debt/Income ratio (increased from 0.5)

    # Interest Rates based on Credit Score
    INTEREST_RATES = {
        "excellent": 7.5,  # 750+
        "good": 8.5,      # 700-749
        "fair": 10.5,     # 650-699
        "average": 13.5,  # 600-649 (slightly higher rate)
        "below_average": 15.0,  # 550-599 (new category)
        "poor": 17.5,     # <550 (new category for very low scores)
    }

    # Approval Weights - Adjusted to be more balanced
    WEIGHTS = {
        "credit_score": 0.25,  # Reduced from 0.3
        "income_ratio": 0.2,   # Reduced from 0.25
        "employment": 0.2,     # Increased from 0.15
        "loan_amount": 0.15,   # Increased from 0.1
        "debt_ratio": 0.1,     # Same
        "savings": 0.05,       # Same
        "education": 0.05,     # Same
    }