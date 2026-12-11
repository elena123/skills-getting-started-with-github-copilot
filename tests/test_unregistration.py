import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from src.app import activities, app


class UnregistrationTests(unittest.TestCase):
    def setUp(self):
        self.activities = patch.dict(
            activities,
            {"Chess Club": {"participants": ["first@example.com", "second@example.com"]}},
            clear=True,
        )
        self.activities.start()
        self.addCleanup(self.activities.stop)
        self.client = TestClient(app)

    def test_unregister_removes_only_the_selected_participant(self):
        response = self.client.delete(
            "/activities/Chess%20Club/signup", params={"email": "first@example.com"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            self.client.get("/activities").json()["Chess Club"]["participants"],
            ["second@example.com"],
        )

    def test_unknown_activity_returns_not_found(self):
        response = self.client.delete(
            "/activities/Unknown/signup", params={"email": "first@example.com"}
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"], "Activity not found")

    def test_unregistered_participant_returns_not_found(self):
        response = self.client.delete(
            "/activities/Chess%20Club/signup", params={"email": "missing@example.com"}
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"], "Student not signed up for this activity")
        self.assertEqual(
            activities["Chess Club"]["participants"],
            ["first@example.com", "second@example.com"],
        )


if __name__ == "__main__":
    unittest.main()
