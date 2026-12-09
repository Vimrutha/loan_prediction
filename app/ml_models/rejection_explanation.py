def generate_rejection_explanation(loan):

    # 1. Calculate total monthly income
    total_monthly_income = (
        loan.applicant_income + loan.coapplicant_income
    )

    # 2. Calculate annual income
    annual_income = total_monthly_income * 12

    # 3. Convert loan amount from rupees to actual amount
    loan_amount = loan.loan_amount

    # 4. Calculate loan-to-income ratio
    loan_to_income_ratio = (
        loan_amount / annual_income
        if annual_income > 0 else 0
    )

    # 5. Calculate monthly EMI (without interest)
    monthly_emi = (
        loan_amount / loan.loan_term_months
        if loan.loan_term_months > 0 else 0
    )

    # 6. Calculate EMI-to-income ratio
    emi_to_income_ratio = (
        monthly_emi / total_monthly_income
        if total_monthly_income > 0 else 0
    )

    # 7. Generate explanations
    reasons = []
    suggestions = []

    if loan_to_income_ratio > 1:
        reasons.append(
            "Your requested loan amount is higher "
            "than your annual income."
        )
        suggestions.append(
            "Consider reducing your loan amount."
        )

    if emi_to_income_ratio > 0.30:
        reasons.append(
            "Your monthly repayment burden is relatively high."
        )
        suggestions.append(
            "Consider increasing your loan tenure "
            "or reducing the loan amount."
        )

    if loan.credit_history == 0:
        reasons.append(
            "Your credit history may negatively "
            "affect your loan eligibility."
        )
        suggestions.append(
            "Maintain timely repayments and improve "
            "your credit history."
        )

    return {
        "annual_income": round(annual_income, 2),
        "loan_to_income_ratio": round(loan_to_income_ratio, 2),
        "monthly_emi": round(monthly_emi, 2),
        "emi_to_income_ratio": round(emi_to_income_ratio * 100, 2),
        "reasons": reasons,
        "suggestions": suggestions
    }