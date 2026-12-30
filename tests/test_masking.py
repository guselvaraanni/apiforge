import json

from django.http import HttpResponse, JsonResponse

from apps.analytics.masking import response_preview


def test_secrets_are_masked():
    body = {
        "name": "Asha",
        "password": "hunter2",
        "items": [{"accessToken": "abc", "api_key": "def", "note": "key sk_live_xyz"}],
    }
    response = JsonResponse(body)

    assert json.loads(response_preview(response)) == {
        "name": "Asha",
        "password": "***",
        "items": [{"accessToken": "***", "api_key": "***", "note": "key ***"}],
    }
    # The caller's copy is untouched.
    assert json.loads(response.content) == body


def test_preview_limits():
    assert len(response_preview(JsonResponse({"text": "a" * 5000}))) == 1000
    assert response_preview(HttpResponse("password=1")) == "[non-JSON response]"
