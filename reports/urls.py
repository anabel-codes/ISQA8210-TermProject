from django.urls import path

from . import views

app_name = "reports"
urlpatterns = [
    path("activity/", views.audit_log, name="activity"),
    path("searches/", views.search_report, name="searches"),
]
