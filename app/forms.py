from django import forms
from .models import LoanForm


class LoanApplicationForm(forms.ModelForm):
    annual_interest_rate = forms.DecimalField(
    label="Estimated annual interest rate (%)",
    min_value=0,
    max_value=100,
    max_digits=5,
    decimal_places=2,
    initial=10,
    help_text="Used only to estimate EMI; it does not affect eligibility.",
)
    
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
            "annual_interest_rate",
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