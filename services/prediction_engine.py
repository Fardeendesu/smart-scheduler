# prediction_engine.py
# ----------------------------------
"""
Prediction Engine for Timetable and Resource Optimization.
Uses ML-based or heuristic predictions to forecast subject load,
classroom utilization, or teacher assignment efficiency.

Exports:
    run_prediction(db: Session, target: str, horizon: int) -> dict
"""

import logging
from sqlalchemy.orm import Session
import pandas as pd
import numpy as np

# Optional: Scikit-learn for ML predictions
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split

# Import your existing models
from models.section import Section
from models.subject import Subject
from models.employee import Employee

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# -----------------------------
# Helper functions
# -----------------------------
def fetch_data(db: Session) -> pd.DataFrame:
    """
    Fetches relevant data from DB and converts it to a DataFrame.
    """
    try:
        # Example: Merge section, subject, and employee data
        sections = db.query(Section).all()
        subjects = db.query(Subject).all()
        employees = db.query(Employee).all()

        # Convert to DataFrame for processing
        df_sections = pd.DataFrame([s.__dict__ for s in sections])
        df_subjects = pd.DataFrame([s.__dict__ for s in subjects])
        df_employees = pd.DataFrame([e.__dict__ for e in employees])

        # Merge as needed (this is just an example)
        df = df_sections.merge(df_subjects, how='left', left_on='subject_id', right_on='id')
        df = df.merge(df_employees, how='left', left_on='teacher_id', right_on='id')
        return df

    except Exception as e:
        logger.error(f"Error fetching data: {e}")
        return pd.DataFrame()


def preprocess_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Cleans and prepares data for prediction.
    """
    if df.empty:
        return df

    # Example preprocessing
    df.fillna(0, inplace=True)
    # Convert categorical columns to numeric if needed
    df['subject_type'] = df['subject_type'].astype('category').cat.codes
    return df


def train_predictive_model(df: pd.DataFrame, target: str) -> LinearRegression:
    """
    Trains a simple linear regression model for prediction.
    """
    try:
        X = df.drop(columns=[target], errors='ignore')
        y = df[target]
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

        model = LinearRegression()
        model.fit(X_train, y_train)

        score = model.score(X_test, y_test)
        logger.info(f"Model trained with R^2 score: {score:.3f}")
        return model

    except Exception as e:
        logger.error(f"Model training failed: {e}")
        return None


def make_predictions(model: LinearRegression, df: pd.DataFrame) -> pd.Series:
    """
    Generates predictions using the trained model.
    """
    try:
        if model is None or df.empty:
            logger.warning("No model or data available. Using fallback predictions.")
            return pd.Series(np.zeros(len(df)))

        X = df.drop(columns=['target'], errors='ignore')
        predictions = model.predict(X)
        return pd.Series(predictions)

    except Exception as e:
        logger.error(f"Prediction failed: {e}")
        return pd.Series(np.zeros(len(df)))


# -----------------------------
# Main Engine
# -----------------------------
def run_prediction(db: Session, target: str = 'load', horizon: int = 1) -> dict:
    """
    Runs the prediction pipeline.

    Args:
        db (Session): SQLAlchemy DB session
        target (str): target column to predict
        horizon (int): prediction horizon (optional, for future extension)

    Returns:
        dict: predictions and metadata
    """
    try:
        df = fetch_data(db)
        df = preprocess_data(df)
        model = train_predictive_model(df, target)
        predictions = make_predictions(model, df)

        result = {
            "status": "success",
            "predictions": predictions.tolist(),
            "num_records": len(df),
            "target": target
        }
        return result

    except Exception as e:
        logger.error(f"Prediction engine failed: {e}")
        return {
            "status": "failure",
            "predictions": [],
            "error": str(e)
        }


# -----------------------------
# Optional: Standalone test run
# -----------------------------
if __name__ == "__main__":
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    # Example: Create a test session
    engine = create_engine('sqlite:///test.db')
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()

    output = run_prediction(db, target='load')
    print(output)
