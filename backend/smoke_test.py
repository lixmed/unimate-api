"""Runs the main flow on live services: python backend/smoke_test.py http://localhost:8001"""
import json
import sys
import time
import urllib.error
import urllib.request
import uuid

BASE = sys.argv[1].rstrip("/")
PROFILE = {
    "gender": "Male", "age": 21, "budget_range": 0.05, "sleep_code": 1,
    "faculty": "Faculty of Computers and Artificial Intelligence", "hometown_governorate": "Cairo",
}  # fmt: skip


def call(method, path, body=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(BASE + path, data, headers, method=method)
    with urllib.request.urlopen(request, timeout=30) as reply:
        return json.loads(reply.read() or "null")


def sign_up(**changes):
    account = {"username": f"smoke-{uuid.uuid4().hex[:10]}", "password": uuid.uuid4().hex}
    call("POST", "/api/auth/register/", account)
    token = call("POST", "/api/auth/token/", account)["access"]
    call("PUT", "/api/profile/", {**PROFILE, **changes}, token)
    return token


for attempt in range(30):
    try:
        urllib.request.urlopen(BASE + "/admin/login/", timeout=5)
        break
    except (urllib.error.URLError, ConnectionError):
        time.sleep(1)

similar = sign_up(age=22)
different = sign_up(age=35, budget_range=0.95, sleep_code=2, faculty="Faculty of Law", hometown_governorate="Aswan")
for token, title in [(different, "different"), (similar, "similar")]:
    flat = {"title": title, "area": "Fayoum", "gender": "Male", "capacity": 3, "monthly_rent": "2000"}
    created = call("POST", "/api/flats/", flat, token)
    call("POST", f"/api/flats/{created['id']}/join/", token=token)

matches = [m for m in call("GET", "/api/flats/matches/", token=sign_up())]
for match in matches:
    print(match["flat"]["title"], match["score"], match["label"])
assert [m["flat"]["title"] for m in matches] == ["similar", "different"], matches
print("OK")
