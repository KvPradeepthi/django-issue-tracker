from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import IssueForm
from .models import Issue


def issue_list(request):
    issues = Issue.objects.all()
    return render(request, "issues/issue_list.html", {"issues": issues})


def issue_create(request):
    if request.method == "POST":
        form = IssueForm(request.POST)
        if form.is_valid():
            issue = form.save()
            return redirect(issue.get_absolute_url())
    else:
        form = IssueForm()
    return render(request, "issues/issue_form.html", {"form": form, "is_create": True})


def issue_detail(request, pk):
    issue = get_object_or_404(Issue, pk=pk)
    return render(request, "issues/issue_detail.html", {"issue": issue})


def issue_update(request, pk):
    issue = get_object_or_404(Issue, pk=pk)
    if request.method == "POST":
        form = IssueForm(request.POST, instance=issue)
        if form.is_valid():
            form.save()
            return redirect(issue.get_absolute_url())
    else:
        form = IssueForm(instance=issue)
    return render(
        request, "issues/issue_form.html", {"form": form, "is_create": False, "issue": issue}
    )


@require_POST
def issue_delete(request, pk):
    issue = get_object_or_404(Issue, pk=pk)
    issue.delete()
    return redirect("issues:list")
