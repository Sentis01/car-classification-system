import pytest
from fastapi.testclient import TestClient

from app.main import app


def delete_test_class_if_exists(client: TestClient, name: str = "Проверочная") -> None:
    response = client.get("/api/knowledge-base")
    assert response.status_code == 200
    for item in response.json()["классы_автомобилей"]:
        if item["название"] == name:
            delete_response = client.delete(f"/api/knowledge-base/classes/{item['идентификатор']}")
            assert delete_response.status_code == 204


@pytest.fixture(autouse=True)
def cleanup_test_class() -> None:
    with TestClient(app) as client:
        delete_test_class_if_exists(client)
    yield
    with TestClient(app) as client:
        delete_test_class_if_exists(client)


def create_test_class(client: TestClient) -> None:
    delete_test_class_if_exists(client)
    response = client.post("/api/knowledge-base/classes", json={"название": "Проверочная"})
    assert response.status_code == 200


def set_test_class_description(client: TestClient, features: list[str]) -> None:
    create_test_class(client)
    response = client.put(
        "/api/knowledge-base/class-feature-description",
        json={"класс_автомобиля": "Проверочная", "свойства": features},
    )
    assert response.status_code == 204


def test_editor_routes_create_and_delete_probability_class() -> None:
    with TestClient(app) as client:
        delete_test_class_if_exists(client)
        create_response = client.post("/api/knowledge-base/classes", json={"название": "Проверочная"})
        assert create_response.status_code == 200
        class_id = create_response.json()["идентификатор"]

        delete_response = client.delete(f"/api/knowledge-base/classes/{class_id}")
        assert delete_response.status_code == 204


def test_editor_routes_create_feature_and_possible_value() -> None:
    with TestClient(app) as client:
        create_feature_response = client.post(
            "/api/knowledge-base/features",
            json={"название": "проверочный признак", "тип_признака": "целочисленный"},
        )
        assert create_feature_response.status_code == 200
        feature_id = create_feature_response.json()["идентификатор"]

        create_value_response = client.post(
            "/api/knowledge-base/possible-values",
            json={
                "свойство": "проверочный признак",
                "минимум_числовой": 0,
                "максимум_числовой": 1,
                "перечислимое_значение": None,
            },
        )
        assert create_value_response.status_code == 200

        delete_response = client.delete(f"/api/knowledge-base/features/{feature_id}")
        assert delete_response.status_code == 204


def test_editor_routes_set_class_feature_description_and_value() -> None:
    with TestClient(app) as client:
        create_test_class(client)
        description_response = client.put(
            "/api/knowledge-base/class-feature-description",
            json={
                "класс_автомобиля": "Проверочная",
                "свойства": [
                    "doors",
                    "seats",
                    "clearance",
                    "drive_type",
                    "body_type",
                ],
            },
        )
        assert description_response.status_code == 204

        value_response = client.put(
            "/api/knowledge-base/class-feature-values",
            json={
                "класс_автомобиля": "Проверочная",
                "свойство": "drive_type",
                "значения": [
                    {
                        "идентификатор": None,
                        "минимум_числовой": None,
                        "максимум_числовой": None,
                        "перечислимое_значение": "Передний",
                    },
                    {
                        "идентификатор": None,
                        "минимум_числовой": None,
                        "максимум_числовой": None,
                        "перечислимое_значение": "Полный",
                    },
                ],
            },
        )
        assert value_response.status_code == 204


def test_editor_allows_clearing_class_feature_value_for_incomplete_knowledge_base() -> None:
    with TestClient(app) as client:
        set_test_class_description(client, ["drive_type"])
        response = client.put(
            "/api/knowledge-base/class-feature-values",
            json={
                "класс_автомобиля": "Проверочная",
                "свойство": "drive_type",
                "значения": [],
            },
        )

        assert response.status_code == 204

        integrity_response = client.get("/api/knowledge-base/integrity")
        assert integrity_response.status_code == 200
        payload = integrity_response.json()
        assert payload["база_знаний_полна"] is False
        assert (
            "Для класса автомобиля «Проверочная» и свойства «drive_type» не указано значение для класса."
            in payload["ошибки"]
        )


