import json

from django.http import HttpResponse, JsonResponse, QueryDict
from django.middleware.csrf import get_token
from django.shortcuts import render
from django.views import View

from .forms import TaskForm
from .models import Task
from categories.models import Category
from categories.forms import CategoryForm


def _serialize_category(category):
    return {"id": category.id, "name": category.name, "slug": category.slug}


class CategoryCollectionView(View):
    def get(self, request):
        categories = Category.objects.order_by("name")
        return JsonResponse([_serialize_category(category) for category in categories], safe=False)

    def post(self, request):
        data, error = _request_data(request)
        if error:
            return error

        form = CategoryForm(data)
        if not form.is_valid():
            return _form_errors(form)
        return JsonResponse(_serialize_category(form.save()), status=201)


class CategoryDetailView(View):
    def _get_category(self, category_id):
        try:
            return Category.objects.get(pk=category_id)
        except Category.DoesNotExist:
            return None

    def get(self, request, category_id):
        category = self._get_category(category_id)
        if category is None:
            return JsonResponse({"error": "Category not found."}, status=404)
        return JsonResponse(_serialize_category(category))

    def put(self, request, category_id):
        return self._update_category(request, category_id, partial=False)

    def patch(self, request, category_id):
        return self._update_category(request, category_id, partial=True)

    def _update_category(self, request, category_id, partial):
        category = self._get_category(category_id)
        if category is None:
            return JsonResponse({"error": "Category not found."}, status=404)

        data, error = _request_data(request)
        if error:
            return error
        if partial:
            current_values = {"name": category.name, "slug": category.slug}
            current_values.update(data)
            data = current_values

        form = CategoryForm(data, instance=category)
        if not form.is_valid():
            return _form_errors(form)
        return JsonResponse(_serialize_category(form.save()))

    def delete(self, request, category_id):
        category = self._get_category(category_id)
        if category is None:
            return JsonResponse({"error": "Category not found."}, status=404)
        category.delete()
        return HttpResponse(status=204)


def task_board(request):
    return render(request, "tasks/task_board.html", {"csrf_token": get_token(request)})


def _serialize_task(task):
    return {
        "id": task.id,
        "title": task.title,
        "description": task.description,
        "completed": task.completed,
        "priority": task.priority,
        "due_date": task.due_date.isoformat() if task.due_date else None,
        "categories": [
            {"id": category.id, "name": category.name, "slug": category.slug}
            for category in task.categories.all()
        ],
        "created_at": task.created_at.isoformat(),
        "updated_at": task.updated_at.isoformat(),
    }


def _request_data(request):
    try:
        if request.content_type == "application/json":
            data = json.loads(request.body.decode("utf-8"))
        elif request.method == "POST":
            data = request.POST
        else:
            data = QueryDict(request.body.decode("utf-8"), encoding="utf-8")
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None, JsonResponse({"error": "Invalid request body."}, status=400)

    if not isinstance(data, (dict, QueryDict)):
        return None, JsonResponse(
            {"error": "The request body must be an object."}, status=400
        )
    return data, None


def _form_errors(form):
    return JsonResponse({"errors": form.errors.get_json_data()}, status=400)


class TaskCollectionView(View):
    def get(self, request):
        tasks = Task.objects.order_by("id")
        return JsonResponse([_serialize_task(task) for task in tasks], safe=False)

    def post(self, request):
        data, error = _request_data(request)
        if error:
            return error

        form = TaskForm(data)
        if not form.is_valid():
            return _form_errors(form)

        return JsonResponse(_serialize_task(form.save()), status=201)


class TaskDetailView(View):
    http_method_names = ["get", "put", "patch", "delete", "head", "options"]

    def _get_task(self, task_id):
        try:
            return Task.objects.get(pk=task_id)
        except Task.DoesNotExist:
            return None

    def get(self, request, task_id):
        task = self._get_task(task_id)
        if task is None:
            return JsonResponse({"error": "Task not found."}, status=404)
        return JsonResponse(_serialize_task(task))

    def put(self, request, task_id):
        return self._update_task(request, task_id, partial=False)

    def patch(self, request, task_id):
        return self._update_task(request, task_id, partial=True)

    def _update_task(self, request, task_id, partial):
        task = self._get_task(task_id)
        if task is None:
            return JsonResponse({"error": "Task not found."}, status=404)

        data, error = _request_data(request)
        if error:
            return error

        if partial:
            current_values = {
                "title": task.title,
                "description": task.description,
                "completed": task.completed,
                "priority": task.priority,
                "due_date": task.due_date.isoformat() if task.due_date else "",
                "categories": list(task.categories.values_list("pk", flat=True)),
            }
            current_values.update(data)
            data = current_values

        form = TaskForm(data, instance=task)
        if not form.is_valid():
            return _form_errors(form)

        return JsonResponse(_serialize_task(form.save()))

    def delete(self, request, task_id):
        task = self._get_task(task_id)
        if task is None:
            return JsonResponse({"error": "Task not found."}, status=404)
        task.delete()
        return HttpResponse(status=204)
