"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import include, path

from tasks.views import (
    CategoryCollectionView,
    CategoryDetailView,
    TaskCollectionView,
    TaskDetailView,
    task_board,
)

urlpatterns = [
    path('', task_board, name='task_board'),
    path('admin/', admin.site.urls),
    path('tasks/', TaskCollectionView.as_view(), name='create_task'),
    path('tasks/<int:task_id>/', TaskDetailView.as_view(), name='task_detail'),
    path('categories/', CategoryCollectionView.as_view(), name='category_list'),
    path('categories/<int:category_id>/', CategoryDetailView.as_view(), name='category_detail'),
    path('manage/categories/', include('categories.urls')),
]
