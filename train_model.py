import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.metrics import accuracy_score, classification_report
from sklearn.impute import SimpleImputer
import joblib
import os

# Create data directory if it doesn't exist
os.makedirs('data', exist_ok=True)

# Load the dataset
data_path = 'data/loan_data.csv'
df = pd.read_csv(data_path)

# Display basic info about the dataset
print("Dataset Info:")
print(df.info())
print("\nFirst few rows of the dataset:")
print(df.head())

# Define features and target
X = df.drop(['LoanID', 'LoanStatus'], axis=1)  # Drop LoanID as it's just an identifier
y = df['LoanStatus']  # Target variable (Y/N)

# Define categorical and numerical features
categorical_features = ['Education', 'Employment', 'PropertyArea', 'Gender', 'Married']
numerical_features = ['Age', 'Income', 'LoanAmount', 'CreditScore', 'EmploymentYears', 'LoanTerm', 'ExistingEMI', 'Dependents']

# Create a column transformer for preprocessing
preprocessor = ColumnTransformer(
    transformers=[
        ('num', Pipeline([
            ('imputer', SimpleImputer(strategy='median')),
            ('scaler', StandardScaler())
        ]), numerical_features),
        ('cat', Pipeline([
            ('imputer', SimpleImputer(strategy='most_frequent')),
            ('onehot', OneHotEncoder(handle_unknown='ignore'))
        ]), categorical_features)
    ])

# Create a pipeline with preprocessing and model
pipeline = Pipeline([
    ('preprocessor', preprocessor),
    ('classifier', RandomForestClassifier(
        n_estimators=100,
        max_depth=10,
        random_state=42,
        class_weight='balanced'  # Handle class imbalance if any
    ))
])

# Split the data into training and testing sets
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

# Train the model
print("\nTraining the model...")
pipeline.fit(X_train, y_train)

# Make predictions
y_pred = pipeline.predict(X_test)
y_pred_proba = pipeline.predict_proba(X_test)[:, 1]  # Get probabilities for the positive class

# Evaluate the model
print("\nModel Evaluation:")
print(f"Accuracy: {accuracy_score(y_test, y_pred):.4f}")
print("\nClassification Report:")
print(classification_report(y_test, y_pred))

# Save the model
model_path = 'data/model.pkl'
joblib.dump(pipeline, model_path)
print(f"\nModel saved to {model_path}")

# Print feature importances if available
try:
    # Get feature names after one-hot encoding
    feature_names = numerical_features.copy()
    ohe = pipeline.named_steps['preprocessor'].named_transformers_['cat'].named_steps['onehot']
    cat_feature_names = ohe.get_feature_names_out(categorical_features)
    feature_names.extend(cat_feature_names)
    
    # Get feature importances
    importances = pipeline.named_steps['classifier'].feature_importances_
    
    # Create a DataFrame for better visualization
    feature_importance = pd.DataFrame({
        'Feature': feature_names,
        'Importance': importances
    }).sort_values('Importance', ascending=False)
    
    print("\nFeature Importances:")
    print(feature_importance.head(10))  # Show top 10 most important features
    
except Exception as e:
    print(f"\nCould not extract feature importances: {e}")

print("\nModel training and evaluation completed!")
