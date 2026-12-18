import pytest


def test_create_and_list_categories(client):
    assert client.get("/category").get_json() == []

    created = client.post("/category", json={"name": "Продукти"})

    assert created.status_code == 201
    assert created.get_json() == {"id": 1, "name": "Продукти"}
    listed = client.get("/category")
    assert listed.status_code == 200
    assert listed.get_json() == [created.get_json()]


@pytest.mark.parametrize(
    "body", [{}, {"name": ""}, {"name": None}, {"name": ["Food"]}, {"name": "x" * 101}]
)
def test_create_category_with_invalid_body(client, body):
    response = client.post("/category", json=body)

    assert response.status_code == 400
    assert response.get_json()["error"] == "invalid_request"
    assert "name" in response.get_json()["errors"]


def test_delete_category(client):
    client.post("/category", json={"name": "Food"})

    assert client.delete("/category/1").status_code == 204
    assert client.get("/category").get_json() == []

    response = client.delete("/category/1")
    assert response.status_code == 404
    assert response.get_json()["error"] == "not_found"
