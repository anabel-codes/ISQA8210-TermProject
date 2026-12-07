from django.urls import path

from siteprofile import views as siteprofile_views

from . import views_public

app_name = "public"

urlpatterns = [
    path("", views_public.home, name="home"),
    path("listings/", views_public.listing_list, name="listing_list"),
    path("listings/<int:pk>/", views_public.listing_detail, name="listing_detail"),
    path("about/", siteprofile_views.broker_profile, name="about"),
    path("photo-credits/", views_public.photo_credits, name="photo_credits"),
]
