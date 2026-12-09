from django.contrib import admin
from .models import LoanForm



@admin.register(LoanForm)
class LoanFormAdmin(admin.ModelAdmin):
    
    class Media:
        css = {
            "all": ("app/admin.css",)
        }   
    
    list_display = (
        "id",
        "user",
        "created_at",
        "result",
        "review_status",
        "probability",
        "loan_amount",
    )
    
    list_editable = ("review_status",)

    list_filter = (
        "result",
        "review_status",
        "property_area",
        "created_at",
    )

    search_fields = ("user__username",)
    ordering = ("-created_at",)

    readonly_fields = (
        "result",
        "probability",
        "reason_for_rejection",
        "genai_recommendations",
        "created_at",
    )

    fields = (
        "user",
        "created_at",
        "result",
        "probability",
        "loan_amount",
        "review_status",
        "staff_notes",
        "reason_for_rejection",
        "genai_recommendations",
    )