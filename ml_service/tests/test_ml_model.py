from app.model import ProbabilityClassModel


def test_random_forest_accuracy_is_one() -> None:
    model = ProbabilityClassModel()

    model.train()

    assert model.accuracy == 1.0


def test_random_forest_ranks_car_candidates() -> None:
    model = ProbabilityClassModel()
    model.train()

    selected_class, probability, ranking = model.choose(
        {
            "doors": 5,
            "seats": 5,
            "clearance": 180,
            "drive_type": "Полный",
            "body_type": "Грузопассажирский",
            "trunk_volume": 600,
            "purpose": "Семья",
            "cargo_platform": "Отсутствует",
        },
        ["Кроссовер", "Универсал"],
    )

    assert selected_class in {"Кроссовер", "Универсал"}
    assert probability is not None and probability > 0.0
    assert ranking[0]["класс_автомобиля"] == selected_class
