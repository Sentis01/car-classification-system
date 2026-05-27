from app.domain.constants import ENUM_FEATURE, INTEGER_FEATURE
from app.models import ClassFeatureLink, FeaturePossibleValue
from app.repositories.knowledge_repository import KnowledgeRepository
from app.schemas.knowledge import ClassificationResultSchema, InstanceValueInput, RejectionReasonSchema
from app.services.knowledge_service import KnowledgeService
from app.services.ml_client import MLClient


class ClassificationService:
    def __init__(self, repository: KnowledgeRepository, ml_client: MLClient | None = None):
        self.knowledge_service = KnowledgeService(repository)
        self.ml_client = ml_client or MLClient()

    async def classify(self, input_data: InstanceValueInput) -> ClassificationResultSchema:
        errors = self._validate_instance_values(input_data)
        if errors:
            return ClassificationResultSchema(
                класс_автомобиля=None,
                подходящие_классы_автомобилей=[],
                опровергнутые_классы=[],
                объяснение=errors,
            )

        links_by_class = self._group_links_by_class(self.knowledge_service.get_links())
        candidates: list[str] = []
        rejected: list[RejectionReasonSchema] = []

        for class_name, links in links_by_class.items():
            class_rejected = False
            instance_features = set(input_data.описание_свойств_автомобиля)
            class_features = {link.feature.name for link in links}
            if instance_features != class_features:
                rejected.append(self._description_rejection(class_name))
                continue
            for link in links:
                feature_name = link.feature.name
                value = input_data.значение_свойств_автомобиля[feature_name]
                if not self._matches(link.feature.feature_type, value, [item.possible_value for item in link.values]):
                    rejected.append(self._rejection(class_name, feature_name, value))
                    class_rejected = True
                    break
            if not class_rejected:
                candidates.append(class_name)

        if not candidates:
            return ClassificationResultSchema(
                класс_автомобиля=None,
                подходящие_классы_автомобилей=[],
                опровергнутые_классы=rejected,
                объяснение=[
                    "Класс автомобиля не определён.",
                    "Введённые значения свойств не соответствуют ни одному из классов, заданных в базе знаний.",
                    "Обратитесь к эксперту для разрешения проблемы.",
                    "Все классы автомобилей опровергнуты по следующим причинам:",
                ],
            )

        selected_class = candidates[0]
        probability = None
        ranking = []
        if len(candidates) > 1:
            ml_class, probability, ranking = await self.ml_client.choose_probability_class(
                input_data.значение_свойств_автомобиля,
                candidates,
            )
            selected_class = ml_class or self._highest_probability_class(candidates)

        return ClassificationResultSchema(
            класс_автомобиля=selected_class,
            подходящие_классы_автомобилей=candidates,
            опровергнутые_классы=rejected,
            объяснение=[
                f"Подходящие классы автомобилей: «{', '.join(candidates)}».",
                "Другие классы автомобилей опровергнуты по следующим причинам:",
            ],
            вероятность=probability,
            ранжированный_список_классов_кандидатов=ranking,
        )

    def _validate_instance_values(self, input_data: InstanceValueInput) -> list[str]:
        knowledge_base = self.knowledge_service.get_knowledge_base()
        possible_features = {feature.название: feature for feature in knowledge_base.свойства}
        errors: list[str] = []

        if set(input_data.описание_свойств_автомобиля) != set(input_data.значение_свойств_автомобиля):
            errors.append(
                "Описание свойств автомобиля должно совпадать с свойствами, для которых задано значение для автомобиля."
            )

        for feature_name in input_data.описание_свойств_автомобиля:
            feature = possible_features.get(feature_name)
            if feature is None:
                errors.append(f"Свойство «{feature_name}» не определено в базе знаний.")
                continue
            if feature_name not in input_data.значение_свойств_автомобиля:
                errors.append(f"Для свойства «{feature_name}» не задано значение для автомобиля.")
                continue
            value = input_data.значение_свойств_автомобиля[feature_name]
            if feature.тип_признака == INTEGER_FEATURE and not isinstance(value, int):
                errors.append(f"Значение свойства «{feature_name}» должно быть целочисленным.")
                continue
            if feature.тип_признака == ENUM_FEATURE and not isinstance(value, str):
                errors.append(f"Значение свойства «{feature_name}» должно быть перечислимым.")
                continue
            if not self._matches_schema_value(value, feature.возможные_значения):
                errors.append(f"Значение «{value}» свойства «{feature_name}» не принадлежит множеству возможных значений.")

        return errors

    @staticmethod
    def _group_links_by_class(links: list[ClassFeatureLink]) -> dict[str, list[ClassFeatureLink]]:
        grouped: dict[str, list[ClassFeatureLink]] = {}
        for link in links:
            grouped.setdefault(link.probability_class.name, []).append(link)
        return grouped

    @staticmethod
    def _matches(feature_type: str, value: int | str, possible_values: list[FeaturePossibleValue]) -> bool:
        if feature_type == INTEGER_FEATURE:
            return any(item.min_numeric <= value <= item.max_numeric for item in possible_values if item.min_numeric is not None)
        return any(item.enum_value == value for item in possible_values)

    @staticmethod
    def _matches_schema_value(value: int | str, possible_values: list) -> bool:
        for possible_value in possible_values:
            if possible_value.перечислимое_значение is not None and possible_value.перечислимое_значение == value:
                return True
            if (
                possible_value.минимум_числовой is not None
                and possible_value.максимум_числовой is not None
                and isinstance(value, int)
                and possible_value.минимум_числовой <= value <= possible_value.максимум_числовой
            ):
                return True
        return False

    @staticmethod
    def _rejection(class_name: str, feature_name: str, value: int | str) -> RejectionReasonSchema:
        message = (
            f"Класс автомобиля «{class_name}» опровергнут, так как значение «{value}» свойства "
            f"«{feature_name}» не соответствует допустимым значениям, заданным для данного класса."
        )
        return RejectionReasonSchema(
            класс_автомобиля=class_name,
            свойство=feature_name,
            значение=value,
            сообщение=message,
        )

    @staticmethod
    def _description_rejection(class_name: str) -> RejectionReasonSchema:
        message = (
            f"Класс автомобиля «{class_name}» опровергнут, так как описание свойств автомобиля "
            "не совпадает с описанием свойств класса."
        )
        return RejectionReasonSchema(
            класс_автомобиля=class_name,
            свойство="описание свойств автомобиля",
            значение="не совпадает с описанием свойств класса",
            сообщение=message,
        )

    @staticmethod
    def _highest_probability_class(candidates: list[str]) -> str:
        order = [
            "Седан",
            "Хэтчбек",
            "Универсал",
            "Купе",
            "Кроссовер",
            "Внедорожник",
            "Минивэн",
            "Пикап",
        ]
        return max(candidates, key=order.index)
