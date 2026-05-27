export type PossibleValue = {
  идентификатор: number | null;
  минимум_числовой: number | null;
  максимум_числовой: number | null;
  перечислимое_значение: string | null;
};

export type Feature = {
  идентификатор: number;
  название: string;
  тип_признака: "целочисленный" | "перечислимый";
  возможные_значения: PossibleValue[];
};

export type FeatureCreateInput = {
  название: string;
  тип_признака: "целочисленный" | "перечислимый";
};

export type ProbabilityClass = {
  идентификатор: number;
  название: string;
};

export type ProbabilityClassCreateInput = {
  название: string;
};

export type ClassFeatureDescription = {
  класс_автомобиля: string;
  свойства: string[];
};

export type ClassFeatureValue = {
  класс_автомобиля: string;
  свойство: string;
  значения: PossibleValue[];
};

export type PossibleValueCreateInput = {
  свойство: string;
  минимум_числовой: number | null;
  максимум_числовой: number | null;
  перечислимое_значение: string | null;
};

export type ClassFeatureDescriptionUpdateInput = {
  класс_автомобиля: string;
  свойства: string[];
};

export type ClassFeatureValueUpdateInput = {
  класс_автомобиля: string;
  свойство: string;
  значения: PossibleValue[];
};

export type KnowledgeBase = {
  классы_автомобилей: ProbabilityClass[];
  свойства: Feature[];
  описание_свойств_класса: ClassFeatureDescription[];
  значение_свойства_для_класса: ClassFeatureValue[];
};

export type KnowledgeIntegrity = {
  база_знаний_полна: boolean;
  ошибки: string[];
};

export type InstanceValueInput = {
  описание_свойств_автомобиля: string[];
  значение_свойств_автомобиля: Record<string, string | number>;
};

export type RejectionReason = {
  класс_автомобиля: string;
  свойство: string;
  значение: string | number;
  сообщение: string;
};

export type RankedCandidate = {
  класс_автомобиля: string;
  вероятность: number;
};

export type ClassificationResult = {
  класс_автомобиля: string | null;
  подходящие_классы_автомобилей: string[];
  опровергнутые_классы: RejectionReason[];
  объяснение: string[];
  вероятность: number | null;
  ранжированный_список_классов_кандидатов: RankedCandidate[];
};
