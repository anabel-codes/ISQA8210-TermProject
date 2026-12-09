from django.shortcuts import redirect
from django.shortcuts import render
from django.shortcuts import get_object_or_404
from accounts.mixins import admin_required

from .forms import LocalAreaEntryForm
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

@admin_required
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

@admin_required
def local_area_add_admin(request):

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "add_category":
            name = request.POST.get(
                "category_name",
                ""
            ).strip()
            if name:
                LocalAreaCategory.objects.get_or_create(
                    name=name
                )
            return redirect("localarea:add")
        elif action == "delete_category":

            category_id = request.POST.get(
                "category_id"
            )
            category = LocalAreaCategory.objects.filter(
                pk=category_id
            ).first()
            if category:
                LocalAreaEntry.objects.filter(
                    category=category
                ).delete()
                category.delete()
            return redirect("localarea:add")

        else:
            form = LocalAreaEntryForm(request.POST)
            if form.is_valid():
                entry = form.save(commit=False)
                entry.editor = request.user
                entry.save()
                return redirect("localarea:list")

    else:
        form = LocalAreaEntryForm()

    categories = (
        LocalAreaCategory.objects
        .order_by("name")
    )

    return render(
        request,
        "manage/local_area_form.html",
        {
            "nav": "local_area_add",
            "form": form,
            "categories": categories,
        },
    )

@admin_required
def local_area_delete_admin(request, pk):

    if request.method == "POST":
        entry = get_object_or_404(
            LocalAreaEntry,
            pk=pk
        )
        entry.delete()

    return redirect("localarea:list")

@admin_required
def local_area_edit_admin(request, pk):

    entry = get_object_or_404(
        LocalAreaEntry,
        pk=pk
    )
    if request.method == "POST":
        form = LocalAreaEntryForm(
            request.POST,
            instance=entry,
        )
        if form.is_valid():
            updated_entry = form.save(commit=False)
            updated_entry.editor = request.user
            updated_entry.save()
            return redirect("localarea:list")
    else:
        form = LocalAreaEntryForm(
            instance=entry
        )
    categories = (
        LocalAreaCategory.objects
        .order_by("name")
    )

    return render(
        request,
        "manage/local_area_form.html",
        {
            "nav": "local_area_add",
            "form": form,
            "categories": categories,
            "editing": True,
            "entry": entry,
        },
    )

