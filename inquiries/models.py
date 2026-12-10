"""Recoverable inquiries retained only when office email delivery fails."""

from django.conf import settings
from django.db import models


class FailedInquiry(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    message = models.TextField()
    listing = models.ForeignKey("listings.Listing", null=True, blank=True, on_delete=models.SET_NULL)
    listing_url = models.URLField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    resent_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)

    class Meta:
        ordering = ["-created_at"]
