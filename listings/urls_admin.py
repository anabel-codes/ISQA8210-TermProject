from django.urls import path

from siteprofile import views as siteprofile_views

from . import views_admin

app_name = "listings_admin"

# Mounted at /manage/ (see ckrealestate/urls.py). Login and logout live in accounts.urls.
urlpatterns = [
    path("", views_admin.dashboard, name="dashboard"),
    path("listings/", views_admin.admin_listing_list, name="list"),
    path("listings/new/", views_admin.listing_create, name="create"),
    path("profile/", siteprofile_views.profile_edit, name="profile"),
]
