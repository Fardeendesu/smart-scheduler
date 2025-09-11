# services/service_manager.py
# ----------------------------------
"""
Service Manager: Orchestrates Scheduler and Prediction Engines.
Runs scheduling, predictions, and provides structured outputs for API or frontend.
"""

from utils.db import get_db
from utils.logger import get_logger
from utils.resources import get_teacher_load, get_section_load
from services.scheduler_engine import run_scheduler
from services.prediction_engine import run_prediction

logger = get_logger(__name__)

# -----------------------------
# Main Orchestration Function
# -----------------------------
def run_services(target_prediction: str = "load", horizon: int = 1) -> dict:
    """
    Runs both scheduler and prediction engines.
    
    Args:
        target_prediction (str): target column for prediction engine
        horizon (int): prediction horizon (optional)
    
    Returns:
        dict: structured results with scheduler output and predictions
    """
    result = {"status": "success", "scheduler": {}, "prediction": {}}

    with get_db() as db:
        # -----------------------------
        # Run Scheduler Engine
        # -----------------------------
        try:
            scheduler_output = run_scheduler(db)
            result["scheduler"] = scheduler_output
            logger.info("Scheduler executed successfully.")
        except Exception as e:
            logger.error(f"Scheduler failed: {e}")
            result["scheduler"] = {"status": "failure", "error": str(e)}

        # -----------------------------
        # Run Prediction Engine
        # -----------------------------
        try:
            prediction_output = run_prediction(db, target=target_prediction, horizon=horizon)
            result["prediction"] = prediction_output
            logger.info("Prediction engine executed successfully.")
        except Exception as e:
            logger.error(f"Prediction engine failed: {e}")
            result["prediction"] = {"status": "failure", "error": str(e)}

        # -----------------------------
        # Optional: Compute Teacher/Section Loads
        # -----------------------------
        try:
            teachers = db.query(run_scheduler.__annotations__.get('db', None)).all()  # Example fetch
            result["teacher_loads"] = {}
            for teacher_id in [t.id for t in teachers]:
                result["teacher_loads"][teacher_id] = get_teacher_load(db, teacher_id)
            
            # Similarly for sections
            sections = db.query(run_scheduler.__annotations__.get('db', None)).all()  # Example fetch
            result["section_loads"] = {}
            for section_id in [s.id for s in sections]:
                result["section_loads"][section_id] = get_section_load(db, section_id)

            logger.info("Teacher and Section loads computed successfully.")
        except Exception as e:
            logger.warning(f"Failed to compute teacher/section loads: {e}")
            result["teacher_loads"] = {}
            result["section_loads"] = {}

    return result

# -----------------------------
# Optional: Standalone Runner
# -----------------------------
if __name__ == "__main__":
    output = run_services(target_prediction="load", horizon=1)
    import pprint
    pprint.pprint(output)
