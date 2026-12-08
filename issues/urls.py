from django.urls import path

from . import views

app_name = "issues"

urlpatterns = [
    path("", views.issue_list, name="list"),
    path("issues/new/", views.issue_create, name="create"),
    path("issues/<int:pk>/", views.issue_detail, name="detail"),
    path("issues/<int:pk>/edit/", views.issue_update, name="update"),
    path("issues/<int:pk>/delete/", views.issue_delete, name="delete"),
    path("issues/<int:pk>/status/", views.issue_update_status, name="update-status"),
]
