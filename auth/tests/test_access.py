"""Offline tests for the separate Compose access service."""
import base64
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from fastapi.testclient import TestClient
from fastapi.templating import Jinja2Templates

os.environ.setdefault("SECRET_KEY", "test-only-session-key")
from auth import main as service


class AccessTests(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        key = "synthetic-test-only-review-key-not-for-deployment"
        replacements = patch.multiple(
            service, DB_PATH=str(Path(self.directory.name) / "auth.db"), REVIEW_KEY=key,
            SITE_URL="https://testserver", NTFY_TOPIC="",
            templates=Jinja2Templates(directory=str(Path(service.__file__).with_name("templates"))),
        )
        replacements.start()
        self.addCleanup(replacements.stop)
        self.client = self.enterContext(TestClient(service.app, base_url="https://testserver"))
        encoded = base64.b64encode(f"reviewer:{key}".encode()).decode()
        self.review_headers = {"Authorization": f"Basic {encoded}", "Origin": "https://testserver"}

    def request_data(self, email):
        return {"email": email, "full_name": "Test applicant", "parish_email": "parish@example.test",
                "apostolate_location": "Test parish", "password": "Test only password",
                "confirm_password": "Test only password"}

    def pending(self, email):
        with service.get_db() as db:
            return db.execute("SELECT * FROM pending_requests WHERE email=?", (email,)).fetchone()

    def test_old_signup_never_creates_account(self):
        email = "applicant@example.test"
        result = self.client.post("/auth/signup/ordo", data=self.request_data(email), follow_redirects=False)
        self.assertEqual(result.status_code, 303)
        self.assertIsNone(service.get_user(email))
        self.assertIsNone(self.pending(email))

    def test_approval_is_private_explicit_same_origin_and_not_repeatable(self):
        email = "applicant@example.test"
        self.assertEqual(self.client.post("/auth/signup/request", data=self.request_data(email)).status_code, 200)
        row = self.pending(email)
        self.assertEqual(self.client.get("/auth/review").status_code, 401)
        self.assertEqual(self.client.get("/auth/approve/" + row["approve_token"]).status_code, 404)
        self.assertEqual(self.client.get("/auth/reject/" + row["reject_token"]).status_code, 404)
        review = self.client.get("/auth/review", headers=self.review_headers)
        self.assertEqual(review.status_code, 200)
        self.assertIn(email, review.text)
        self.assertEqual(review.headers["cache-control"], "no-store")
        self.assertIsNone(service.get_user(email))
        data = {"decision": "approve", "token": row["approve_token"]}
        self.assertEqual(self.client.post("/auth/review", data=data, headers=self.review_headers).status_code, 400)
        missing_origin = {"Authorization": self.review_headers["Authorization"]}
        data["ownership_verified"] = "yes"
        self.assertEqual(self.client.post("/auth/review", data=data, headers=missing_origin).status_code, 403)
        self.assertEqual(self.client.post("/auth/review", data=data, headers=self.review_headers,
                                          follow_redirects=False).status_code, 303)
        self.assertIsNotNone(service.get_user(email))
        self.assertIsNone(self.pending(email))
        self.assertEqual(self.client.post("/auth/review", data=data, headers=self.review_headers).status_code, 404)

    def test_rejection_does_not_create_an_account(self):
        email = "other@example.test"
        self.client.post("/auth/signup/request", data=self.request_data(email))
        token = self.pending(email)["reject_token"]
        result = self.client.post("/auth/review", data={"decision": "reject", "token": token},
                                  headers=self.review_headers, follow_redirects=False)
        self.assertEqual(result.status_code, 303)
        self.assertIsNone(self.pending(email))
        self.assertIsNone(service.get_user(email))

    def test_unconfigured_review_fails_closed(self):
        with patch.object(service, "REVIEW_KEY", ""):
            self.assertEqual(self.client.get("/auth/review").status_code, 503)
            self.assertEqual(self.client.get("/auth/signup/request").status_code, 503)
            self.assertEqual(self.client.post("/auth/signup/request",
                                               data=self.request_data("test@example.test")).status_code, 503)

    def test_forwarded_relative_route_round_trips(self):
        target = "/folder/page?first=1&second=2"
        result = self.client.get("/auth/check", headers={"X-Forwarded-Uri": target}, follow_redirects=False)
        self.assertEqual(result.status_code, 302)
        self.assertEqual(parse_qs(urlsplit(result.headers["location"]).query), {"next": [target]})
        self.assertEqual(service.safe_next(target), target)
        self.assertEqual(service.safe_next("https://example.test/"), "/")

    def test_generic_notification_contains_no_review_link(self):
        with patch.object(service, "NTFY_TOPIC", "synthetic-topic"), patch.object(service.urllib.request, "urlopen") as post:
            service.send_ntfy()
        data = json.loads(post.call_args.args[0].data)
        self.assertEqual(set(data), {"topic", "title", "message", "priority"})


if __name__ == "__main__":
    unittest.main()
