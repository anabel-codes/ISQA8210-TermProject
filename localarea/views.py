from django.db.models import Prefetch, Q
from django.core.paginator import Paginator
from django.shortcuts import redirect
from django.shortcuts import render
from django.shortcuts import get_object_or_404
from accounts.mixins import admin_required
from reports.audit import record

from .forms import LocalAreaEntryForm, LocalAreaFilterForm
from .models import LocalAreaCategory
from .models import LocalAreaEntry



# Public
def local_area(request):
    """Group active public links by category without exposing hidden entries."""
    categories = (
        LocalAreaCategory.objects
        .prefetch_related(Prefetch("entries", queryset=LocalAreaEntry.objects.filter(is_active=True).order_by("title"), to_attr="public_entries"))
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

    """Search and sort all entries before selecting the requested table page."""
    entries = LocalAreaEntry.objects.select_related("category", "editor")
    form = LocalAreaFilterForm(request.GET)
    if form.is_valid():
        data = form.cleaned_data
        if data["q"]:
            term = data["q"]
            entries = entries.filter(Q(title__icontains=term) | Q(description__icontains=term)
                                     | Q(category__name__icontains=term) | Q(web_link__icontains=term)
                                     | Q(editor__username__icontains=term) | Q(editor__first_name__icontains=term)
                                     | Q(editor__last_name__icontains=term))
        if data["category"]:
            entries = entries.filter(category=data["category"])
        if data["status"]:
            entries = entries.filter(is_active=data["status"] == "active")
        ordering = {"title": "title", "title_desc": "-title", "newest": "-date_updated",
                    "oldest": "date_updated", "editor": "editor__username"}.get(data["order"], "category__name")
        entries = entries.order_by(ordering, "title", "pk")
    else:
        entries = entries.none()
    per = form.cleaned_data.get("per", 10) or 10
    page = Paginator(entries, per).get_page(request.GET.get("page"))
    keep = request.GET.copy()
    keep.pop("page", None)
    return render(request, "manage/local_area_list.html", {
        "nav": "local_area", "entries": page, "page": page, "form": form, "keep": keep.urlencode(),
    })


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
                category, created = LocalAreaCategory.objects.get_or_create(
                    name=name
                )
                if created:
                    record(
                        request.user,
                        "created",
                        "LocalAreaCategory",
                        category.pk,
                        f"Added local area category '{category.name}'."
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
                entry_count = LocalAreaEntry.objects.filter(
                    category=category
                ).count()
                record(
                    request.user,
                    "deleted",
                    "LocalAreaCategory",
                    category.pk,
                    f"Deleted local area category "
                    f"'{category.name}' and {entry_count} "
                    f"associated entries."
                )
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
                record(
                    request.user,
                    "created",
                    "LocalAreaEntry",
                    entry.pk,
                    f"Added local area entry '{entry.title}' in category '{entry.category.name}'."
                )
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
        record(
            request.user,
            "deleted",
            "LocalAreaEntry",
            entry.pk,
            f"Deleted local area entry '{entry.title}'."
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
            record(
                request.user,
                "updated",
                "LocalAreaEntry",
                updated_entry.pk,
                f"Updated local area entry '{updated_entry.title}'."
            )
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
