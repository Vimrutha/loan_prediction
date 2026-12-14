from django.conf import settings
from django.db import models


class LoanForm(models.Model):
    GENDER_CHOICES = [
        ("Male", "Male"),
        ("Female", "Female"),
    ]

    RESULT_CHOICES = [
        ("Approved", "Approved"),
        ("Pending", "Pending"),
        ("Rejected", "Rejected"),
    ]

    DEPENDENT_CHOICES = [
        ("0", "0"),
        ("1", "1"),
        ("2", "2"),
        ("3", "3"),
    ]

    EDUCATION_CHOICES = [
        ("Graduate", "Graduate"),
        ("Not Graduate", "Not Graduate"),
    ]

    CREDIT_HISTORY_CHOICES = [
        (1, "Good"),
        (0, "Bad"),
    ]

    PROPERTY_AREA_CHOICES = [
        ("Rural", "Rural"),
        ("Urban", "Urban"),
    ]

    REVIEW_STATUS_CHOICES = [
        ("New", "New"),
        ("In Review", "In Review"),
        ("Reviewed", "Reviewed"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="loan_applications",
        null=True,
        blank=True,
    )

    gender = models.CharField(max_length=10, choices=GENDER_CHOICES)
    married = models.CharField(
        max_length=10,
        choices=[("Yes", "Yes"), ("No", "No")],
    )
    dependents = models.CharField(max_length=5, choices=DEPENDENT_CHOICES)
    education = models.CharField(max_length=20, choices=EDUCATION_CHOICES)
    self_employed = models.CharField(
        max_length=10,
        choices=[("Yes", "Yes"), ("No", "No")],
    )

    applicant_income = models.FloatField()
    coapplicant_income = models.FloatField(default=0)
    loan_amount = models.FloatField()
    loan_term_months = models.IntegerField()
    
    annual_interest_rate = models.DecimalField(
    max_digits=5,
    decimal_places=2,
    null=True,
    blank=True,
    )
    
    credit_history = models.IntegerField(choices=CREDIT_HISTORY_CHOICES)
    property_area = models.CharField(max_length=20, choices=PROPERTY_AREA_CHOICES)

    # Machine learning estimate
    result = models.CharField(
        max_length=20,
        choices=RESULT_CHOICES,
        default="Pending",
    )
    probability = models.FloatField(null=True, blank=True)
    remarks = models.TextField(null=True, blank=True)
    reason_for_rejection = models.TextField(null=True, blank=True)
    genai_recommendations = models.TextField(null=True, blank=True)

    # Staff review
    review_status = models.CharField(
        max_length=20,
        choices=REVIEW_STATUS_CHOICES,
        default="New",
    )
    staff_notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Loan Application {self.id}"