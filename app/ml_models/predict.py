import joblib
import pandas as pd
import logging

from pathlib import Path

from .feature_engineering import engineer_features
from .rejection_explanation import generate_rejection_explanation
from .genai_recommendations import generate_genai_recommendations

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "loan_prediction_model.pkl"

model_package = joblib.load(MODEL_PATH)

model = model_package["model"]
threshold = model_package["threshold"]


def predict_loan(loan):
    try:
        # 1. Prepare input data
        input_data = pd.DataFrame([{
            "Gender": loan.gender,
            "Married": loan.married,
            "Dependents": loan.dependents,
            "Education": loan.education,
            "Self_Employed": loan.self_employed,
            "ApplicantIncome": loan.applicant_income,
            "CoapplicantIncome": loan.coapplicant_income,
            # Rupees to dataset thousands
            "LoanAmount": loan.loan_amount / 1000,
            "Loan_Amount_Term": loan.loan_term_months,
            "Credit_History": loan.credit_history,
            "Property_Area": loan.property_area,
        }])
        logger.info("Input data prepared")

        # 2. Feature engineering
        input_features = engineer_features(input_data)
        logger.info("Feature engineering completed")

        # 3. ML prediction
        probabilities = model.predict_proba(input_features)
        positive_class_index = list(model.classes_).index(1)
        eligible_probability = probabilities[0, positive_class_index]

        # 4. Apply threshold
        prediction = int(eligible_probability >= threshold)
        result = "Approved" if prediction == 1 else "Rejected"
        logger.info("ML prediction: %s", result)

        # 5. Rejection explanation + GenAI recommendations
        if prediction == 0:
            try:
                
                reason_data = generate_rejection_explanation(loan)

                if isinstance(reason_data, dict):
                    reasons = reason_data.get("reasons", [])
                    suggestions = reason_data.get("suggestions", [])
                    reason_lines = []

                    if reasons:
                        reason_lines.append("Possible reasons:")
                        reason_lines.extend(f"• {item}" for item in reasons)

                    if suggestions:
                        reason_lines.append("Suggested actions:")
                        reason_lines.extend(f"• {item}" for item in suggestions)

                    reason = "\n".join(reason_lines)

                    if not reason:
                        reason = "Application did not meet the eligibility criteria."
                else:
                    reason = str(reason_data)
            except Exception:
                logger.exception("Rejection explanation failed")
                reason = "Application did not meet the eligibility criteria."

            loan.reason_for_rejection = reason

            logger.info("Calling Groq API")
            try:
                recommendations = generate_genai_recommendations(
                    loan, reason, eligible_probability * 100
                )
            except Exception:
                logger.exception("Groq API failed")
                recommendations = (
                    "AI recommendations are temporarily unavailable. "
                    "Please try again later."
                )

            loan.genai_recommendations = recommendations

        else:
            logger.info("Approved: Groq API skipped")
            loan.reason_for_rejection = None
            loan.genai_recommendations = None

        # 6. Save to database
        loan.save()
        logger.info("Loan prediction completed successfully")

        # 7. Return response
        return {
            "prediction": prediction,
            "result": result,
            "probability": round(float(eligible_probability * 100), 2),
            "reason_for_rejection": loan.reason_for_rejection,
            "genai_recommendations": loan.genai_recommendations,
        }

    except Exception:
        logger.exception("Loan prediction failed")
        raise