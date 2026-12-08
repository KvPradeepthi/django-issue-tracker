from django.urls import path

from . import api_views


urlpatterns = [
    path("", api_views.issue_collection, name="api-issue-list"),
    path("<int:pk>/", api_views.issue_resource, name="api-issue-detail"),
]
