from django.contrib import admin

from .models import SiteProfile


@admin.register(SiteProfile)
class SiteProfileAdmin(admin.ModelAdmin):
    """Team-only editing. The site keeps one profile row, so no second row can be added here."""

    exclude = ("editor",)
    list_display = ("broker_name", "email", "phone", "date_updated")

    def has_add_permission(self, request):
        """Allow adding only while the profile row does not exist yet."""
        return not SiteProfile.objects.exists()

    def save_model(self, request, obj, form, change):
        """Record who saved the profile, as /manage/profile/ does."""
        obj.editor = request.user
        super().save_model(request, obj, form, change)
