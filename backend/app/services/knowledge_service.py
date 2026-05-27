from fastapi import HTTPException

from app.domain.constants import ENUM_FEATURE, FEATURES, INTEGER_FEATURE, PROBABILITY_CLASSES
from app.models import ClassFeatureLink, Feature, FeaturePossibleValue
from app.repositories.knowledge_repository import KnowledgeRepository
from app.schemas.knowledge import (
    ClassFeatureDescriptionUpdateSchema,
    ClassFeatureDescriptionSchema,
    ClassFeatureValueUpdateSchema,
    ClassFeatureValueSchema,
    FeatureCreateSchema,
    FeatureSchema,
    IntegrityCheckResultSchema,
    KnowledgeBaseSchema,
    PossibleValueSchema,
    PossibleValueCreateSchema,
    ProbabilityClassCreateSchema,
    ProbabilityClassSchema,
)


class KnowledgeService:
    def __init__(self, repository: KnowledgeRepository):
        self.repository = repository

    def get_knowledge_base(self) -> KnowledgeBaseSchema:
        classes = self.repository.list_classes()
        features = self.repository.list_features()
        links = self.repository.list_class_feature_links()

        return KnowledgeBaseSchema(
            классы_автомобилей=[
                ProbabilityClassSchema(идентификатор=item.id, название=item.name) for item in classes
            ],
            свойства=[self._feature_schema(item) for item in features],
            описание_свойств_класса=self._class_descriptions(links),
            значение_свойства_для_класса=self._class_values(links),
        )

    def check_integrity(self) -> IntegrityCheckResultSchema:
        errors: list[str] = []
        classes = self.repository.list_classes()
        features = self.repository.list_features()
        links = self.repository.list_class_feature_links()

        if not classes:
            errors.append("Не заданы классы автомобилей.")
        if not features:
            errors.append("Не определены свойства автомобиля.")

        for feature in features:
            if not feature.possible_values:
                errors.append(f"Для свойства «{feature.name}» не заданы возможные значения.")

        links_by_class = {probability_class.name: [] for probability_class in classes}
        for link in links:
            links_by_class.setdefault(link.probability_class.name, []).append(link)

        for probability_class in classes:
            class_links = links_by_class.get(probability_class.name, [])
            if not class_links:
                errors.append(f"Для класса автомобиля «{probability_class.name}» не сформировано описание свойств класса.")
            links_by_feature = {link.feature.name: link for link in class_links}
            for feature in features:
                link = links_by_feature.get(feature.name)
                if link is None:
                    errors.append(
                        f"Для класса автомобиля «{probability_class.name}» и свойства «{feature.name}» "
                        "не указано значение для класса."
                    )
                    continue
                if not link.values:
                    errors.append(
                        f"Для класса автомобиля «{probability_class.name}» и свойства «{feature.name}» "
                        "не указано значение для класса."
                    )

        return IntegrityCheckResultSchema(база_знаний_полна=not errors, ошибки=errors)

    def get_links(self) -> list[ClassFeatureLink]:
        return self.repository.list_class_feature_links()

    def create_class(self, payload: ProbabilityClassCreateSchema) -> ProbabilityClassSchema:
        name = payload.название
        if self.repository.get_class_by_name(name):
            raise HTTPException(status_code=409, detail="Класс автомобиля с таким названием уже задан.")
        item = self.repository.create_class(name)
        return ProbabilityClassSchema(идентификатор=item.id, название=item.name)

    def delete_class(self, class_id: int) -> None:
        item = self.repository.get_class_by_id(class_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Класс автомобиля не найден.")
        self.repository.delete_class(item)

    def create_feature(self, payload: FeatureCreateSchema) -> FeatureSchema:
        name = payload.название
        if payload.тип_признака not in {INTEGER_FEATURE, ENUM_FEATURE}:
            raise HTTPException(status_code=422, detail="Тип свойства должен быть целочисленный или перечислимый.")
        if self.repository.get_feature_by_name(name):
            raise HTTPException(status_code=409, detail="Свойство с таким названием уже задано.")
        item = self.repository.create_feature(name, payload.тип_признака)
        return self._feature_schema(item)

    def delete_feature(self, feature_id: int) -> None:
        item = self.repository.get_feature_by_id(feature_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Свойство не найдено.")
        self.repository.delete_feature(item)

    def create_possible_value(self, payload: PossibleValueCreateSchema) -> PossibleValueSchema:
        feature = self.repository.get_feature_by_name(payload.свойство)
        if feature is None:
            raise HTTPException(status_code=404, detail="Свойство не найдено.")
        self._validate_possible_value_for_feature(
            feature,
            payload.минимум_числовой,
            payload.максимум_числовой,
            payload.перечислимое_значение,
        )
        existing = self.repository.find_possible_value(
            feature,
            payload.минимум_числовой,
            payload.максимум_числовой,
            payload.перечислимое_значение,
        )
        if existing:
            if feature.feature_type == INTEGER_FEATURE and not existing.class_values:
                return self._possible_value_schema(existing)
            raise HTTPException(status_code=409, detail="Такое возможное значение для свойства уже задано.")
        if feature.feature_type == INTEGER_FEATURE:
            general_value = self._general_integer_possible_value(feature)
            self._validate_existing_class_values_inside_interval(
                feature,
                payload.минимум_числовой,
                payload.максимум_числовой,
            )
            if general_value is not None:
                item = self.repository.update_possible_value(
                    general_value,
                    payload.минимум_числовой,
                    payload.максимум_числовой,
                    None,
                )
                return self._possible_value_schema(item)
        item = self.repository.create_possible_value(
            feature,
            payload.минимум_числовой,
            payload.максимум_числовой,
            payload.перечислимое_значение,
        )
        return self._possible_value_schema(item)

    def delete_possible_value(self, possible_value_id: int) -> None:
        item = self.repository.get_possible_value_by_id(possible_value_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Возможное значение не найдено.")
        self.repository.delete_possible_value(item)

    def set_class_feature_description(self, payload: ClassFeatureDescriptionUpdateSchema) -> None:
        probability_class = self.repository.get_class_by_name(payload.класс_автомобиля)
        if probability_class is None:
            raise HTTPException(status_code=404, detail="Класс автомобиля не найден.")
        features: list[Feature] = []
        for feature_name in payload.свойства:
            feature = self.repository.get_feature_by_name(feature_name)
            if feature is None:
                raise HTTPException(status_code=404, detail=f"Свойство «{feature_name}» не найдено.")
            features.append(feature)
        self.repository.set_class_feature_description(probability_class, features)

    def set_class_feature_values(self, payload: ClassFeatureValueUpdateSchema) -> None:
        probability_class = self.repository.get_class_by_name(payload.класс_автомобиля)
        if probability_class is None:
            raise HTTPException(status_code=404, detail="Класс автомобиля не найден.")
        feature = self.repository.get_feature_by_name(payload.свойство)
        if feature is None:
            raise HTTPException(status_code=404, detail="Свойство не найдено.")
        link = self.repository.get_class_feature_link(probability_class, feature)
        if link is None:
            raise HTTPException(
                status_code=422,
                detail="Свойство должно входить в описание свойств класса перед заданием значения для класса.",
            )

        if feature.feature_type == INTEGER_FEATURE and len(payload.значения) > 1:
            raise HTTPException(
                status_code=422,
                detail="Для целочисленного свойства класса может быть задан только один допустимый интервал значений.",
            )

        possible_values: list[FeaturePossibleValue] = []
        for value in payload.значения:
            self._validate_possible_value_for_feature(
                feature,
                value.минимум_числовой,
                value.максимум_числовой,
                value.перечислимое_значение,
            )
            if not self._value_is_inside_feature_possible_values(feature, value):
                raise HTTPException(
                    status_code=422,
                    detail="Значение для класса должно быть подмножеством множества возможных значений свойства.",
                )
            possible_value = self.repository.find_possible_value(
                feature,
                value.минимум_числовой,
                value.максимум_числовой,
                value.перечислимое_значение,
            )
            if possible_value is None:
                if feature.feature_type != INTEGER_FEATURE:
                    raise HTTPException(
                        status_code=422,
                        detail="Значение для класса должно быть выбрано из множества возможных значений свойства.",
                    )
                possible_value = self.repository.create_possible_value(
                    feature,
                    value.минимум_числовой,
                    value.максимум_числовой,
                    None,
                )
            possible_values.append(possible_value)

        self.repository.set_class_feature_values(probability_class, feature, possible_values)

    @staticmethod
    def _feature_schema(feature: Feature) -> FeatureSchema:
        return FeatureSchema(
            идентификатор=feature.id,
            название=feature.name,
            тип_признака=feature.feature_type,
            возможные_значения=[
                KnowledgeService._possible_value_schema(item)
                for item in KnowledgeService._visible_possible_values(feature)
            ],
        )

    @staticmethod
    def _possible_value_schema(value: FeaturePossibleValue) -> PossibleValueSchema:
        return PossibleValueSchema(
            идентификатор=value.id,
            минимум_числовой=value.min_numeric,
            максимум_числовой=value.max_numeric,
            перечислимое_значение=value.enum_value,
        )

    @staticmethod
    def _class_descriptions(links: list[ClassFeatureLink]) -> list[ClassFeatureDescriptionSchema]:
        grouped: dict[str, list[str]] = {}
        for link in links:
            grouped.setdefault(link.probability_class.name, []).append(link.feature.name)
        return [
            ClassFeatureDescriptionSchema(
                класс_автомобиля=class_name,
                свойства=sorted(features, key=KnowledgeService._feature_sort_key),
            )
            for class_name, features in sorted(grouped.items(), key=lambda item: KnowledgeService._class_sort_key(item[0]))
        ]

    @staticmethod
    def _class_values(links: list[ClassFeatureLink]) -> list[ClassFeatureValueSchema]:
        result: list[ClassFeatureValueSchema] = []
        for link in sorted(
            links,
            key=lambda item: (
                KnowledgeService._class_sort_key(item.probability_class.name),
                KnowledgeService._feature_sort_key(item.feature.name),
            ),
        ):
            result.append(
                ClassFeatureValueSchema(
                    класс_автомобиля=link.probability_class.name,
                    свойство=link.feature.name,
                    значения=[
                        KnowledgeService._possible_value_schema(item)
                        for item in sorted(
                            [item.possible_value for item in link.values],
                            key=KnowledgeService._possible_value_sort_key,
                        )
                    ],
                )
            )
        return result

    @staticmethod
    def _validate_possible_value_for_feature(
        feature: Feature,
        min_numeric: int | None,
        max_numeric: int | None,
        enum_value: str | None,
    ) -> None:
        if feature.feature_type == INTEGER_FEATURE and enum_value is not None:
            raise HTTPException(status_code=422, detail="Для целочисленного свойства задаётся целочисленный интервал.")
        if feature.feature_type == INTEGER_FEATURE and (min_numeric is None or max_numeric is None):
            raise HTTPException(status_code=422, detail="Для целочисленного свойства необходимо задать минимум и максимум.")
        if feature.feature_type == ENUM_FEATURE and (min_numeric is not None or max_numeric is not None):
            raise HTTPException(status_code=422, detail="Для перечислимого свойства задаётся перечислимое значение.")
        if feature.feature_type == ENUM_FEATURE and enum_value is None:
            raise HTTPException(status_code=422, detail="Для перечислимого свойства необходимо задать перечислимое значение.")

    @staticmethod
    def _value_is_inside_feature_possible_values(feature: Feature, value: PossibleValueSchema) -> bool:
        if feature.feature_type == ENUM_FEATURE:
            return any(item.enum_value == value.перечислимое_значение for item in feature.possible_values)

        general_value = KnowledgeService._general_integer_possible_value(feature)
        return (
            general_value is not None
            and general_value.min_numeric is not None
            and general_value.max_numeric is not None
            and value.минимум_числовой is not None
            and value.максимум_числовой is not None
            and general_value.min_numeric <= value.минимум_числовой <= value.максимум_числовой <= general_value.max_numeric
        )

    @staticmethod
    def _visible_possible_values(feature: Feature) -> list[FeaturePossibleValue]:
        if feature.feature_type == ENUM_FEATURE:
            return sorted(feature.possible_values, key=KnowledgeService._possible_value_sort_key)
        general_value = KnowledgeService._general_integer_possible_value(feature)
        return [general_value] if general_value is not None else []

    @staticmethod
    def _general_integer_possible_value(feature: Feature) -> FeaturePossibleValue | None:
        numeric_values = [
            item
            for item in feature.possible_values
            if item.min_numeric is not None and item.max_numeric is not None
        ]
        if not numeric_values:
            return None
        unreferenced_values = [item for item in numeric_values if not item.class_values]
        candidates = unreferenced_values or numeric_values
        return max(candidates, key=lambda item: (item.max_numeric - item.min_numeric, -item.min_numeric, -item.id))

    @staticmethod
    def _validate_existing_class_values_inside_interval(
        feature: Feature,
        min_numeric: int | None,
        max_numeric: int | None,
    ) -> None:
        if min_numeric is None or max_numeric is None:
            return
        for value in feature.possible_values:
            if not value.class_values:
                continue
            if value.min_numeric is None or value.max_numeric is None:
                continue
            if value.min_numeric < min_numeric or value.max_numeric > max_numeric:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        "Общий диапазон свойства должен включать уже заданные диапазоны "
                        "значений для классов автомобилей."
                    ),
                )

    @staticmethod
    def _class_sort_key(class_name: str) -> tuple[int, str]:
        if class_name in PROBABILITY_CLASSES:
            return PROBABILITY_CLASSES.index(class_name), class_name
        return len(PROBABILITY_CLASSES), class_name

    @staticmethod
    def _feature_sort_key(feature_name: str) -> tuple[int, str]:
        feature_names = [item["name"] for item in FEATURES]
        if feature_name in feature_names:
            return feature_names.index(feature_name), feature_name
        return len(feature_names), feature_name

    @staticmethod
    def _possible_value_sort_key(value: FeaturePossibleValue) -> tuple[int, int | str, int]:
        if value.min_numeric is not None and value.max_numeric is not None:
            return 0, value.min_numeric, value.max_numeric
        return 1, value.enum_value or "", 0
