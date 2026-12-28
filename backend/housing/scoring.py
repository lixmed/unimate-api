"""Client for the FastAPI scoring service (`POST /flat-scores`)."""
import requests
from django.conf import settings


class ScoringUnavailable(Exception):
    pass


def _student_payload(profile):
    # The scoring service gets an internal id, never a username.
    return {
        "student_id": str(profile.pk),
        "gender": profile.gender,
        "age": profile.age,
        "budget_range": profile.budget_range,
        "sleep_code": profile.sleep_code,
        "faculty": profile.faculty,
        "hometown_governorate": profile.hometown_governorate,
    }


def score_flats(profile, flats):
    """Return the service's scored flats, best match first."""
    payload = {
        "current_user": _student_payload(profile),
        "flats": [
            {"flat_id": str(flat.pk), "students": [_student_payload(s) for s in flat.residents.all()]}
            for flat in flats
        ],
    }
    try:
        response = requests.post(
            f"{settings.SCORING_URL}/flat-scores", json=payload, timeout=settings.SCORING_TIMEOUT_SECONDS
        )
        response.raise_for_status()
        return response.json()["flat_scores"]
    except (requests.RequestException, ValueError, KeyError) as exc:
        raise ScoringUnavailable from exc
