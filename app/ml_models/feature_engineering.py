import numpy as np


def engineer_features(data, annual_interest_rate=0.10):
    data = data.copy()

    data["TotalIncome"] = (
        data["ApplicantIncome"] + data["CoapplicantIncome"]
    )

    # LoanAmount is supplied in thousands; convert it to rupees.
    principal = data["LoanAmount"] * 1000
    annual_income = data["TotalIncome"] * 12

    data["LoanAmount_to_AnnualIncome"] = (
        principal / (annual_income + 1)
    )

    monthly_rate = annual_interest_rate / 12
    months = data["Loan_Amount_Term"]

    emi = (
        principal
        * monthly_rate
        * (1 + monthly_rate) ** months
        / ((1 + monthly_rate) ** months - 1)
    )

    data["EMI"] = emi.where(months > 0, np.nan)
    data["EMI_to_Income"] = data["EMI"] / (data["TotalIncome"] + 1)

    for column in [
        "ApplicantIncome",
        "CoapplicantIncome",
        "LoanAmount",
        "TotalIncome",
    ]:
        data[f"{column}_log"] = np.log1p(data[column])

    return data