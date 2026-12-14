from django.contrib.auth import views as auth_views
from django.urls import path

from . import views


urlpatterns = [
    path("", views.home, name="home"),
    path("apply/", views.loan_application, name="loan-application"),
    path("emi-calculator/", views.emi_calculator, name="emi-calculator"),
    path("register/", views.register, name="register"),

    path("login/", views.login_options, name="login"),
    path("login/<str:role>/", views.role_login, name="role-login"),

    path(
        "logout/",
        auth_views.LogoutView.as_view(),
        name="logout",
    ),

    path("profile/", views.profile, name="profile"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path(
        "staff-dashboard/",
        views.staff_dashboard,
        name="staff-dashboard",
    ),
    path(
        "application/<int:application_id>/download/",
        views.download_application_summary,
        name="download-application-summary",
    ),
     path(
        "temporary-admin-setup/",
        views.temporary_create_superuser,
        name="temporary-admin-setup",
    ),
]