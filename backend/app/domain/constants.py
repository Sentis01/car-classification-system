INTEGER_FEATURE = "целочисленный"
ENUM_FEATURE = "перечислимый"

PROBABILITY_CLASSES = [
    "Седан",
    "Хэтчбек",
    "Универсал",
    "Купе",
    "Кроссовер",
    "Внедорожник",
    "Минивэн",
    "Пикап",
]

FEATURES = [
    {"name": "doors", "feature_type": INTEGER_FEATURE},
    {"name": "seats", "feature_type": INTEGER_FEATURE},
    {"name": "clearance", "feature_type": INTEGER_FEATURE},
    {"name": "drive_type", "feature_type": ENUM_FEATURE},
    {"name": "body_type", "feature_type": ENUM_FEATURE},
    {"name": "trunk_volume", "feature_type": INTEGER_FEATURE},
    {"name": "purpose", "feature_type": ENUM_FEATURE},
    {"name": "cargo_platform", "feature_type": ENUM_FEATURE},
]

POSSIBLE_VALUES = {
    "doors": [{"min_numeric": 2, "max_numeric": 5}],
    "seats": [{"min_numeric": 2, "max_numeric": 9}],
    "clearance": [{"min_numeric": 120, "max_numeric": 250}],
    "drive_type": [
        {"enum_value": "Передний"},
        {"enum_value": "Задний"},
        {"enum_value": "Полный"},
    ],
    "body_type": [
        {"enum_value": "Пассажирский"},
        {"enum_value": "Грузопассажирский"},
    ],
    "trunk_volume": [{"min_numeric": 150, "max_numeric": 1500}],
    "purpose": [
        {"enum_value": "Город"},
        {"enum_value": "Семья"},
        {"enum_value": "Бездорожье"},
        {"enum_value": "Коммерческое"},
    ],
    "cargo_platform": [
        {"enum_value": "Присутствует"},
        {"enum_value": "Отсутствует"},
    ],
}

CLASS_FEATURE_VALUES = {
    "Седан": {
        "doors": [{"min_numeric": 4, "max_numeric": 4}],
        "seats": [{"min_numeric": 4, "max_numeric": 5}],
        "clearance": [{"min_numeric": 130, "max_numeric": 160}],
        "drive_type": [{"enum_value": "Передний"}, {"enum_value": "Задний"}],
        "body_type": [{"enum_value": "Пассажирский"}],
        "trunk_volume": [{"min_numeric": 400, "max_numeric": 550}],
        "purpose": [{"enum_value": "Город"}, {"enum_value": "Семья"}],
        "cargo_platform": [{"enum_value": "Отсутствует"}],
    },
    "Хэтчбек": {
        "doors": [{"min_numeric": 3, "max_numeric": 5}],
        "seats": [{"min_numeric": 4, "max_numeric": 5}],
        "clearance": [{"min_numeric": 130, "max_numeric": 170}],
        "drive_type": [{"enum_value": "Передний"}],
        "body_type": [{"enum_value": "Пассажирский"}],
        "trunk_volume": [{"min_numeric": 250, "max_numeric": 450}],
        "purpose": [{"enum_value": "Город"}],
        "cargo_platform": [{"enum_value": "Отсутствует"}],
    },
    "Универсал": {
        "doors": [{"min_numeric": 5, "max_numeric": 5}],
        "seats": [{"min_numeric": 5, "max_numeric": 5}],
        "clearance": [{"min_numeric": 140, "max_numeric": 170}],
        "drive_type": [{"enum_value": "Передний"}, {"enum_value": "Полный"}],
        "body_type": [{"enum_value": "Пассажирский"}],
        "trunk_volume": [{"min_numeric": 500, "max_numeric": 700}],
        "purpose": [{"enum_value": "Семья"}],
        "cargo_platform": [{"enum_value": "Отсутствует"}],
    },
    "Купе": {
        "doors": [{"min_numeric": 2, "max_numeric": 2}],
        "seats": [{"min_numeric": 2, "max_numeric": 4}],
        "clearance": [{"min_numeric": 120, "max_numeric": 150}],
        "drive_type": [{"enum_value": "Передний"}, {"enum_value": "Задний"}],
        "body_type": [{"enum_value": "Пассажирский"}],
        "trunk_volume": [{"min_numeric": 250, "max_numeric": 400}],
        "purpose": [{"enum_value": "Город"}],
        "cargo_platform": [{"enum_value": "Отсутствует"}],
    },
    "Кроссовер": {
        "doors": [{"min_numeric": 5, "max_numeric": 5}],
        "seats": [{"min_numeric": 5, "max_numeric": 5}],
        "clearance": [{"min_numeric": 170, "max_numeric": 200}],
        "drive_type": [{"enum_value": "Передний"}, {"enum_value": "Полный"}],
        "body_type": [{"enum_value": "Грузопассажирский"}],
        "trunk_volume": [{"min_numeric": 450, "max_numeric": 650}],
        "purpose": [{"enum_value": "Город"}, {"enum_value": "Семья"}],
        "cargo_platform": [{"enum_value": "Отсутствует"}],
    },
    "Внедорожник": {
        "doors": [{"min_numeric": 5, "max_numeric": 5}],
        "seats": [{"min_numeric": 5, "max_numeric": 7}],
        "clearance": [{"min_numeric": 200, "max_numeric": 250}],
        "drive_type": [{"enum_value": "Полный"}],
        "body_type": [{"enum_value": "Грузопассажирский"}],
        "trunk_volume": [{"min_numeric": 500, "max_numeric": 800}],
        "purpose": [{"enum_value": "Бездорожье"}],
        "cargo_platform": [{"enum_value": "Отсутствует"}],
    },
    "Минивэн": {
        "doors": [{"min_numeric": 4, "max_numeric": 5}],
        "seats": [{"min_numeric": 6, "max_numeric": 9}],
        "clearance": [{"min_numeric": 150, "max_numeric": 180}],
        "drive_type": [{"enum_value": "Передний"}, {"enum_value": "Полный"}],
        "body_type": [{"enum_value": "Грузопассажирский"}],
        "trunk_volume": [{"min_numeric": 600, "max_numeric": 1500}],
        "purpose": [{"enum_value": "Семья"}],
        "cargo_platform": [{"enum_value": "Отсутствует"}],
    },
    "Пикап": {
        "doors": [{"min_numeric": 2, "max_numeric": 4}],
        "seats": [{"min_numeric": 2, "max_numeric": 5}],
        "clearance": [{"min_numeric": 200, "max_numeric": 250}],
        "drive_type": [{"enum_value": "Задний"}, {"enum_value": "Полный"}],
        "body_type": [{"enum_value": "Грузопассажирский"}],
        "trunk_volume": [{"min_numeric": 700, "max_numeric": 1200}],
        "purpose": [{"enum_value": "Коммерческое"}],
        "cargo_platform": [{"enum_value": "Присутствует"}],
    },
}
