#!/usr/bin/env python3
"""Fix the run_spark_analytics function to add delays"""

# Read the file
with open('app.py', 'r') as f:
    content = f.read()

# Find the function and replace it
import re

old_pattern = r"def run_spark_analytics\(form_data=None\):.*?(?=\ndef get_spark_metrics)"

new_function = '''def run_spark_analytics(form_data=None):
    """Run Spark analytics with explicit delays to create visible tasks."""
    if not spark:
        print("⚠ Spark not available, skipping analytics")
        return False
    
    try:
        print("\\n" + "="*70)
        print("📊 SPARK ANALYTICS: Processing Loan Applications")
        print("="*70)
        
        # Generate sample data
        pdf = generate_sample_loan_data(num_records=100, current_form_data=form_data)
        spark_df = spark.createDataFrame(pdf)
        
        # Force 4 partitions
        spark_df = spark_df.repartition(4)
        
        print(f"\\n📈 Processing 101 records across 4 partitions...")
        print(f"⚙️  Creating jobs with visible task assignments\\n")
        
        # Define UDF with 2-second delay per task
        def delayed_process(value):
            time.sleep(2)  # 2 second delay per partition task
            return int(value) if value is not None else 0
        
        delay_udf = udf(delayed_process, IntegerType())
        
        # JOB 1: Apply delay UDF - creates 4 visible tasks
        print("🔄 Job 1: Processing Credit Scores (2 sec delay)...")
        spark_df_delayed = spark_df.withColumn("ProcessedScore", delay_udf(col("CreditScore")))
        count1 = spark_df_delayed.count()
        print(f"  ✓ Completed: {count1} records, 4 tasks executed")
        
        # JOB 2: Categorization
        print("\\n🔄 Job 2: Credit Range Categories...")
        spark_df = spark_df.withColumn(
            "CreditRange",
            when(col("CreditScore") >= 750, "Excellent")
            .when(col("CreditScore") >= 700, "Good")
            .when(col("CreditScore") >= 650, "Fair")
            .otherwise("Poor")
        )
        spark_df.count()
        print("  ✓ Completed: 4 tasks")
        
        # JOB 3: Risk categorization
        print("\\n🔄 Job 3: Loan Risk Assessment...")
        spark_df = spark_df.withColumn(
            "LoanRisk",
            when((col("CreditScore") >= 700) & (col("Income") > 50000), "Low")
            .when((col("CreditScore") >= 650) & (col("Income") > 40000), "Medium")
            .otherwise("High")
        )
        spark_df.count()
        print("  ✓ Completed: 4 tasks")
        
        # JOB 4: Shuffle aggregation - credit range
        print("\\n🔄 Job 4: Aggregating by Credit Range (Shuffle)...")
        credit_agg = spark_df.groupBy("CreditRange").count().collect()
        print(f"  ✓ Completed: {len(credit_agg)} groups, Shuffle + Reduce tasks")
        
        # JOB 5: Employment aggregation
        print("\\n🔄 Job 5: Employment Distribution...")
        emp_agg = spark_df.groupBy("Employment").agg({"Income": "avg"}).collect()
        print(f"  ✓ Completed: {len(emp_agg)} employment types")
        
        # JOB 6: Multiple column grouping
        print("\\n🔄 Job 6: Risk vs Credit Cross-tab...")
        cross_agg = spark_df.groupBy("CreditRange", "LoanRisk").count().collect()
        print(f"  ✓ Completed: {len(cross_agg)} combinations")
        
        # JOB 7: Final stats
        print("\\n🔄 Job 7: Computing Statistics...")
        stats = spark_df.agg({"LoanAmount": "sum", "Age": "avg"}).collect()
        print(f"  ✓ Completed: Statistics aggregated")
        
        print(f"\\n{'='*70}")
        print(f"✓ SPARK ANALYTICS COMPLETE!")
        print(f"✓ 7 Jobs Executed")
        print(f"✓ Job 1: 4 Map Tasks (each 2 seconds)")
        print(f"✓ Jobs 2-3: 4 Map Tasks each")
        print(f"✓ Jobs 4-7: Shuffle + Reduce operations")
        print(f"✓ Total Duration: ~8+ seconds")
        print(f"✓ View at: http://localhost:4040/executors")
        print(f"{'='*70}\\n")
        
        return True
    except Exception as e:
        print(f"\\n⚠ Spark analytics error: {e}")
        import traceback
        traceback.print_exc()
        return False

'''

# Replace the function
content = re.sub(old_pattern, new_function + "\n", content, flags=re.DOTALL)

# Write back
with open('app.py', 'w') as f:
    f.write(content)

print("✓ Fixed run_spark_analytics function!")
print("✓ Added 2-second delays for visible tasks")
print("✓ Ready to restart app")