import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client() -> TestClient:
    with TestClient(app) as test_client:
        yield test_client


FEATURE_DESCRIPTION = [
    "doors",
    "seats",
    "clearance",
    "drive_type",
    "body_type",
    "trunk_volume",
    "purpose",
    "cargo_platform",
]


def classify(client: TestClient, values: dict[str, int | str]) -> dict:
    response = client.post(
        "/api/classification",
        json={
            "описание_свойств_автомобиля": FEATURE_DESCRIPTION,
            "значение_свойств_автомобиля": values,
        },
    )
    assert response.status_code == 200
    return response.json()


def test_get_knowledge_returns_car_classes_and_properties(client: TestClient) -> None:
    response = client.get("/api/knowledge-base")
    assert response.status_code == 200

    payload = response.json()
    class_names = {item["название"] for item in payload["классы_автомобилей"]}
    property_names = {item["название"] for item in payload["свойства"]}

    assert class_names == {
        "Седан",
        "Хэтчбек",
        "Универсал",
        "Купе",
        "Кроссовер",
        "Внедорожник",
        "Минивэн",
        "Пикап",
    }
    assert property_names == {
        "doors",
        "seats",
        "clearance",
        "drive_type",
        "body_type",
        "trunk_volume",
        "purpose",
        "cargo_platform",
    }


def test_classify_sedan(client: TestClient) -> None:
    payload = classify(
        client,
        {
            "doors": 4,
            "seats": 5,
            "clearance": 150,
            "drive_type": "Передний",
            "body_type": "Пассажирский",
            "trunk_volume": 500,
            "purpose": "Семья",
            "cargo_platform": "Отсутствует",
        },
    )

    assert payload["подходящие_классы_автомобилей"] == ["Седан"]
    assert payload["класс_автомобиля"] == "Седан"


def test_classify_crossover(client: TestClient) -> None:
    payload = classify(
        client,
        {
            "doors": 5,
            "seats": 5,
            "clearance": 185,
            "drive_type": "Полный",
            "body_type": "Грузопассажирский",
            "trunk_volume": 550,
            "purpose": "Семья",
            "cargo_platform": "Отсутствует",
        },
    )

    assert payload["подходящие_классы_автомобилей"] == ["Кроссовер"]
    assert payload["класс_автомобиля"] == "Кроссовер"


def test_classify_pickup(client: TestClient) -> None:
    payload = classify(
        client,
        {
            "doors": 4,
            "seats": 5,
            "clearance": 220,
            "drive_type": "Полный",
            "body_type": "Грузопассажирский",
            "trunk_volume": 900,
            "purpose": "Коммерческое",
            "cargo_platform": "Присутствует",
        },
    )

    assert payload["подходящие_классы_автомобилей"] == ["Пикап"]
    assert payload["класс_автомобиля"] == "Пикап"


def test_classify_no_match(client: TestClient) -> None:
    payload = classify(
        client,
        {
            "doors": 2,
            "seats": 9,
            "clearance": 250,
            "drive_type": "Передний",
            "body_type": "Грузопассажирский",
            "trunk_volume": 1500,
            "purpose": "Город",
            "cargo_platform": "Отсутствует",
        },
    )

    assert payload["класс_автомобиля"] is None
    assert payload["подходящие_классы_автомобилей"] == []
    assert payload["опровергнутые_классы"]
