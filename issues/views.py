from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import IssueForm
from .models import Issue


def issue_list(request):
    issues = Issue.objects.all()
    query = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")
    priority = request.GET.get("priority", "")

    if query:
        issues = issues.filter(Q(title__icontains=query) | Q(description__icontains=query))
    if status in Issue.Status.values:
        issues = issues.filter(status=status)
    if priority in Issue.Priority.values:
        issues = issues.filter(priority=priority)

    context = {
        "issues": issues,
        "query": query,
        "selected_status": status,
        "selected_priority": priority,
        "statuses": Issue.Status.choices,
        "priorities": Issue.Priority.choices,
    }
    template = (
        "issues/_issue_list.html"
        if request.headers.get("HX-Request") == "true"
        else "issues/issue_list.html"
    )
    return render(request, template, context)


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


@require_POST
def issue_update_status(request, pk):
    issue = get_object_or_404(Issue, pk=pk)
    status = request.POST.get("status", "")
    if status not in Issue.Status.values:
        return render(
            request,
            "issues/_status_error.html",
            {"issue": issue, "error": "Choose a valid status."},
            status=400,
        )
    issue.status = status
    issue.save(update_fields=["status", "updated_at"])
    if request.headers.get("HX-Request") == "true":
        return render(request, "issues/_issue_card.html", {"issue": issue})
    return redirect(issue.get_absolute_url())