def test_editor_rejects_empty_class_feature_description() -> None:
    with TestClient(app) as client:
        response = client.put(
            "/api/knowledge-base/class-feature-description",
            json={"класс_автомобиля": "Проверочная", "свойства": []},
        )

        assert response.status_code == 422


def test_editor_exposes_single_general_integer_possible_value_interval() -> None:
    with TestClient(app) as client:
        response = client.get("/api/knowledge-base")

        assert response.status_code == 200
        doors = next(item for item in response.json()["свойства"] if item["название"] == "doors")
        assert doors["возможные_значения"] == [
            {
                "идентификатор": doors["возможные_значения"][0]["идентификатор"],
                "минимум_числовой": 2,
                "максимум_числовой": 5,
                "перечислимое_значение": None,
            }
        ]


def test_editor_allows_integer_class_value_inside_general_possible_value() -> None:
    with TestClient(app) as client:
        set_test_class_description(client, ["doors"])
        response = client.put(
            "/api/knowledge-base/class-feature-values",
            json={
                "класс_автомобиля": "Проверочная",
                "свойство": "doors",
                "значения": [
                    {
                        "идентификатор": None,
                        "минимум_числовой": 3,
                        "максимум_числовой": 4,
                        "перечислимое_значение": None,
                    }
                ],
            },
        )

        assert response.status_code == 204


def test_editor_rejects_multiple_integer_intervals_for_class_value() -> None:
    with TestClient(app) as client:
        set_test_class_description(client, ["doors"])
        response = client.put(
            "/api/knowledge-base/class-feature-values",
            json={
                "класс_автомобиля": "Проверочная",
                "свойство": "doors",
                "значения": [
                    {
                        "идентификатор": None,
                        "минимум_числовой": 1,
                        "максимум_числовой": 20,
                        "перечислимое_значение": None,
                    },
                    {
                        "идентификатор": None,
                        "минимум_числовой": 30,
                        "максимум_числовой": 40,
                        "перечислимое_значение": None,
                    },
                ],
            },
        )

        assert response.status_code == 422


def test_editor_rejects_class_value_outside_possible_values() -> None:
    with TestClient(app) as client:
        set_test_class_description(client, ["doors"])
        response = client.put(
            "/api/knowledge-base/class-feature-values",
            json={
                "класс_автомобиля": "Проверочная",
                "свойство": "doors",
                "значения": [
                    {
                        "идентификатор": None,
                        "минимум_числовой": 100,
                        "максимум_числовой": 200,
                        "перечислимое_значение": None,
                    }
                ],
            },
        )

        assert response.status_code == 422


def test_editor_rejects_enum_class_value_outside_possible_values() -> None:
    with TestClient(app) as client:
        set_test_class_description(client, ["purpose"])
        response = client.put(
            "/api/knowledge-base/class-feature-values",
            json={
                "класс_автомобиля": "Проверочная",
                "свойство": "purpose",
                "значения": [
                    {
                        "идентификатор": None,
                        "минимум_числовой": None,
                        "максимум_числовой": None,
                        "перечислимое_значение": "премиум",
                    }
                ],
            },
        )

        assert response.status_code == 422


def test_editor_rejects_blank_probability_class_name() -> None:
    with TestClient(app) as client:
        response = client.post("/api/knowledge-base/classes", json={"название": "   "})

        assert response.status_code == 422


def test_editor_rejects_blank_feature_name() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/api/knowledge-base/features",
            json={"название": "   ", "тип_признака": "целочисленный"},
        )

        assert response.status_code == 422


def test_editor_rejects_blank_enum_possible_value() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/api/knowledge-base/possible-values",
            json={
                "свойство": "purpose",
                "минимум_числовой": None,
                "максимум_числовой": None,
                "перечислимое_значение": "   ",
            },
        )

        assert response.status_code == 422


def test_editor_rejects_duplicate_features_in_class_description() -> None:
    with TestClient(app) as client:
        response = client.put(
            "/api/knowledge-base/class-feature-description",
            json={
                "класс_автомобиля": "Проверочная",
                "свойства": ["doors", "doors"],
            },
        )

        assert response.status_code == 422
