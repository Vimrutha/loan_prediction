# import os
# import json
# import logging

# from groq import Groq

# logger = logging.getLogger(__name__)

# GROQ_MODEL = os.environ.get("GROQ_MODEL", "openai/gpt-oss-20b")

# SYSTEM_PROMPT = (
#     "You are a financial loan improvement assistant. "
#     "Use simple English with headings and bullet points. "
#     "Base suggestions only on the data given; do not invent details. "
#     "Do not guarantee approval or invent a credit score. "
#     "credit_history is a binary dataset feature, not a real credit score. "
#     "estimated_monthly_principal excludes interest; do not present it as a bank EMI. "
#     "principal_to_income_ratio_percent excludes interest; the real EMI will be higher. "
#     "Do not claim every factor caused the rejection."
# )


# def _get_client():
#     api_key = os.environ.get("GROQ_API_KEY")
#     if not api_key:
#         raise RuntimeError("GROQ_API_KEY is not set")
#     return Groq(api_key=api_key)


# def generate_genai_recommendations(loan, rejection_reason, eligible_probability):
#     client = _get_client()

#     # 1. Financial calculations
#     total_monthly_income = loan.applicant_income + loan.coapplicant_income
#     loan_tenure = loan.loan_term_months

#     monthly_principal = (
#         loan.loan_amount / loan_tenure if loan_tenure > 0 else 0
#     )
#     principal_to_income_ratio = (
#         monthly_principal / total_monthly_income * 100
#         if total_monthly_income > 0 else 0
#     )

#     # 2. Applicant information sent to the model
#     applicant_data = {
#         "monthly_income": total_monthly_income,
#         "annual_income": total_monthly_income * 12,
#         "loan_amount": loan.loan_amount,
#         "loan_tenure_months": loan_tenure,
#         "estimated_monthly_principal": round(monthly_principal, 2),
#         "principal_to_income_ratio_percent": round(principal_to_income_ratio, 2),
#         "credit_history": loan.credit_history,
#         "eligible_probability": round(eligible_probability, 2),
#         "rejection_reason": str(rejection_reason),
#     }

#     # 3. User prompt
#     user_prompt = f"""
# An applicant's loan application has been rejected.

# Applicant information:
# {json.dumps(applicant_data, indent=4)}

# Generate a personalized loan improvement report with these sections:
# 1. Why the application may have faced difficulties.
# 2. Loan amount reduction and how it improves affordability.
# 3. Loan tenure adjustment (lower monthly repayment, but possibly higher total interest).
# 4. Income improvement (documented extra income or a suitable co-applicant).
# 5. Credit history improvement (if credit_history is 0: check the credit report,
#    fix errors, clear overdue payments, repay on time).
# 6. Practical action plan before applying again.
# """

#     # 4. Call Groq
#     response = client.chat.completions.create(
#         model=GROQ_MODEL,
#         messages=[
#             {"role": "system", "content": SYSTEM_PROMPT},
#             {"role": "user", "content": user_prompt},
#         ],
#         temperature=0.4,
#         max_tokens=6000,
#         reasoning_effort="low",
#     )

#     # 5. Return the report
#     text = (response.choices[0].message.content or "").strip()
#     if not text:
#         raise ValueError("Groq returned an empty response")

#     logger.info("Groq recommendations generated (%d characters)", len(text))
#     return text




import os
import json
import logging
from dotenv import load_dotenv

load_dotenv()

from groq import Groq

logger = logging.getLogger(__name__)

GROQ_MODEL = os.environ.get("GROQ_MODEL", "openai/gpt-oss-20b")

# Adjustable limits used to decide which problems get listed
EMI_RATIO_LIMIT = 30        # monthly principal as % of monthly income
LOAN_TO_INCOME_LIMIT = 3    # loan amount as a multiple of annual income

SYSTEM_PROMPT = (
    "You are a loan advisor writing short, plain-English feedback. "
    "Amounts are in Indian rupees. "
    "Use only the facts given; do not invent numbers, rules or timelines. "
    "Do not guarantee approval or mention any credit score value. "
    "credit_history is a 0/1 dataset feature, not a real credit score. "
    "Monthly principal excludes interest, so it is not a bank EMI. "
    "Keep every point brief."
)


