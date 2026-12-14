from decimal import Decimal, ROUND_HALF_UP
from io import BytesIO
from xml.sax.saxutils import escape

from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.db import IntegrityError
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from .forms import EMICalculatorForm, LoanApplicationForm
from .ml_models.predict import predict_loan
from .models import LoanForm
from decimal import Decimal, ROUND_HALF_UP


from pathlib import Path
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

FONTS_DIR = Path(__file__).resolve().parent / "fonts"

pdfmetrics.registerFont(
    TTFont("LoanArial", str(FONTS_DIR / "DejaVuSans.ttf"))
)
pdfmetrics.registerFont(
    TTFont("LoanArial-Bold", str(FONTS_DIR / "DejaVuSans-Bold.ttf"))
)
pdfmetrics.registerFontFamily(
    "LoanArial",
    normal="LoanArial",
    bold="LoanArial-Bold",
    italic="LoanArial",
    boldItalic="LoanArial-Bold",
)


@login_required
def loan_application(request):
    loan = None
    emi = None
    total_repayment = None
    total_interest = None
    
    if request.method == "POST":
        form = LoanApplicationForm(request.POST)

        if form.is_valid():
            loan = form.save(commit=False)
            loan.user = request.user

            prediction = predict_loan(loan)
            loan.result = prediction["result"]
            loan.probability = prediction["probability"]
            if loan.result == "Approved" and loan.annual_interest_rate is not None:
                principal = Decimal(str(loan.loan_amount))
                annual_rate = loan.annual_interest_rate
                tenure_months = loan.loan_term_months
                monthly_rate = annual_rate / Decimal("1200")

                if monthly_rate == 0:
                    emi = principal / Decimal(tenure_months)
                else:
                    factor = (Decimal("1") + monthly_rate) ** tenure_months
                    emi = principal * monthly_rate * factor / (factor - 1)

                emi = emi.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                total_repayment = (
                    emi * Decimal(tenure_months)
                ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

                total_interest = (
                    total_repayment - principal
                ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                                
            loan.save()

            form = LoanApplicationForm()
    else:
        form = LoanApplicationForm()

    return render(
        request,
        "app/loan_form.html",
        {"form": form, "loan": loan, "emi": emi, "total_repayment": total_repayment, "total_interest": total_interest},
    )


def emi_calculator(request):
    form = EMICalculatorForm(request.POST or None)
    emi = None

    if request.method == "POST" and form.is_valid():
        principal = form.cleaned_data["principal"]
        annual_rate = form.cleaned_data["annual_interest_rate"]
        tenure_months = form.cleaned_data["tenure_months"]

        monthly_rate = annual_rate / Decimal("1200")

        if monthly_rate == 0:
            emi = principal / Decimal(tenure_months)
        else:
            factor = (Decimal("1") + monthly_rate) ** tenure_months
            emi = principal * monthly_rate * factor / (factor - 1)

        emi = emi.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    return render(
        request,
        "app/emi_calculator.html",
        {"form": form, "emi": emi},
    )


def home(request):
    context = {}

    if request.user.is_authenticated and not request.user.is_staff:
        applications = LoanForm.objects.filter(
            user=request.user
        ).order_by("-created_at")

        context = {
            "total_applications": applications.count(),
            "approved_count": applications.filter(result="Approved").count(),
            "pending_count": applications.filter(result="Pending").count(),
            "latest_application": applications.first(),
        }

    return render(request, "app/home.html", context)


def login_options(request):
    return render(request, "app/login_options.html")


def role_login(request, role):
    role_titles = {
        "user": "User Login",
        "staff": "Staff Login",
        "admin": "Admin Login",
    }

    if role not in role_titles:
        raise Http404("Login role not found.")

    if request.method == "POST":
        form = AuthenticationForm(request, data=request.POST)
    else:
        form = AuthenticationForm(request)

    if form.is_valid():
        user = form.get_user()

        if role == "user":
            role_matches = not user.is_staff
        elif role == "staff":
            role_matches = user.is_staff and not user.is_superuser
        else:
            role_matches = user.is_superuser

        if role_matches:
            login(request, user)

            if role == "user":
                return redirect("home")
            elif role == "staff":
                return redirect("staff-dashboard")
            else:
                return redirect("admin:index")

        form.add_error(
            None,
            "This account does not have access to the selected login.",
        )

    return render(
        request,
        "app/login.html",
        {
            "form": form,
            "role_title": role_titles[role],
        },
    )


@login_required
def dashboard(request):
    user_applications = LoanForm.objects.filter(
        user=request.user
    ).order_by("-created_at")

    context = {
        "total_applications": user_applications.count(),
        "approved_count": user_applications.filter(result="Approved").count(),
        "rejected_count": user_applications.filter(result="Rejected").count(),
        "pending_count": user_applications.filter(result="Pending").count(),
        "recent_applications": user_applications[:5],
    }

    return render(request, "app/dashboard.html", context)


@login_required
def profile(request):
    applications = LoanForm.objects.filter(
        user=request.user
    ).order_by("-created_at")

    context = {
        "applications": applications,
        "total_applications": applications.count(),
        "approved_count": applications.filter(result="Approved").count(),
        "rejected_count": applications.filter(result="Rejected").count(),
        "pending_count": applications.filter(result="Pending").count(),
    }

    return render(request, "app/profile.html", context)


@staff_member_required
def staff_dashboard(request):
    applications = LoanForm.objects.all().order_by("-created_at")

    context = {
        "total_applications": applications.count(),
        "new_count": applications.filter(review_status="New").count(),
        "in_review_count": applications.filter(
            review_status="In Review"
        ).count(),
        "reviewed_count": applications.filter(
            review_status="Reviewed"
        ).count(),
        "approved_count": applications.filter(result="Approved").count(),
        "rejected_count": applications.filter(result="Rejected").count(),
        "recent_applications": applications[:10],
    }

    return render(request, "app/staff_dashboard.html", context)


def register(request):
    if request.method == "POST":
        form = UserCreationForm(request.POST)

        if form.is_valid():
            try:
                user = form.save()
            except IntegrityError:
                form.add_error(
                    "username",
                    "That username is already in use. Please choose another.",
                )
            else:
                login(request, user)
                return redirect("home")
    else:
        form = UserCreationForm()

    return render(request, "app/register.html", {"form": form})


@login_required
def download_application_summary(request, application_id):
    application = get_object_or_404(
        LoanForm,
        pk=application_id,
        user=request.user,
    )

    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=42,
        leftMargin=42,
        topMargin=42,
        bottomMargin=42,
    )

    styles = getSampleStyleSheet()
    styles["BodyText"].fontName = "LoanArial"
    styles["Title"].fontName = "LoanArial-Bold"
    styles["Title"].textColor = colors.HexColor("#123b5d")
    styles["Heading2"].fontName = "LoanArial-Bold"
    styles["Heading2"].textColor = colors.HexColor("#176b75")

    story = [
        Paragraph("Loan Application Summary", styles["Title"]),
        Spacer(1, 8),
        Paragraph(f"Application {application.id}", styles["Heading2"]),
        Spacer(1, 12),
    ]

    if application.probability is not None:
        probability = f"{application.probability:.2f}%"
    else:
        probability = "Not available"

    if application.user:
        applicant_name = application.user.username
    else:
        applicant_name = "Not available"

    details = [
        ("Applicant", applicant_name),
        ("Submitted", application.created_at.strftime("%d %b %Y")),
        ("Decision", application.result),
        ("Eligibility estimate", probability),
        ("Loan amount", f"INR {application.loan_amount:,.2f}"),
        ("Loan term", f"{application.loan_term_months} months"),
        ("Applicant income", f"INR {application.applicant_income:,.2f}"),
        ("Co-applicant income", f"INR {application.coapplicant_income:,.2f}"),
        ("Credit history", application.get_credit_history_display()),
        ("Property area", application.property_area),
    ]

    emi_details = []

    if (
        application.result == "Approved"
        and application.annual_interest_rate is not None
    ):
        principal = Decimal(str(application.loan_amount))
        annual_rate = application.annual_interest_rate
        tenure_months = application.loan_term_months
        monthly_rate = annual_rate / Decimal("1200")

        if monthly_rate == 0:
            emi = principal / Decimal(tenure_months)
        else:
            factor = (Decimal("1") + monthly_rate) ** tenure_months
            emi = principal * monthly_rate * factor / (factor - 1)

        emi = emi.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        total_repayment = (
            emi * Decimal(tenure_months)
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        total_interest = (
            total_repayment - principal
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        emi_details = [
            ("Estimated annual interest rate", f"{annual_rate:.2f}%"),
            ("Estimated monthly EMI", f"INR {emi:,.2f}"),
            ("Estimated total interest", f"INR {total_interest:,.2f}"),
            ("Estimated total repayment", f"INR {total_repayment:,.2f}"),
        ]

    table_data = [
        [
            Paragraph("<b>Detail</b>", styles["BodyText"]),
            Paragraph("<b>Information</b>", styles["BodyText"]),
        ]
    ]

    for label, value in details:
        table_data.append([
            Paragraph(escape(str(label)), styles["BodyText"]),
            Paragraph(escape(str(value)), styles["BodyText"]),
        ])

    details_table = Table(table_data, colWidths=[150, 335])
    details_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8f1f5")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#123b5d")),
            ("BACKGROUND", (0, 1), (0, -1), colors.HexColor("#f3f6fa")),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d8e2ea")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 9),
            ("RIGHTPADDING", (0, 0), (-1, -1), 9),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ])
    )

    story.append(details_table)

    if emi_details:
        story.extend([
            Spacer(1, 18),
            Paragraph("Repayment estimate", styles["Heading2"]),
        ])

        for index, (label, value) in enumerate(emi_details, start=1):
            story.append(
                Paragraph(
                    f"<b>{escape(str(label))}:</b> {escape(str(value))}",
                    styles["BodyText"],
                    bulletText=f"{index}.",
                )
            )
            story.append(Spacer(1, 6))

    if application.reason_for_rejection:
        story.extend([
            Spacer(1, 18),
            Paragraph("Reason for rejection", styles["Heading2"]),
            Paragraph(
                escape(application.reason_for_rejection).replace(
                    "\n", "<br/>"
                ),
                styles["BodyText"],
            ),
        ])

    if application.genai_recommendations:
        story.extend([
            Spacer(1, 14),
            Paragraph("Recommendations", styles["Heading2"]),
            Paragraph(
                escape(application.genai_recommendations).replace(
                    "\n", "<br/>"
                ),
                styles["BodyText"],
            ),
        ])

    story.extend([
        Spacer(1, 20),
        Paragraph(
            "This is a model-based estimate and is not a bank's final decision.",
            styles["BodyText"],
        ),
    ])

    document.build(story)

    response = HttpResponse(
        buffer.getvalue(),
        content_type="application/pdf",
    )

    filename = f"loan-application-{application.id}-summary.pdf"

    if request.GET.get("download") == "1":
        response["Content-Disposition"] = (
            f'attachment; filename="{filename}"'
        )
    else:
        response["Content-Disposition"] = (
            f'inline; filename="{filename}"'
        )

    return response

