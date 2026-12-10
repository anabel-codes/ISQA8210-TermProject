from django.urls import path

from . import views

app_name = "localarea"

urlpatterns = [
    # Public
    path(
        "",
        views.local_area,
        name="local_area",
    ),

    # Admin
    path(
        "manage/local-area/",
        views.local_area_list_admin,
        name="list",
    ),
    path(
        "manage/local-area/add/",
        views.local_area_add_admin,
        name="add",
    ),
    path(
        "manage/local-area/delete/<int:pk>/",
        views.local_area_delete_admin,
        name="delete_entry",
    ),
    path(
        "manage/local-area/edit/<int:pk>/",
        views.local_area_edit_admin,
        name="edit",
    ),
]