def _get_client():
    api_key = os.environ.get("GROQ_API_KEY")
    print(api_key)
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is not set")
    return Groq(api_key=api_key)


def _build_ranked_factors(loan, total_monthly_income, monthly_principal, principal_ratio):
    """Return problem areas already sorted by importance (most important first)."""
    factors = []
    annual_income = total_monthly_income * 12
    loan_to_income = loan.loan_amount / annual_income if annual_income > 0 else 0
    tenure = loan.loan_term_months

    # Rank 1: credit history
    if loan.credit_history == 0:
        factors.append({
            "factor": "Credit history",
            "detail": "credit_history is 0 (negative or missing record)",
            "fix_hint": (
                "check the credit report, correct errors, clear overdue "
                "payments and repay on time"
            ),
        })

    # No income at all
    if total_monthly_income <= 0:
        factors.append({
            "factor": "Income",
            "detail": "no documented monthly income",
            "fix_hint": "add documented income or a co-applicant with income",
        })

    # Rank 2: repayment burden (EMI)
    if principal_ratio >= EMI_RATIO_LIMIT:
        affordable_loan = total_monthly_income * (EMI_RATIO_LIMIT / 100) * tenure
        factors.append({
            "factor": "Repayment burden (EMI)",
            "detail": (
                f"monthly principal {round(monthly_principal)} is "
                f"{round(principal_ratio, 1)}% of monthly income "
                f"{round(total_monthly_income)} (before interest)"
            ),
            "fix_hint": (
                f"reduce the loan to about {round(affordable_loan)}, "
                "or add a co-applicant, or choose a longer tenure"
            ),
        })

    # Rank 3: loan size versus income
    if loan_to_income >= LOAN_TO_INCOME_LIMIT:
        factors.append({
            "factor": "Loan amount vs income",
            "detail": (
                f"loan is {round(loan_to_income, 1)} times the annual income "
                f"of {round(annual_income)}"
            ),
            "fix_hint": (
                f"request about {round(LOAN_TO_INCOME_LIMIT * annual_income)} "
                "or less, or show higher income"
            ),
        })

    # Fallback if nothing above applies
    if not factors:
        factors.append({
            "factor": "Overall profile",
            "detail": "the model scored the overall profile below the approval threshold",
            "fix_hint": "improve credit record and income, or request a smaller loan",
        })

    return factors


def generate_genai_recommendations(loan, rejection_reason, eligible_probability):
    client = _get_client()

    # 1. Financial calculations
    total_monthly_income = loan.applicant_income + loan.coapplicant_income
    tenure = loan.loan_term_months

    monthly_principal = loan.loan_amount / tenure if tenure > 0 else 0
    principal_ratio = (
        monthly_principal / total_monthly_income * 100
        if total_monthly_income > 0 else 0
    )

    # 2. Ranked problem areas (decided in code, not by the AI)
    ranked_factors = _build_ranked_factors(
        loan, total_monthly_income, monthly_principal, principal_ratio
    )

    applicant_data = {
        "monthly_income": total_monthly_income,
        "loan_amount": loan.loan_amount,
        "loan_tenure_months": tenure,
        "approval_probability_percent": round(eligible_probability, 2),
    }

    # 3. Prompt
    user_prompt = f"""
An ML model rejected this loan application.

Problem areas, most important first (keep this order, do not add or re-rank):
{json.dumps(ranked_factors, indent=2)}

Applicant facts:
{json.dumps(applicant_data, indent=2)}

Write a SHORT report:
- One numbered point per problem area, maximum 5 points, in the given order.
- Each point: the bold factor name, then "Why:" (one sentence using the numbers)
  and "Fix:" (one sentence based on fix_hint).
- Finish with one line starting "Next step:".
- No introduction, no tables, no headings, under 150 words in total.
"""

    # 4. Call Groq
    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.3,
        max_tokens=3000,
        reasoning_effort="low",
    )

    text = (response.choices[0].message.content or "").strip()
    if not text:
        raise ValueError("Groq returned an empty response")

    logger.info("Groq recommendations generated (%d characters)", len(text))
    return text
