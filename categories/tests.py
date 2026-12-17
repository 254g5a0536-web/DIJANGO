from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from tasks.models import Task

from .models import Category


class CategoryPageTests(TestCase):
    def test_category_model_rejects_case_only_duplicate_names(self):
        Category.objects.create(name="Work", slug="work")

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Category.objects.create(name="work", slug="work-lower")

    def test_category_list_renders_category_task_counts(self):
        category = Category.objects.create(name="Work", slug="work")
        task = Task.objects.create(title="Prepare report")
        task.categories.add(category)

        response = self.client.get(reverse("categories:list"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "categories/category_list.html")
        self.assertEqual(response.context["categories"][0].task_count, 1)

    def test_category_post_creates_category_with_slug(self):
        response = self.client.post(
            reverse("categories:list"),
            {"name": "Home Projects"},
            follow=True,
        )

        self.assertRedirects(response, reverse("categories:list"))
        category = Category.objects.get()
        self.assertEqual(category.name, "Home Projects")
        self.assertEqual(category.slug, "home-projects")
        self.assertContains(response, "Category created.")

    def test_category_post_makes_slug_unique(self):
        Category.objects.create(name="Home Projects", slug="home-projects")

        response = self.client.post(
            reverse("categories:list"),
            {"name": "Home-Projects"},
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            Category.objects.get(name="Home-Projects").slug,
            "home-projects-2",
        )

    def test_category_post_rejects_case_insensitive_duplicate(self):
        Category.objects.create(name="Work", slug="work")

        response = self.client.post(
            reverse("categories:list"),
            {"name": "work"},
            follow=True,
        )

        self.assertEqual(Category.objects.count(), 1)
        self.assertContains(response, "That category already exists.")

    def test_category_post_rejects_empty_and_overlong_names(self):
        for name in ("", "x" * 101):
            with self.subTest(name_length=len(name)):
                response = self.client.post(
                    reverse("categories:list"),
                    {"name": name},
                    follow=True,
                )
                self.assertEqual(Category.objects.count(), 0)
                self.assertContains(response, "Enter a category name up to 100 characters long.")

    def test_category_detail_shows_task_counts_and_tasks(self):
        category = Category.objects.create(name="Personal", slug="personal")
        open_task = Task.objects.create(title="Plan weekend")
        completed_task = Task.objects.create(title="Book tickets", completed=True)
        open_task.categories.add(category)
        completed_task.categories.add(category)

        response = self.client.get(reverse("categories:detail", args=[category.id]))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "categories/category_detail.html")
        self.assertEqual(response.context["total_count"], 2)
        self.assertEqual(response.context["completed_count"], 1)
        self.assertEqual(response.context["open_count"], 1)
        self.assertContains(response, "Plan weekend")
        self.assertContains(response, "Book tickets")
