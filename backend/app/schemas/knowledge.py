from pydantic import BaseModel, Field, field_validator, model_validator


def _strip_required(value: str) -> str:
    stripped = value.strip()
    if not stripped:
        raise ValueError("Значение не может быть пустым.")
    return stripped


class PossibleValueSchema(BaseModel):
    идентификатор: int | None = None
    минимум_числовой: int | None = None
    максимум_числовой: int | None = None
    перечислимое_значение: str | None = None

    @model_validator(mode="after")
    def validate_shape(self) -> "PossibleValueSchema":
        if self.перечислимое_значение is not None:
            self.перечислимое_значение = _strip_required(self.перечислимое_значение)
        has_interval = self.минимум_числовой is not None and self.максимум_числовой is not None
        has_enum = self.перечислимое_значение is not None
        if has_interval == has_enum:
            raise ValueError("Возможное значение должно быть целочисленным интервалом или перечислимым значением.")
        if has_interval and self.минимум_числовой > self.максимум_числовой:
            raise ValueError("Минимум числовой не может быть больше максимума числового.")
        return self


class ProbabilityClassCreateSchema(BaseModel):
    название: str = Field(..., min_length=1)

    @field_validator("название")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return _strip_required(value)


class FeatureCreateSchema(BaseModel):
    название: str = Field(..., min_length=1)
    тип_признака: str

    @field_validator("название", "тип_признака")
    @classmethod
    def validate_text(cls, value: str) -> str:
        return _strip_required(value)


class PossibleValueCreateSchema(BaseModel):
    свойство: str = Field(..., min_length=1)
    минимум_числовой: int | None = None
    максимум_числовой: int | None = None
    перечислимое_значение: str | None = None

    @field_validator("свойство")
    @classmethod
    def validate_property_name(cls, value: str) -> str:
        return _strip_required(value)

    @model_validator(mode="after")
    def validate_shape(self) -> "PossibleValueCreateSchema":
        PossibleValueSchema(
            минимум_числовой=self.минимум_числовой,
            максимум_числовой=self.максимум_числовой,
            перечислимое_значение=self.перечислимое_значение,
        )
        return self


class ClassFeatureDescriptionUpdateSchema(BaseModel):
    класс_автомобиля: str = Field(..., min_length=1)
    свойства: list[str] = Field(..., min_length=1)

    @field_validator("класс_автомобиля")
    @classmethod
    def validate_class_name(cls, value: str) -> str:
        return _strip_required(value)

    @field_validator("свойства")
    @classmethod
    def validate_properties(cls, value: list[str]) -> list[str]:
        stripped = [_strip_required(item) for item in value]
        if len(stripped) != len(set(stripped)):
            raise ValueError("Описание свойств класса не должно содержать повторяющиеся значения.")
        return stripped


class ClassFeatureValueUpdateSchema(BaseModel):
    класс_автомобиля: str = Field(..., min_length=1)
    свойство: str = Field(..., min_length=1)
    значения: list[PossibleValueSchema]

    @field_validator("класс_автомобиля", "свойство")
    @classmethod
    def validate_text(cls, value: str) -> str:
        return _strip_required(value)

    @field_validator("значения")
    @classmethod
    def validate_values(cls, value: list[PossibleValueSchema]) -> list[PossibleValueSchema]:
        keys = [
            (item.минимум_числовой, item.максимум_числовой, item.перечислимое_значение)
            for item in value
        ]
        if len(keys) != len(set(keys)):
            raise ValueError("Значение для класса не должно содержать повторяющиеся значения.")
        return value


class FeatureSchema(BaseModel):
    идентификатор: int
    название: str
    тип_признака: str
    возможные_значения: list[PossibleValueSchema]


class ProbabilityClassSchema(BaseModel):
    идентификатор: int
    название: str


class ClassFeatureDescriptionSchema(BaseModel):
    класс_автомобиля: str
    свойства: list[str]


class ClassFeatureValueSchema(BaseModel):
    класс_автомобиля: str
    свойство: str
    значения: list[PossibleValueSchema]


class KnowledgeBaseSchema(BaseModel):
    классы_автомобилей: list[ProbabilityClassSchema]
    свойства: list[FeatureSchema]
    описание_свойств_класса: list[ClassFeatureDescriptionSchema]
    значение_свойства_для_класса: list[ClassFeatureValueSchema]


class InstanceValueInput(BaseModel):
    описание_свойств_автомобиля: list[str] = Field(..., min_length=1)
    значение_свойств_автомобиля: dict[str, int | str]

    @field_validator("описание_свойств_автомобиля")
    @classmethod
    def validate_instance_description(cls, value: list[str]) -> list[str]:
        stripped = [_strip_required(item) for item in value]
        if len(stripped) != len(set(stripped)):
            raise ValueError("Описание свойств автомобиля не должно содержать повторяющиеся значения.")
        return stripped

    @field_validator("значение_свойств_автомобиля")
    @classmethod
    def validate_instance_values(cls, value: dict[str, int | str]) -> dict[str, int | str]:
        result: dict[str, int | str] = {}
        for key, item in value.items():
            stripped_key = _strip_required(key)
            if isinstance(item, str):
                result[stripped_key] = _strip_required(item)
            else:
                result[stripped_key] = item
        return result


class RejectionReasonSchema(BaseModel):
    класс_автомобиля: str
    свойство: str
    значение: int | str
    сообщение: str


class CandidateRankingSchema(BaseModel):
    класс_автомобиля: str
    вероятность: float


class ClassificationResultSchema(BaseModel):
    класс_автомобиля: str | None
    подходящие_классы_автомобилей: list[str]
    опровергнутые_классы: list[RejectionReasonSchema]
    объяснение: list[str]
    вероятность: float | None = None
    ранжированный_список_классов_кандидатов: list[CandidateRankingSchema] = []


class IntegrityCheckResultSchema(BaseModel):
    база_знаний_полна: bool
    ошибки: list[str]
