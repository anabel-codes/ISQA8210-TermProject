from django.urls import path

from . import views

app_name = "localarea"

urlpatterns = [
    path(
        "",
        views.local_area,
        name="local_area",
    ),
]