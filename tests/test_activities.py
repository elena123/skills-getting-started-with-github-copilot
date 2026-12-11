from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from src.app import activities, app


@pytest.fixture
def activity_data():
    return {
        "Chess Club": {
            "description": "Play chess",
            "schedule": "Fridays",
            "max_participants": 12,
            "participants": ["existing@example.com"],
        }
    }


@pytest.fixture
def client(activity_data):
    with patch.dict(activities, activity_data, clear=True):
        with TestClient(app) as test_client:
            yield test_client


def test_list_activities(client, activity_data):
    response = client.get("/activities")

    assert response.status_code == 200
    assert response.json() == activity_data


def test_signup_adds_participant_to_listing(client):
    response = client.post(
        "/activities/Chess%20Club/signup", params={"email": "new@example.com"}
    )

    assert response.status_code == 200
    assert response.json() == {"message": "Signed up new@example.com for Chess Club"}
    assert client.get("/activities").json()["Chess Club"]["participants"] == [
        "existing@example.com",
        "new@example.com",
    ]


def test_signup_unknown_activity(client):
    response = client.post(
        "/activities/Unknown/signup", params={"email": "new@example.com"}
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Activity not found"}
    assert client.get("/activities").json()["Chess Club"]["participants"] == [
        "existing@example.com"
    ]


def test_signup_duplicate_participant(client):
    response = client.post(
        "/activities/Chess%20Club/signup", params={"email": "existing@example.com"}
    )

    assert response.status_code == 400
    assert response.json() == {"detail": "Student already signed up for this activity"}
    assert client.get("/activities").json()["Chess Club"]["participants"] == [
        "existing@example.com"
    ]


def test_signup_requires_email(client):
    response = client.post("/activities/Chess%20Club/signup")

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["query", "email"]
    assert client.get("/activities").json()["Chess Club"]["participants"] == [
        "existing@example.com"
    ]
