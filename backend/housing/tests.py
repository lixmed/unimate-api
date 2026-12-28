from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
import requests
from django.contrib.auth import get_user_model
from django.db import connection
from rest_framework.test import APIClient

from housing import scoring
from housing.models import Flat, Residency, StudentProfile

pytestmark = pytest.mark.django_db

PROFILE = {
    "gender": "Male",
    "age": 21,
    "budget_range": 0.05,
    "sleep_code": 1,
    "faculty": "Faculty of Computers and Artificial Intelligence",
    "hometown_governorate": "Cairo",
}


def make_student(username, **changes):
    user = get_user_model().objects.create_user(username, password="a-long-pass-123")
    return StudentProfile.objects.create(user=user, **{**PROFILE, **changes})


def make_flat(owner, title="Flat", residents=(), **changes):
    fields = {"area": "Fayoum", "gender": "Male", "capacity": 3, "monthly_rent": 2000, **changes}
    flat = Flat.objects.create(owner=owner, title=title, **fields)
    for student in residents:
        Residency.objects.create(student=student, flat=flat)
    return flat


def client_for(user):
    client = APIClient()
    client.force_authenticate(user)
    return client


@pytest.fixture
def student():
    return make_student("student")


@pytest.fixture
def api(student):
    return client_for(student.user)


@pytest.fixture
def scorer(monkeypatch):
    """Replaces the scoring service and records what was sent to it."""
    sent = []

    class Reply:
        def raise_for_status(self):
            pass

        def json(self):
            flats = sent[-1]["flats"]
            scores = [
                {"flat_id": f["flat_id"], "overall_score": 0.9 - i / 10, "compatibility_label": "strong"}
                for i, f in enumerate(flats)
            ]
            return {"flat_scores": scores}

    def post(url, json, timeout):
        sent.append(json)
        return Reply()

    monkeypatch.setattr(scoring.requests, "post", post)
    return sent


# --- accounts and profile ---


def test_register_login_and_create_profile():
    client = APIClient()
    account = {"username": "new", "password": "a-long-pass-123"}
    created = client.post("/api/auth/register/", account)
    assert created.status_code == 201
    assert "password" not in created.data

    token = client.post("/api/auth/token/", account).data["access"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    assert client.get("/api/profile/").status_code == 404
    assert client.put("/api/profile/", PROFILE).status_code == 201
    assert client.put("/api/profile/", {**PROFILE, "age": 22}).status_code == 200
    assert client.get("/api/profile/").data["age"] == 22


def test_weak_password_is_rejected():
    reply = APIClient().post("/api/auth/register/", {"username": "new", "password": "12345678"})
    assert reply.status_code == 400


@pytest.mark.parametrize("field,value", [("age", 12), ("budget_range", 1.5), ("sleep_code", 9), ("gender", "x")])
def test_profile_rejects_values_the_model_cannot_score(api, field, value):
    assert api.put("/api/profile/", {**PROFILE, field: value}).status_code == 400


@pytest.mark.parametrize("url", ["/api/profile/", "/api/flats/", "/api/flats/matches/"])
def test_login_is_required(url):
    assert APIClient().get(url).status_code == 401


# --- flats ---


def test_only_the_owner_can_edit_a_flat(api, student):
    flat = make_flat(make_student("owner").user)
    assert api.patch(f"/api/flats/{flat.pk}/", {"title": "Mine"}).status_code == 403
    assert api.delete(f"/api/flats/{flat.pk}/").status_code == 403
    assert client_for(flat.owner).patch(f"/api/flats/{flat.pk}/", {"title": "New"}).status_code == 200


def test_capacity_cannot_go_below_the_residents():
    owner = make_student("owner")
    flat = make_flat(owner.user, residents=[owner, make_student("b")])
    assert client_for(owner.user).patch(f"/api/flats/{flat.pk}/", {"capacity": 1}).status_code == 400


def test_listing_flats_does_not_query_per_flat(api, student, django_assert_num_queries):
    for i in range(5):
        make_flat(student.user, title=str(i), residents=[make_student(f"r{i}")])
    with django_assert_num_queries(2):  # one count for the pages, one for the flats
        reply = api.get("/api/flats/")
    assert [flat["resident_count"] for flat in reply.data["results"]] == [1] * 5


# --- joining and leaving ---


def test_join_and_leave(api, student):
    flat = make_flat(make_student("owner").user)
    assert api.post(f"/api/flats/{flat.pk}/join/").status_code == 204
    assert api.get(f"/api/flats/{flat.pk}/").data["resident_count"] == 1
    assert api.post(f"/api/flats/{flat.pk}/leave/").status_code == 204
    assert api.post(f"/api/flats/{flat.pk}/leave/").status_code == 400


def test_cannot_join_a_full_flat(api):
    owner = make_student("owner")
    flat = make_flat(owner.user, residents=[owner], capacity=1)
    assert api.post(f"/api/flats/{flat.pk}/join/").status_code == 400
    assert flat.residencies.count() == 1


def test_cannot_live_in_two_flats(api, student):
    make_flat(student.user, residents=[student])
    other = make_flat(student.user)
    assert api.post(f"/api/flats/{other.pk}/join/").status_code == 400


def test_cannot_join_a_flat_for_another_gender(api, student):
    flat = make_flat(student.user, gender="Female")
    assert api.post(f"/api/flats/{flat.pk}/join/").status_code == 400


# --- matches ---


def test_matches_are_ranked_and_leave_out_flats_that_do_not_apply(api, student, scorer):
    owner = make_student("owner").user
    good = make_flat(owner, "good", [make_student("a")])
    also_good = make_flat(owner, "also good", [make_student("b")])
    make_flat(owner, "full", [make_student("c")], capacity=1)
    make_flat(owner, "empty")
    make_flat(owner, "women", [make_student("d", gender="Female")], gender="Female")
    make_flat(owner, "own", [student])

    reply = api.get("/api/flats/matches/")

    assert reply.status_code == 200
    assert {match["flat"]["id"] for match in reply.data} == {good.pk, also_good.pk}
    assert reply.data[0]["score"] > reply.data[1]["score"]


def test_usernames_are_not_sent_to_the_scoring_service(api, student, scorer):
    make_flat(student.user, residents=[make_student("private-name")])
    api.get("/api/flats/matches/")
    assert "private-name" not in str(scorer[0])
    assert scorer[0]["current_user"]["student_id"] == str(student.pk)


def test_scoring_service_down_gives_503(api, student, monkeypatch):
    def fail(*args, **kwargs):
        raise requests.ConnectionError

    monkeypatch.setattr(scoring.requests, "post", fail)
    make_flat(student.user, residents=[make_student("a")])
    assert api.get("/api/flats/matches/").status_code == 503


def test_matches_need_a_profile():
    user = get_user_model().objects.create_user("noprofile")
    assert client_for(user).get("/api/flats/matches/").status_code == 400


# --- two requests at the same moment ---


@pytest.mark.django_db(transaction=True)
@pytest.mark.skipif(connection.vendor != "postgresql", reason="SQLite does not lock rows")
def test_only_one_student_gets_the_last_place():
    students = [make_student(f"s{i}") for i in range(8)]
    flat = make_flat(students[0].user, capacity=1)
    start = Barrier(len(students))

    def join(student):
        client = client_for(student.user)
        start.wait()
        try:
            return client.post(f"/api/flats/{flat.pk}/join/").status_code
        finally:
            connection.close()

    with ThreadPoolExecutor(len(students)) as pool:
        replies = list(pool.map(join, students))

    assert sorted(replies) == [204] + [400] * 7
    assert flat.residencies.count() == 1
