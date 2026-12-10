from django.urls import path
from django.views.generic import RedirectView

from siteprofile import views as siteprofile_views

from . import views_admin

app_name = "listings_admin"

# Mounted at /manage/ (see ckrealestate/urls.py). Login and logout live in accounts.urls.
urlpatterns = [
    path("", RedirectView.as_view(pattern_name="listings_admin:list", permanent=False), name="home"),
    path("listings/", views_admin.admin_listing_list, name="list"),
    path("listings/new/", views_admin.listing_create, name="create"),
    path("listings/<int:pk>/", views_admin.listing_detail, name="detail"),
    path("listings/<int:pk>/photos/", views_admin.listing_photos, name="photos"),
    path("listings/<int:pk>/price/", views_admin.listing_price, name="price"),
    path("listings/<int:pk>/status/", views_admin.listing_status, name="status"),
    path("listings/<int:pk>/reactivate/", views_admin.listing_reactivate, name="reactivate"),
    path("listings/<int:pk>/hide/", views_admin.listing_hide, name="hide"),
    path("profile/", siteprofile_views.profile_edit, name="profile"),
    path("listings/<int:pk>/featured/",views_admin.set_featured,name="set_featured"),
    path("listings/<int:pk>/remove-featured/",views_admin.remove_featured,name="remove_featured",
),
]
