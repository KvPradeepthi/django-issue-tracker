import json

from django.test import TestCase
from django.urls import reverse

from issues.models import Issue


class IssuePageTests(TestCase):
    def test_create_issue_and_render_detail(self):
        response = self.client.post(
            reverse("issues:create"),
            {
                "title": "Fix sign-in",
                "description": "Users cannot sign in.",
                "priority": Issue.Priority.HIGH,
                "status": Issue.Status.OPEN,
            },
        )

        issue = Issue.objects.get()
        self.assertRedirects(response, issue.get_absolute_url())
        detail = self.client.get(issue.get_absolute_url())
        self.assertContains(detail, "Fix sign-in")
        self.assertContains(detail, "Users cannot sign in.")
        self.assertContains(detail, "High priority")

    def test_list_filters_search_status_and_priority(self):
        matching = Issue.objects.create(
            title="Login error", description="Sign-in failure", priority=Issue.Priority.HIGH
        )
        Issue.objects.create(title="Footer spacing", priority=Issue.Priority.LOW)

        response = self.client.get(
            reverse("issues:list"),
            {"q": "login", "status": Issue.Status.OPEN, "priority": Issue.Priority.HIGH},
        )

        self.assertContains(response, matching.title)
        self.assertNotContains(response, "Footer spacing")

    def test_htmx_status_update_returns_updated_card_and_saves(self):
        issue = Issue.objects.create(title="Ship feature")

        response = self.client.post(
            reverse("issues:update-status", args=[issue.pk]),
            {"status": Issue.Status.RESOLVED},
            HTTP_HX_REQUEST="true",
        )

        issue.refresh_from_db()
        self.assertEqual(issue.status, Issue.Status.RESOLVED)
        self.assertContains(response, "Resolved")
        self.assertContains(response, f'id="issue-{issue.pk}"')

    def test_invalid_status_is_rejected(self):
        issue = Issue.objects.create(title="Ship feature")
        response = self.client.post(
            reverse("issues:update-status", args=[issue.pk]), {"status": "invalid"}
        )
        issue.refresh_from_db()
        self.assertEqual(response.status_code, 400)
        self.assertEqual(issue.status, Issue.Status.OPEN)

    def test_delete_requires_post_and_removes_issue(self):
        issue = Issue.objects.create(title="Remove me")
        self.assertEqual(
            self.client.get(reverse("issues:delete", args=[issue.pk])).status_code, 405
        )
        response = self.client.post(reverse("issues:delete", args=[issue.pk]))
        self.assertRedirects(response, reverse("issues:list"))
        self.assertFalse(Issue.objects.filter(pk=issue.pk).exists())

    def test_create_rejects_blank_title(self):
        response = self.client.post(
            reverse("issues:create"),
            {
                "title": "   ",
                "description": "Missing title",
                "priority": Issue.Priority.MEDIUM,
                "status": Issue.Status.OPEN,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "This field is required.")
        self.assertFalse(Issue.objects.exists())

    def test_edit_issue_updates_fields_and_validates(self):
        issue = Issue.objects.create(
            title="Initial title",
            description="Initial description",
            priority=Issue.Priority.LOW,
            status=Issue.Status.OPEN,
        )
        get_resp = self.client.get(reverse("issues:update", args=[issue.pk]))
        self.assertContains(get_resp, "Initial title")

        invalid_resp = self.client.post(
            reverse("issues:update", args=[issue.pk]),
            {"title": "", "priority": Issue.Priority.HIGH, "status": Issue.Status.IN_PROGRESS},
        )
        self.assertEqual(invalid_resp.status_code, 200)
        self.assertContains(invalid_resp, "This field is required.")
        issue.refresh_from_db()
        self.assertEqual(issue.title, "Initial title")

        response = self.client.post(
            reverse("issues:update", args=[issue.pk]),
            {
                "title": "Updated title",
                "description": "Updated description",
                "priority": Issue.Priority.HIGH,
                "status": Issue.Status.IN_PROGRESS,
            },
        )
        self.assertRedirects(response, issue.get_absolute_url())
        issue.refresh_from_db()
        self.assertEqual(issue.title, "Updated title")
        self.assertEqual(issue.description, "Updated description")
        self.assertEqual(issue.priority, Issue.Priority.HIGH)
        self.assertEqual(issue.status, Issue.Status.IN_PROGRESS)

    def test_htmx_list_filter_returns_partial_and_empty_state(self):
        Issue.objects.create(
            title="Database latency",
            description="Investigate slow PostgreSQL queries",
            priority=Issue.Priority.HIGH,
            status=Issue.Status.IN_PROGRESS,
        )

        partial = self.client.get(
            reverse("issues:list"),
            {"q": "postgresql"},
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(partial.status_code, 200)
        self.assertContains(partial, "Database latency")
        self.assertNotContains(partial, "<!doctype html>")

        empty = self.client.get(reverse("issues:list"), {"q": "nonexistent-match"})
        self.assertEqual(empty.status_code, 200)
        self.assertContains(empty, "No issues found")

    def test_non_htmx_status_update_redirects_to_detail(self):
        issue = Issue.objects.create(title="Plain form fallback")
        response = self.client.post(
            reverse("issues:update-status", args=[issue.pk]),
            {"status": Issue.Status.IN_PROGRESS},
        )
        self.assertRedirects(response, issue.get_absolute_url())
        issue.refresh_from_db()
        self.assertEqual(issue.status, Issue.Status.IN_PROGRESS)

    def test_missing_issue_pages_return_404(self):
        self.assertEqual(self.client.get(reverse("issues:detail", args=[9999])).status_code, 404)
        self.assertEqual(self.client.get(reverse("issues:update", args=[9999])).status_code, 404)
        self.assertEqual(self.client.post(reverse("issues:delete", args=[9999])).status_code, 404)
        self.assertEqual(
            self.client.post(
                reverse("issues:update-status", args=[9999]), {"status": Issue.Status.OPEN}
            ).status_code,
            404,
        )


class IssueApiTests(TestCase):
    def test_empty_collection_returns_empty_results(self):
        response = self.client.get(reverse("api-issue-list"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"results": []})

    def test_collection_creates_and_lists_issue(self):
        response = self.client.post(
            reverse("api-issue-list"),
            data=json.dumps({"title": "API issue", "priority": "high"}),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 201)
        created = response.json()
        self.assertEqual(created["title"], "API issue")
        self.assertEqual(created["status"], Issue.Status.OPEN)
        self.assertEqual(Issue.objects.count(), 1)

        listing = self.client.get(reverse("api-issue-list"))
        self.assertEqual(listing.json()["results"][0]["id"], created["id"])

        detail = self.client.get(reverse("api-issue-detail", args=[created["id"]]))
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()["title"], "API issue")

    def test_api_rejects_invalid_json_and_unknown_fields(self):
        invalid_json = self.client.post(
            reverse("api-issue-list"), data="{", content_type="application/json"
        )
        self.assertEqual(invalid_json.status_code, 400)

        non_object = self.client.post(
            reverse("api-issue-list"), data="[]", content_type="application/json"
        )
        self.assertEqual(non_object.status_code, 400)

        unknown_field = self.client.post(
            reverse("api-issue-list"),
            data=json.dumps({"title": "Issue", "unexpected": True}),
            content_type="application/json",
        )
        self.assertEqual(unknown_field.status_code, 400)
        self.assertFalse(Issue.objects.exists())

    def test_api_validates_field_values_and_put_requirements(self):
        for payload in (
            {},
            {"title": "   "},
            {"title": "x" * 201},
            {"title": "Valid", "description": 123},
            {"title": "Valid", "status": "bogus"},
            {"title": "Valid", "priority": "urgent"},
        ):
            response = self.client.post(
                reverse("api-issue-list"),
                data=json.dumps(payload),
                content_type="application/json",
            )
            self.assertEqual(response.status_code, 400)

        issue = Issue.objects.create(
            title="Existing", description="Keep me", priority=Issue.Priority.HIGH
        )
        put_missing_title = self.client.put(
            reverse("api-issue-detail", args=[issue.pk]),
            data=json.dumps({"status": Issue.Status.RESOLVED}),
            content_type="application/json",
        )
        self.assertEqual(put_missing_title.status_code, 400)

        put_ok = self.client.put(
            reverse("api-issue-detail", args=[issue.pk]),
            data=json.dumps({"title": "Replaced title"}),
            content_type="application/json",
        )
        self.assertEqual(put_ok.status_code, 200)
        issue.refresh_from_db()
        self.assertEqual(issue.title, "Replaced title")
        self.assertEqual(issue.description, "Keep me")
        self.assertEqual(issue.priority, Issue.Priority.HIGH)

    def test_api_update_and_delete(self):
        issue = Issue.objects.create(title="Old title")
        updated = self.client.patch(
            reverse("api-issue-detail", args=[issue.pk]),
            data=json.dumps({"title": "New title", "status": "resolved"}),
            content_type="application/json",
        )
        issue.refresh_from_db()
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(issue.title, "New title")
        self.assertEqual(issue.status, Issue.Status.RESOLVED)

        deleted = self.client.delete(reverse("api-issue-detail", args=[issue.pk]))
        self.assertEqual(deleted.status_code, 204)
        self.assertFalse(Issue.objects.filter(pk=issue.pk).exists())

    def test_api_missing_resource_and_method_not_allowed(self):
        self.assertEqual(self.client.get(reverse("api-issue-detail", args=[9999])).status_code, 404)
        self.assertEqual(
            self.client.patch(
                reverse("api-issue-detail", args=[9999]),
                data=json.dumps({"title": "x"}),
                content_type="application/json",
            ).status_code,
            404,
        )
        self.assertEqual(self.client.delete(reverse("api-issue-list")).status_code, 405)
