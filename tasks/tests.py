from django.test import TestCase
from django.urls import reverse

from .models import Task
from categories.models import Category


class TaskViewTests(TestCase):
    def test_task_board_renders(self):
        response = self.client.get(reverse("task_board"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "tasks/task_board.html")
        self.assertContains(response, 'href="/manage/categories/">Categories</a>')
        self.assertContains(response, 'id="new-category-form"')
        self.assertContains(response, "Create category")
        self.assertNotContains(response, 'id="new-category"')

    def create_task(self, **overrides):
        values = {
            "title": "Finish report",
            "description": "Review the final draft",
            "priority": Task.Priority.HIGH,
        }
        values.update(overrides)
        return Task.objects.create(**values)

    def test_category_can_be_assigned_to_task(self):
        category = Category.objects.create(name="Work", slug="work")
        task = self.create_task()
        task.categories.add(category)

        response = self.client.get(reverse("create_task"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()[0]["categories"][0]["name"], "Work")

    def test_category_list_endpoint(self):
        Category.objects.create(name="Personal", slug="personal")

        response = self.client.get(reverse("category_list"))
        head_response = self.client.head(reverse("category_list"))
        options_response = self.client.options(reverse("category_list"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()[0]["slug"], "personal")
        self.assertEqual(head_response.status_code, 200)
        self.assertEqual(head_response.content, b"")
        self.assertEqual(options_response.status_code, 200)
        self.assertIn("GET", options_response["Allow"])
        self.assertIn("POST", options_response["Allow"])

    def test_category_post_creates_category_and_generates_slug(self):
        response = self.client.post(
            reverse("category_list"),
            data={"name": "Home Projects"},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["slug"], "home-projects")
        self.assertTrue(Category.objects.filter(name="Home Projects").exists())

    def test_category_detail_supports_get_put_patch_delete_head_and_options(self):
        category = Category.objects.create(name="Work", slug="work")
        url = reverse("category_detail", args=[category.id])

        get_response = self.client.get(url)
        head_response = self.client.head(url)
        options_response = self.client.options(url)
        put_response = self.client.put(
            url,
            data={"name": "Office", "slug": "office"},
            content_type="application/json",
        )
        patch_response = self.client.patch(
            url,
            data={"name": "Remote work"},
            content_type="application/json",
        )
        delete_response = self.client.delete(url)

        self.assertEqual(get_response.status_code, 200)
        self.assertEqual(get_response.json()["name"], "Work")
        self.assertEqual(head_response.status_code, 200)
        self.assertEqual(head_response.content, b"")
        self.assertEqual(options_response.status_code, 200)
        self.assertIn("GET", options_response["Allow"])
        self.assertIn("PUT", options_response["Allow"])
        self.assertIn("PATCH", options_response["Allow"])
        self.assertIn("DELETE", options_response["Allow"])
        self.assertEqual(put_response.status_code, 200)
        self.assertEqual(patch_response.status_code, 200)
        self.assertEqual(patch_response.json()["name"], "Remote work")
        self.assertEqual(patch_response.json()["slug"], "office")
        self.assertEqual(delete_response.status_code, 204)
        self.assertFalse(Category.objects.filter(pk=category.pk).exists())

    def test_post_creates_task(self):
        response = self.client.post(
            reverse("create_task"),
            {
                "title": "Finish report",
                "description": "Review the final draft",
                "priority": Task.Priority.HIGH,
                "due_date": "2026-12-20",
            },
        )

        self.assertEqual(response.status_code, 201)
        task = Task.objects.get()
        self.assertEqual(task.title, "Finish report")
        self.assertEqual(task.priority, Task.Priority.HIGH)
        self.assertEqual(task.due_date.isoformat(), "2026-12-20")
        self.assertIn("created_at", response.json())
        self.assertIn("updated_at", response.json())

    def test_get_lists_tasks(self):
        task = self.create_task()

        response = self.client.get(reverse("create_task"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()[0]["id"], task.id)

    def test_get_retrieves_task(self):
        task = self.create_task()

        response = self.client.get(
            reverse("task_detail", args=[task.id])
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["title"], task.title)

    def test_put_replaces_task_fields(self):
        task = self.create_task()

        response = self.client.put(
            reverse("task_detail", args=[task.id]),
            data={
                "title": "Updated report",
                "description": "Revised description",
                "completed": True,
                "priority": Task.Priority.LOW,
                "due_date": "2026-12-20",
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        task.refresh_from_db()
        self.assertEqual(task.title, "Updated report")
        self.assertTrue(task.completed)
        self.assertEqual(task.priority, Task.Priority.LOW)

    def test_patch_preserves_unprovided_fields(self):
        task = self.create_task()

        response = self.client.patch(
            reverse("task_detail", args=[task.id]),
            data={"title": "Updated report"},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        task.refresh_from_db()
        self.assertEqual(task.title, "Updated report")
        self.assertEqual(task.description, "Review the final draft")
        self.assertEqual(task.priority, Task.Priority.HIGH)

    def test_delete_removes_task(self):
        task = self.create_task()

        response = self.client.delete(reverse("task_detail", args=[task.id]))

        self.assertEqual(response.status_code, 204)
        self.assertFalse(Task.objects.filter(pk=task.id).exists())

    def test_head_and_options_are_supported(self):
        url = reverse("task_detail", args=[self.create_task().id])

        head_response = self.client.head(url)
        options_response = self.client.options(url)

        self.assertEqual(head_response.status_code, 200)
        self.assertEqual(head_response.content, b"")
        self.assertEqual(options_response.status_code, 200)
        self.assertIn("GET", options_response["Allow"])
        self.assertIn("PATCH", options_response["Allow"])

    def test_post_requires_title(self):
        response = self.client.post(reverse("create_task"), {})

        self.assertEqual(response.status_code, 400)
        self.assertIn("title", response.json()["errors"])
        self.assertEqual(Task.objects.count(), 0)

    def test_missing_task_returns_404_for_detail_methods(self):
        url = reverse("task_detail", args=[999])

        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.put(url, data={"title": "Missing"}).status_code, 404)
        self.assertEqual(self.client.patch(url, data={"title": "Missing"}).status_code, 404)
        self.assertEqual(self.client.delete(url).status_code, 404)
