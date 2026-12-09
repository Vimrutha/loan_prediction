from types import SimpleNamespace
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env", override=True)

from app.ml_models.genai_recommendations import generate_genai_recommendations

loan = SimpleNamespace(
    applicant_income=25000,
    coapplicant_income=0,
    loan_amount=1500000,
    loan_term_months=60,
    credit_history=0,
)

reason = "Credit history is not available and the loan amount is high compared to income."
print(generate_genai_recommendations(loan, reason, 28.5))