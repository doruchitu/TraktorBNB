import pytest


@pytest.mark.parametrize("origine, permisa", [
    ("http://localhost:5173", True),
    ("https://alt-site.com", False),
])
def test_cors(client, origine, permisa):
    response = client.options("/bookings/", headers={
        "Origin": origine,
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "authorization,content-type",
    })
    assert (response.headers.get("access-control-allow-origin") == origine) == permisa
