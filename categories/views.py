from django.contrib import messages
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render

from .forms import CategoryForm
from .models import Category


def category_list(request):
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        if not name or len(name) > 100:
            messages.error(request, "Enter a category name up to 100 characters long.")
        elif Category.objects.filter(name__iexact=name).exists():
            messages.error(request, "That category already exists.")
        else:
            form = CategoryForm({"name": name})
            if form.is_valid():
                form.save()
                messages.success(request, "Category created.")
            else:
                messages.error(request, "Enter a valid category name.")
        return redirect("categories:list")

    categories = Category.objects.annotate(task_count=Count("tasks")).order_by("name")
    return render(request, "categories/category_list.html", {
        "categories": categories,
    })


def category_detail(request, id):
    category = get_object_or_404(Category, id=id)
    tasks = category.tasks.order_by("completed", "-created_at")
    return render(request, "categories/category_detail.html", {
        "category": category,
        "tasks": tasks,
        "total_count": tasks.count(),
        "completed_count": tasks.filter(completed=True).count(),
        "open_count": tasks.filter(completed=False).count(),
    })
