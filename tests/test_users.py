import pytest


def test_users_are_empty_by_default(client):
    response = client.get("/users")

    assert response.status_code == 200
    assert response.get_json() == []


def test_create_and_get_user(client):
    created = client.post("/user", json={"name": "  Мирослав "})

    assert created.status_code == 201
    assert created.get_json() == {"id": 1, "name": "Мирослав"}
    assert created.headers["Location"] == "/user/1"
    assert client.get("/user/1").get_json() == created.get_json()
    assert client.get("/users").get_json() == [created.get_json()]


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({}, "name"),
        ({"name": ""}, "name"),
        ({"name": " "}, "name"),
        ({"name": 5}, "name"),
        ({"name": None}, "name"),
        ({"name": "x" * 101}, "name"),
        ({"name": "Anna", "role": "admin"}, "role"),
        ([], "_schema"),
    ],
)
def test_create_user_with_invalid_body(client, body, field):
    response = client.post("/user", json=body)

    assert response.status_code == 400
    error = response.get_json()
    assert error["error"] == "invalid_request"
    assert error["message"] == "Request validation failed"
    assert list(error["errors"]) == [field]
    assert client.get("/users").get_json() == []


def test_name_of_maximum_length(client):
    response = client.post("/user", json={"name": "x" * 100})

    assert response.status_code == 201


@pytest.mark.parametrize("data", ["", "{not json"])
def test_create_user_with_malformed_json(client, data):
    response = client.post("/user", data=data, content_type="application/json")

    assert response.status_code == 400
    assert response.get_json()["error"] == "invalid_request"


def test_delete_user(client):
    client.post("/user", json={"name": "Anna"})

    response = client.delete("/user/1")

    assert response.status_code == 204
    assert response.data == b""
    assert client.get("/user/1").status_code == 404


def test_deleted_id_is_not_reused(client):
    client.post("/user", json={"name": "Anna"})
    client.delete("/user/1")

    assert client.post("/user", json={"name": "Petro"}).get_json()["id"] == 2


@pytest.mark.parametrize("method", ["get", "delete"])
def test_missing_user(client, method):
    response = getattr(client, method)("/user/42")

    assert response.status_code == 404
    assert response.get_json() == {
        "error": "not_found",
        "message": "User with id 42 not found",
    }


@pytest.mark.parametrize("user_id", ["0", "-1", "2147483648", "99999999999999999999"])
def test_user_id_out_of_range_is_not_found(client, user_id):
    response = client.get(f"/user/{user_id}")

    assert response.status_code == 404
    assert response.get_json()["error"] == "not_found"
