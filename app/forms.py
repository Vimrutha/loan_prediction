from django import forms
from .models import LoanForm


class LoanApplicationForm(forms.ModelForm):
    class Meta:
        model = LoanForm
        fields = [
            "gender",
            "married",
            "dependents",
            "education",
            "self_employed",
            "applicant_income",
            "coapplicant_income",
            "loan_amount",
            "loan_term_months",
            "credit_history",
            "property_area",
        ]

        widgets = {
            "applicant_income": forms.NumberInput(attrs={"min": "0"}),
            "coapplicant_income": forms.NumberInput(attrs={"min": "0"}),
            "loan_amount": forms.NumberInput(attrs={"min": "0"}),
            "loan_term_months": forms.NumberInput(attrs={"min": "1"}),
        }
        
        
class EMICalculatorForm(forms.Form):
    principal = forms.DecimalField(
        label="Principal amount (₹)",
        max_digits=12,
        decimal_places=2,
        min_value=0.01,
    )

    annual_interest_rate = forms.DecimalField(
        label="Annual interest rate (%)",
        max_digits=5,
        decimal_places=2,
        min_value=0,
        initial=10,
    )

    tenure_months = forms.IntegerField(
        label="Loan tenure (months)",
        min_value=1,
    )