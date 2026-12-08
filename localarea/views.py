from django.shortcuts import render

from .models import LocalAreaCategory


def local_area(request):
    categories = (
        LocalAreaCategory.objects
        .prefetch_related("entries")
        .order_by("name")
    )

    return render(
        request,
        "public/local_area.html",
        {
            "categories": categories,
        },
    )