import hmac
import os

from django.contrib.auth import get_user_model
from django.http import HttpResponse, HttpResponseForbidden
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST





def temporary_create_superuser(request):
    # Keep this disabled except for the brief period you need it.
    if os.environ.get("ENABLE_BOOTSTRAP_ADMIN") != "1":
        return HttpResponseForbidden("Disabled")
    
    # supplied_token = request.POST.get("bootstrap_token", "")
    # expected_token = os.environ.get("ADMIN_BOOTSTRAP_TOKEN", "")

    # if not expected_token or not hmac.compare_digest(supplied_token, expected_token):
    #     return HttpResponseForbidden("Forbidden")

    
    

    
    if request.method == "POST":
    # username = os.environ.get("DJANGO_SUPERUSER_USERNAME", "")
        username = request.POST.get("username")
    # email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "")
        email = request.POST.get("email")
    # password = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "")
        password = request.POST.get("password")

        if not username or not password:
            return HttpResponse("Missing username or password environment variable.", status=500)

        User = get_user_model()

        if User.objects.filter(username=username).exists():
             return HttpResponse("That username already exists; no changes made.", status=409)

        User.objects.create_superuser(
        username=username,
        email=email,
        password=password,
        )
        return HttpResponse("Superuser created.")
    else:
        return render(request,"app/create_superuser.html")
