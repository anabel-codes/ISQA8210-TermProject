"""Administrator-only inquiry recovery endpoints."""
from django.urls import path
from . import views

app_name = "inquiries"
urlpatterns = [
    path("inquiries/", views.failed_inquiries, name="failed"),
    path("inquiries/<int:pk>/", views.inquiry_detail, name="detail"),
    path("inquiries/<int:pk>/retry/", views.retry_inquiry, name="retry"),
]
