# filesapp/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('dashboard/', views.dashboard, name='dashboard'),
    path("", views.file_list, name="file_list"),
    path("upload/", views.file_upload, name="file_upload"),
    path("view/<int:pk>/", views.file_view, name="file_view"),
    path("download/<int:pk>/", views.file_download, name="file_download"),
    path("edit/<int:pk>/", views.file_edit, name="file_edit"),
    path("delete/<int:pk>/", views.file_delete, name="file_delete"),
    path("email-sync/", views.email_sync, name="email_sync"),
]
