import json

from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .models import Issue


def serialize_issue(issue):
    return {
        "id": issue.pk,
        "title": issue.title,
        "description": issue.description,
        "status": issue.status,
        "priority": issue.priority,
        "created_at": issue.created_at.isoformat(),
        "updated_at": issue.updated_at.isoformat(),
    }


def parse_payload(request):
    try:
        payload = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None, "Request body must contain valid JSON."
    if not isinstance(payload, dict):
        return None, "JSON body must be an object."
    return payload, None


def validate_fields(payload, *, creating):
    allowed = {"title", "description", "status", "priority"}
    unknown = set(payload) - allowed
    if unknown:
        return {"unknown_fields": sorted(unknown)}

    errors = {}
    if creating and not isinstance(payload.get("title"), str):
        errors["title"] = "This field is required and must be a string."
    elif "title" in payload and (
        not isinstance(payload["title"], str) or not payload["title"].strip()
    ):
        errors["title"] = "Enter a non-empty title."
    elif "title" in payload and len(payload["title"].strip()) > 200:
        errors["title"] = "Title must be at most 200 characters."

    if "description" in payload and not isinstance(payload["description"], str):
        errors["description"] = "Description must be a string."
    if "status" in payload and payload["status"] not in Issue.Status.values:
        errors["status"] = "Choose a valid status."
    if "priority" in payload and payload["priority"] not in Issue.Priority.values:
        errors["priority"] = "Choose a valid priority."
    return errors


@csrf_exempt
@require_http_methods(["GET", "POST"])
def issue_collection(request):
    if request.method == "GET":
        return JsonResponse(
            {"results": [serialize_issue(issue) for issue in Issue.objects.all()]}
        )

    payload, error = parse_payload(request)
    if error:
        return JsonResponse({"error": error}, status=400)
    errors = validate_fields(payload, creating=True)
    if errors:
        return JsonResponse({"errors": errors}, status=400)

    issue = Issue.objects.create(
        title=payload["title"].strip(),
        description=payload.get("description", ""),
        status=payload.get("status", Issue.Status.OPEN),
        priority=payload.get("priority", Issue.Priority.MEDIUM),
    )
    return JsonResponse(serialize_issue(issue), status=201)


@csrf_exempt
@require_http_methods(["GET", "PATCH", "PUT", "DELETE"])
def issue_resource(request, pk):
    issue = Issue.objects.filter(pk=pk).first()
    if issue is None:
        return JsonResponse({"error": "Issue not found."}, status=404)
    if request.method == "GET":
        return JsonResponse(serialize_issue(issue))
    if request.method == "DELETE":
        issue.delete()
        return HttpResponse(status=204)

    payload, error = parse_payload(request)
    if error:
        return JsonResponse({"error": error}, status=400)
    errors = validate_fields(payload, creating=False)
    if errors:
        return JsonResponse({"errors": errors}, status=400)
    if request.method == "PUT" and "title" not in payload:
        return JsonResponse({"errors": {"title": "This field is required for PUT."}}, status=400)

    for field in ("title", "description", "status", "priority"):
        if field in payload:
            value = payload[field]
            setattr(issue, field, value.strip() if field == "title" else value)
    issue.save()
    return JsonResponse(serialize_issue(issue))
