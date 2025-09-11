# services/service_manager.py
# ----------------------------------
"""
Service Manager: Orchestrates Scheduler, Fallback, Substitution, Prediction Engines,
and sends notifications to affected teachers.
"""

from utils.db import get_db
from utils.logger import get_logger
from utils.resources import get_teacher_load, get_section_load
from utils.notifier import send_notification

from services.scheduler_engine import run_scheduler
from services.prediction_engine import run_prediction
from services.fallback_handler import handle_fallback
from services.substitution_logic import apply_substitution

logger = get_logger(__name__)

# -----------------------------
# Main Orchestration Function
# -----------------------------
def run_services(target_prediction: str = "load", horizon: int = 1) -> dict:
    """
    Runs scheduler, applies fallback/substitution logic,
    runs prediction engine, and notifies teachers.

    Args:
        target_prediction (str): target column for prediction engine
        horizon (int): prediction horizon (optional)

    Returns:
        dict: structured results with scheduler, substitutions, predictions, and loads
    """
    result = {
        "status": "success",
        "scheduler": {},
        "substitution": {},
        "prediction": {},
        "teacher_loads": {},
        "section_loads": {}
    }

    with get_db() as db:
        # -----------------------------
        # Run Scheduler Engine
        # -----------------------------
        try:
            scheduler_output = run_scheduler(db)
            result["scheduler"] = scheduler_output
            logger.info("Scheduler executed successfully.")

            # Notify all teachers about timetable update
            from models.teacher import Teacher
            teacher_emails = [teacher.email for teacher in db.query(Teacher).all() if teacher.email]
            if teacher_emails:
                send_notification(
                    message="Your timetable has been updated.",
                    recipients=teacher_emails
                )

        except Exception as e:
            logger.error(f"Scheduler failed: {e}")
            result["scheduler"] = {"status": "failure", "error": str(e)}

            # -----------------------------
            # Run fallback if scheduler fails
            # -----------------------------
            try:
                fallback_output = handle_fallback(db)
                result["scheduler"]["fallback"] = fallback_output
                logger.info("Fallback handler executed successfully.")
            except Exception as fb_err:
                logger.error(f"Fallback handler failed: {fb_err}")
                result["scheduler"]["fallback"] = {"status": "failure", "error": str(fb_err)}

        # -----------------------------
        # Apply Substitution Logic
        # -----------------------------
        try:
            substitution_output = apply_substitution(db)
            result["substitution"] = substitution_output
            logger.info("Substitution logic applied successfully.")

            # Notify affected teachers about substitutions
            affected_teachers = substitution_output.get("affected_teachers", [])
            if affected_teachers:
                send_notification(
                    message="A substitution has been applied in your timetable.",
                    recipients=affected_teachers
                )

        except Exception as sub_err:
            logger.error(f"Substitution logic failed: {sub_err}")
            result["substitution"] = {"status": "failure", "error": str(sub_err)}

        # -----------------------------
        # Run Prediction Engine
        # -----------------------------
        try:
            prediction_output = run_prediction(db, target=target_prediction, horizon=horizon)
            result["prediction"] = prediction_output
            logger.info("Prediction engine executed successfully.")
        except Exception as pred_err:
            logger.error(f"Prediction engine failed: {pred_err}")
            result["prediction"] = {"status": "failure", "error": str(pred_err)}

        # -----------------------------
        # Compute Teacher & Section Loads
        # -----------------------------
        try:
            from models.teacher import Teacher
            from models.section import Section

            teachers = db.query(Teacher).all()
            sections = db.query(Section).all()

            for teacher in teachers:
                result["teacher_loads"][teacher.id] = get_teacher_load(db, teacher.id)
            for section in sections:
                result["section_loads"][section.id] = get_section_load(db, section.id)

            logger.info("Teacher and Section loads computed successfully.")
        except Exception as load_err:
            logger.warning(f"Failed to compute teacher/section loads: {load_err}")
            result["teacher_loads"] = {}
            result["section_loads"] = {}

    return result

# -----------------------------
# Optional: Standalone Runner
# -----------------------------
if __name__ == "__main__":
    import pprint
    output = run_services(target_prediction="load", horizon=1)
    pprint.pprint(output)
