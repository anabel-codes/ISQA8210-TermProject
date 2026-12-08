from django.shortcuts import render

from .models import LocalAreaCategory
from .models import LocalAreaEntry

# Public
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

# Admin
def local_area_list_admin(request):

    entries = (
        LocalAreaEntry.objects
        .select_related("category", "editor")
        .order_by(
            "category__name",
            "title",
        )
    )

    return render(
        request,
        "manage/local_area_list.html",
        {
            "nav": "local_area",
            "entries": entries,
        },
    )

def local_area_add_admin(request):
    return render(
        request,
        "manage/local_area_form.html",
        {
            "nav": "local_area",
        },
    )