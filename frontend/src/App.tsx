import { Trash2 } from "lucide-react";
import axios from "axios";
import { useEffect, useMemo, useState } from "react";
import {
  checkKnowledgeIntegrity,
  classifyInstance,
  createFeature,
  createPossibleValue,
  createProbabilityClass,
  deleteFeature,
  deletePossibleValue,
  deleteProbabilityClass,
  getKnowledgeBase,
  setClassFeatureDescription,
  setClassFeatureValues
} from "./api";
import type { ClassificationResult, Feature, KnowledgeBase, KnowledgeIntegrity, PossibleValue } from "./types";

const featureOrder = [
  "doors",
  "seats",
  "clearance",
  "drive_type",
  "body_type",
  "trunk_volume",
  "purpose",
  "cargo_platform",
];

const featureLabels: Record<string, string> = {
  doors: "Количество дверей",
  seats: "Количество пассажирских мест",
  clearance: "Клиренс, мм",
  drive_type: "Тип привода",
  body_type: "Тип кузова",
  trunk_volume: "Объём багажного отделения, л",
  purpose: "Назначение автомобиля",
  cargo_platform: "Наличие грузовой платформы",
};

type ExpertModuleId = "classes" | "features" | "possible-values" | "class-description" | "class-values" | "integrity";
type SpecialistViewId = "specialist-input" | "specialist-knowledge";
type SidebarScreenId = SpecialistViewId | ExpertModuleId;
type AppMode = "specialist" | "expert";

const expertModules: Array<{ id: ExpertModuleId; title: string; description: string }> = [
  { id: "classes", title: "Классы автомобилей", description: "Создание и удаление классов" },
  { id: "features", title: "Свойства", description: "Список и типы свойств" },
  { id: "possible-values", title: "Возможные значения", description: "Области значений свойств" },
  { id: "class-description", title: "Описание свойств класса", description: "Состав свойств для класса" },
  { id: "class-values", title: "Значение свойства для класса", description: "Допустимые значения класса" },
  { id: "integrity", title: "Проверка полноты знаний", description: "Контроль базы знаний" }
];

const specialistScreens: Array<{ id: SpecialistViewId; title: string; description: string }> = [
  { id: "specialist-input", title: "Ввод свойств", description: "Определение класса автомобиля" },
  { id: "specialist-knowledge", title: "База знаний", description: "Классы, свойства и правила" }
];

function getEditorErrorMessage(error: unknown): string {
  if (!axios.isAxiosError(error)) {
    return formatEditorError("Операция редактора знаний не выполнена.");
  }

  const detail = error.response?.data?.detail;
  if (typeof detail === "string") {
    return formatEditorError(detail);
  }
  if (Array.isArray(detail) && detail.length > 0) {
    const message = detail[0]?.msg;
    if (typeof message === "string") {
      return formatEditorError(message);
    }
  }
  return formatEditorError("Операция редактора знаний не выполнена. Проверьте корректность введённых значений.");
}

function formatEditorError(message: string): string {
  return `Ошибка: «${formatMessageWithFeatureLabels(message)}»`;
}

function featureLabel(featureName: string): string {
  return featureLabels[featureName] ?? featureName;
}

function featureSortIndex(featureName: string): number {
  const index = featureOrder.indexOf(featureName);
  return index === -1 ? featureOrder.length : index;
}

function featureTypeLabel(featureType: Feature["тип_признака"]): string {
  return featureType === "целочисленный" ? "Целочисленное" : "Перечислимое";
}

function formatMessageWithFeatureLabels(message: string): string {
  return Object.entries(featureLabels).reduce(
    (current, [featureName, label]) => current.split(featureName).join(label),
    message,
  );
}

function parseIntegerValue(rawValue: string, label: string): { value: number } | { error: string } {
  const trimmed = rawValue.trim();
  if (trimmed === "") {
    return { error: `Для свойства «${label}» необходимо задать целочисленное значение.` };
  }
  const value = Number(trimmed);
  if (!Number.isInteger(value)) {
    return { error: `Значение свойства «${label}» должно быть целым числом.` };
  }
  return { value };
}

function parseIntegerRange(
  minRaw: string,
  maxRaw: string,
  label: string,
): { min: number; max: number } | { error: string } {
  const minResult = parseIntegerValue(minRaw, `${label}: минимум`);
  if ("error" in minResult) {
    return minResult;
  }
  const maxResult = parseIntegerValue(maxRaw, `${label}: максимум`);
  if ("error" in maxResult) {
    return maxResult;
  }
  if (minResult.value > maxResult.value) {
    return { error: `Минимум свойства «${label}» не может быть больше максимума.` };
  }
  return { min: minResult.value, max: maxResult.value };
}

function intervalForFeature(feature: Feature | undefined): PossibleValue | undefined {
  return feature?.возможные_значения.find((item) => item.минимум_числовой !== null);
}

export function App() {
  const [activeScreen, setActiveScreen] = useState<SidebarScreenId>("specialist-input");
  const isExpertScreen = expertModules.some((module) => module.id === activeScreen);
  const activeMode: AppMode = isExpertScreen ? "expert" : "specialist";
  const visibleScreens = activeMode === "expert" ? expertModules : specialistScreens;

  function selectMode(mode: AppMode) {
    setActiveScreen(mode === "expert" ? "classes" : "specialist-input");
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <span>Классификация автомобилей</span>
        </div>
        <nav className="sidebar-menu" aria-label="Разделы системы">
          <div className="mode-switch" aria-label="Режим работы">
            <button
              className={activeMode === "specialist" ? "active" : ""}
              type="button"
              onClick={() => selectMode("specialist")}
            >
              Специалист
            </button>
            <button
              className={activeMode === "expert" ? "active" : ""}
              type="button"
              onClick={() => selectMode("expert")}
            >
              Эксперт
            </button>
          </div>
          <div className="sidebar-group">
            {visibleScreens.map((screen) => (
              <button
                className={`menu-item ${activeScreen === screen.id ? "active" : ""}`}
                key={screen.id}
                type="button"
                onClick={() => setActiveScreen(screen.id)}
              >
                <span>{screen.title}</span>
                <small>{screen.description}</small>
              </button>
            ))}
          </div>
        </nav>
      </aside>
      <main>
        {isExpertScreen ? (
          <ExpertMode activeModule={activeScreen as ExpertModuleId} />
        ) : (
          <SpecialistMode view={activeScreen as SpecialistViewId} />
        )}
      </main>
    </div>
  );
}

function SpecialistMode({ view }: { view: SpecialistViewId }) {
  const [knowledgeBase, setKnowledgeBase] = useState<KnowledgeBase | null>(null);
  const [values, setValues] = useState<Record<string, string>>({});
  const [result, setResult] = useState<ClassificationResult | null>(null);
  const [inputError, setInputError] = useState("");
  const showKnowledgeBase = view === "specialist-knowledge";

  useEffect(() => {
    getKnowledgeBase().then(setKnowledgeBase);
  }, []);

  const features = useMemo(() => {
    const list = knowledgeBase?.свойства ?? [];
    return [...list].sort((a, b) => featureSortIndex(a.название) - featureSortIndex(b.название));
  }, [knowledgeBase]);

  async function submit() {
    const значение_свойств_автомобиля: Record<string, string | number> = {};
    for (const feature of features) {
      const rawValue = values[feature.название] ?? "";
      if (rawValue.toString().trim() === "") {
        setInputError(`Для свойства «${featureLabel(feature.название)}» необходимо задать значение для автомобиля.`);
        return;
      }
      if (feature.тип_признака === "целочисленный") {
        const parsed = parseIntegerValue(rawValue, featureLabel(feature.название));
        if ("error" in parsed) {
          setInputError(parsed.error);
          return;
        }
        const interval = intervalForFeature(feature);
        if (
          interval
          && interval.минимум_числовой !== null
          && interval.максимум_числовой !== null
          && (parsed.value < interval.минимум_числовой || parsed.value > interval.максимум_числовой)
        ) {
          setInputError(
            `Значение свойства «${featureLabel(feature.название)}» должно быть в диапазоне `
            + `[${interval.минимум_числовой}; ${interval.максимум_числовой}].`,
          );
          return;
        }
        значение_свойств_автомобиля[feature.название] = parsed.value;
        continue;
      }
      значение_свойств_автомобиля[feature.название] =
        rawValue.trim();
    }
    setInputError("");
    const response = await classifyInstance({
      описание_свойств_автомобиля: features.map((feature) => feature.название),
      значение_свойств_автомобиля
    });
    setResult(response);
  }

  return (
    <section className="workspace">
      <header className="page-header">
        <div>
          <p>{showKnowledgeBase ? "Справочник базы знаний" : "Система ввода свойств автомобиля"}</p>
          <h1>{showKnowledgeBase ? "База знаний" : "Ввод свойств автомобиля"}</h1>
        </div>
      </header>

      {!showKnowledgeBase && (
        <div className="two-column">
          <div className="panel">
            <h2>Свойства автомобиля</h2>
            <div className="field-grid">
              {features.map((feature) => (
                <FeatureInput
                  key={feature.идентификатор}
                  feature={feature}
                  value={values[feature.название] ?? ""}
                  onChange={(value) => setValues((current) => ({ ...current, [feature.название]: value }))}
                />
              ))}
            </div>
            {inputError && <p className="error">{inputError}</p>}
            <button className="primary-button classify-button" type="button" onClick={submit}>
              Определить класс автомобиля
            </button>
          </div>
          <ResultPanel result={result} />
        </div>
      )}

      {showKnowledgeBase && knowledgeBase && <KnowledgeBaseView knowledgeBase={knowledgeBase} />}
    </section>
  );
}

function ExpertMode({ activeModule }: { activeModule: ExpertModuleId }) {
  const [knowledgeBase, setKnowledgeBase] = useState<KnowledgeBase | null>(null);
  const [integrity, setIntegrity] = useState<KnowledgeIntegrity | null>(null);
  const [newClassName, setNewClassName] = useState("");
  const [newFeatureName, setNewFeatureName] = useState("");
  const [newFeatureType, setNewFeatureType] = useState<"целочисленный" | "перечислимый">("целочисленный");
  const [selectedClass, setSelectedClass] = useState("");
  const [selectedFeature, setSelectedFeature] = useState("");
  const [newEnumValue, setNewEnumValue] = useState("");
  const [newMinNumeric, setNewMinNumeric] = useState("");
  const [newMaxNumeric, setNewMaxNumeric] = useState("");
  const [message, setMessage] = useState("");
  const [editorError, setEditorError] = useState("");

  useEffect(() => {
    reloadKnowledgeBase();
  }, []);

  useEffect(() => {
    setMessage("");
    setEditorError("");
  }, [activeModule]);

  async function reloadKnowledgeBase() {
    const [base, check] = await Promise.all([getKnowledgeBase(), checkKnowledgeIntegrity()]);
    setKnowledgeBase(base);
    setIntegrity(check);
    setSelectedClass((current) => current || base.классы_автомобилей[0]?.название || "");
    setSelectedFeature((current) => current || base.свойства[0]?.название || "");
  }

  async function runAction(action: () => Promise<void>, successMessage: string) {
    try {
      setEditorError("");
      await action();
      await reloadKnowledgeBase();
      setEditorError("");
      setMessage(successMessage);
    } catch (error) {
      setMessage("");
      setEditorError(getEditorErrorMessage(error));
    }
  }

  const selectedFeatureObject = knowledgeBase?.свойства.find((feature) => feature.название === selectedFeature);
  const selectedFeatureInterval = intervalForFeature(selectedFeatureObject);
  const selectedDescription =
    knowledgeBase?.описание_свойств_класса.find((item) => item.класс_автомобиля === selectedClass)?.свойства ?? [];

  useEffect(() => {
    if (selectedFeatureObject?.тип_признака === "целочисленный") {
      setNewMinNumeric(selectedFeatureInterval?.минимум_числовой?.toString() ?? "");
      setNewMaxNumeric(selectedFeatureInterval?.максимум_числовой?.toString() ?? "");
      setNewEnumValue("");
    } else {
      setNewMinNumeric("");
      setNewMaxNumeric("");
    }
  }, [
    selectedFeature,
    selectedFeatureObject?.тип_признака,
    selectedFeatureInterval?.минимум_числовой,
    selectedFeatureInterval?.максимум_числовой,
  ]);

  return (
    <section className="workspace">
      <header className="page-header">
        <div>
          <p>Редактор знаний и база знаний</p>
          <h1>{expertModules.find((module) => module.id === activeModule)?.title ?? "Режим эксперта"}</h1>
        </div>
      </header>
      {knowledgeBase && (
        <div className="expert-module-content">
          {message && <div className="panel notice wide">{message}</div>}
          {editorError && <div className="panel error-box wide">{editorError}</div>}
          {activeModule === "classes" && <div className="panel">
            <form
              className="inline-form"
              noValidate
              onSubmit={(event) => {
                event.preventDefault();
                if (!newClassName.trim()) {
                  setMessage("");
                  setEditorError(formatEditorError("Название класса автомобиля не может быть пустым."));
                  return;
                }
                runAction(async () => {
                  await createProbabilityClass({ название: newClassName.trim() });
                  setNewClassName("");
                }, "Класс автомобиля добавлен.");
              }}
            >
              <input value={newClassName} onChange={(event) => setNewClassName(event.target.value)} placeholder="Название" />
              <button className="primary-button compact" type="submit">
                Добавить
              </button>
            </form>
            {knowledgeBase.классы_автомобилей.map((item) => (
              <div className="editable-row" key={item.идентификатор}>
                <span>{item.название}</span>
                <button
                  className="icon-button danger"
                  title="Удалить"
                  type="button"
                  onClick={() => runAction(() => deleteProbabilityClass(item.идентификатор), "Класс автомобиля удалён.")}
                >
                  <Trash2 aria-hidden="true" />
                </button>
              </div>
            ))}
          </div>}
          {activeModule === "features" && <div className="panel">
            <form
              className="stacked-form"
              noValidate
              onSubmit={(event) => {
                event.preventDefault();
                if (!newFeatureName.trim()) {
                  setMessage("");
                  setEditorError(formatEditorError("Название свойства не может быть пустым."));
                  return;
                }
                runAction(async () => {
                  await createFeature({ название: newFeatureName.trim(), тип_признака: newFeatureType });
                  setNewFeatureName("");
                }, "Свойство добавлено.");
              }}
            >
              <input value={newFeatureName} onChange={(event) => setNewFeatureName(event.target.value)} placeholder="Название" />
              <select value={newFeatureType} onChange={(event) => setNewFeatureType(event.target.value as "целочисленный" | "перечислимый")}>
                <option value="целочисленный">Целочисленное</option>
                <option value="перечислимый">Перечислимое</option>
              </select>
              <button className="primary-button compact" type="submit">
                Добавить
              </button>
            </form>
            {knowledgeBase.свойства.map((item) => (
              <div className="editable-row" key={item.идентификатор}>
                <span>{featureLabel(item.название)} ({featureTypeLabel(item.тип_признака)})</span>
                <button
                  className="icon-button danger"
                  title="Удалить"
                  type="button"
                  onClick={() => runAction(() => deleteFeature(item.идентификатор), "Свойство удалено.")}
                >
                  <Trash2 aria-hidden="true" />
                </button>
              </div>
            ))}
          </div>}
          {activeModule === "possible-values" && <div className="panel">
            <div className="editor-controls">
              <select value={selectedFeature} onChange={(event) => setSelectedFeature(event.target.value)}>
                {knowledgeBase.свойства.map((feature) => (
                  <option key={feature.идентификатор} value={feature.название}>{featureLabel(feature.название)}</option>
                ))}
              </select>
              {selectedFeatureObject?.тип_признака === "целочисленный" ? (
                <>
                  <input required value={newMinNumeric} onChange={(event) => setNewMinNumeric(event.target.value)} placeholder="Минимум" type="number" />
                  <input required value={newMaxNumeric} onChange={(event) => setNewMaxNumeric(event.target.value)} placeholder="Максимум" type="number" />
                </>
              ) : (
                <input required value={newEnumValue} onChange={(event) => setNewEnumValue(event.target.value)} placeholder="Перечислимое значение" />
              )}
              <button
                className="primary-button compact"
                type="button"
                onClick={() => {
                  if (selectedFeatureObject?.тип_признака === "целочисленный") {
                    const parsed = parseIntegerRange(newMinNumeric, newMaxNumeric, featureLabel(selectedFeatureObject.название));
                    if ("error" in parsed) {
                      setMessage("");
                      setEditorError(formatEditorError(parsed.error));
                      return;
                    }
                  }
                  if (selectedFeatureObject?.тип_признака === "перечислимый" && !newEnumValue.trim()) {
                    setMessage("");
                    setEditorError(formatEditorError("Перечислимое значение не может быть пустым."));
                    return;
                  }
                  if (
                    selectedFeatureObject?.тип_признака === "перечислимый"
                    && selectedFeatureObject.возможные_значения.some(
                      (value) => value.перечислимое_значение === newEnumValue.trim(),
                    )
                  ) {
                    setMessage("");
                    setEditorError(formatEditorError("Такое перечислимое значение для свойства уже задано."));
                    return;
                  }
                  runAction(async () => {
                    await createPossibleValue({
                      свойство: selectedFeature,
                      минимум_числовой: selectedFeatureObject?.тип_признака === "целочисленный" ? Number(newMinNumeric) : null,
                      максимум_числовой: selectedFeatureObject?.тип_признака === "целочисленный" ? Number(newMaxNumeric) : null,
                      перечислимое_значение: selectedFeatureObject?.тип_признака === "перечислимый" ? newEnumValue.trim() : null
                    });
                    setNewMinNumeric("");
                    setNewMaxNumeric("");
                    setNewEnumValue("");
                  }, "Возможное значение добавлено.");
                }}
              >
                {selectedFeatureObject?.тип_признака === "целочисленный" && selectedFeatureInterval ? "Сохранить" : "Добавить"}
              </button>
            </div>
            <div className="editable-list">
              {selectedFeatureObject?.возможные_значения.map((value) => (
                <div className="editable-row" key={value.идентификатор}>
                  <span>{formatValue(value)}</span>
                  <button
                    className="icon-button danger"
                    title="Удалить"
                    type="button"
                    onClick={() => {
                      if (value.идентификатор !== null) {
                        runAction(() => deletePossibleValue(value.идентификатор!), "Возможное значение удалено.");
                      }
                    }}
                  >
                    <Trash2 aria-hidden="true" />
                  </button>
                </div>
              ))}
            </div>
          </div>}
          {activeModule === "class-description" && <div className="panel">
            <div className="editor-controls">
              <select value={selectedClass} onChange={(event) => setSelectedClass(event.target.value)}>
                {knowledgeBase.классы_автомобилей.map((item) => (
                  <option key={item.идентификатор} value={item.название}>{item.название}</option>
                ))}
              </select>
              <button
                className="primary-button compact"
                type="button"
                disabled={selectedDescription.length === 0}
                onClick={() => runAction(() => setClassFeatureDescription({
                  класс_автомобиля: selectedClass,
                  свойства: selectedDescription
                }), "Описание свойств класса сохранено.")}
              >
                Сохранить
              </button>
              <button
                className="secondary-button compact"
                type="button"
                onClick={() => setKnowledgeBase({
                  ...knowledgeBase,
                  описание_свойств_класса: [
                    ...knowledgeBase.описание_свойств_класса.filter((item) => item.класс_автомобиля !== selectedClass),
                    {
                      класс_автомобиля: selectedClass,
                      свойства: knowledgeBase.свойства.map((feature) => feature.название)
                    }
                  ]
                })}
              >
                Выбрать все
              </button>
            </div>
            <div className="checkbox-grid">
              {knowledgeBase.свойства.map((feature) => (
                <label key={feature.идентификатор}>
                  <input
                    type="checkbox"
                    checked={selectedDescription.includes(feature.название)}
                    onChange={(event) => {
                      const next = event.target.checked
                        ? [...selectedDescription, feature.название]
                        : selectedDescription.filter((name) => name !== feature.название);
                      setKnowledgeBase({
                        ...knowledgeBase,
                        описание_свойств_класса: [
                          ...knowledgeBase.описание_свойств_класса.filter((item) => item.класс_автомобиля !== selectedClass),
                          { класс_автомобиля: selectedClass, свойства: next }
                        ]
                      });
                    }}
                  />
                  {featureLabel(feature.название)}
                </label>
              ))}
            </div>
          </div>}
          {activeModule === "class-values" && <div className="panel">
            <ClassFeatureValueEditor
              knowledgeBase={knowledgeBase}
              selectedClass={selectedClass}
              onClassChange={setSelectedClass}
              onSave={(свойство, значения) => runAction(() => setClassFeatureValues({
                класс_автомобиля: selectedClass,
                свойство,
                значения
              }), "Значение для класса сохранено.")}
            />
          </div>}
          {activeModule === "integrity" && <div className="panel">
            {integrity?.база_знаний_полна ? (
              <p className="success">База знаний заполнена полностью и не содержит противоречий.</p>
            ) : (
              integrity?.ошибки.map((error) => <p className="error" key={error}>{formatMessageWithFeatureLabels(error)}</p>)
            )}
          </div>}
        </div>
      )}
    </section>
  );
}

function ClassFeatureValueEditor(props: {
  knowledgeBase: KnowledgeBase;
  selectedClass: string;
  onClassChange: (className: string) => void;
  onSave: (свойство: string, значения: PossibleValue[]) => Promise<void>;
}) {
  const [selectedFeatureName, setSelectedFeatureName] = useState("");
  const classDescription =
    props.knowledgeBase.описание_свойств_класса.find((item) => item.класс_автомобиля === props.selectedClass)?.свойства ?? [];
  const features = props.knowledgeBase.свойства.filter((feature) => classDescription.includes(feature.название));
  const selectedFeature = features.find((feature) => feature.название === selectedFeatureName) ?? features[0];
  const currentValues =
    selectedFeature
      ? props.knowledgeBase.значение_свойства_для_класса.find(
          (item) => item.класс_автомобиля === props.selectedClass && item.свойство === selectedFeature.название
        )?.значения ?? []
      : [];
  const currentValuesKey = currentValues.map(formatValue).join("|");
  const currentInterval = currentValues.find((value) => value.минимум_числовой !== null);
  const generalInterval = intervalForFeature(selectedFeature);
  const [selectedValues, setSelectedValues] = useState<string[]>(currentValues.map(formatValue));
  const [classMinNumeric, setClassMinNumeric] = useState("");
  const [classMaxNumeric, setClassMaxNumeric] = useState("");
  const [localError, setLocalError] = useState("");

  useEffect(() => {
    setSelectedFeatureName(features[0]?.название ?? "");
  }, [props.selectedClass, classDescription.join("|")]);

  useEffect(() => {
    setLocalError("");
    if (selectedFeature?.тип_признака === "целочисленный") {
      setClassMinNumeric(currentInterval?.минимум_числовой?.toString() ?? "");
      setClassMaxNumeric(currentInterval?.максимум_числовой?.toString() ?? "");
      setSelectedValues([]);
      return;
    }
    setSelectedValues(currentValues.map(formatValue));
    setClassMinNumeric("");
    setClassMaxNumeric("");
  }, [props.selectedClass, selectedFeature?.название, currentValuesKey]);

  async function save() {
    if (!selectedFeature) {
      return;
    }
    if (selectedFeature.тип_признака === "целочисленный") {
      const parsed = parseIntegerRange(classMinNumeric, classMaxNumeric, featureLabel(selectedFeature.название));
      if ("error" in parsed) {
        setLocalError(parsed.error);
        return;
      }
      if (
        !generalInterval
        || generalInterval.минимум_числовой === null
        || generalInterval.максимум_числовой === null
      ) {
        setLocalError(`Для свойства «${featureLabel(selectedFeature.название)}» не задан общий диапазон возможных значений.`);
        return;
      }
      if (parsed.min < generalInterval.минимум_числовой || parsed.max > generalInterval.максимум_числовой) {
        setLocalError(
          `Диапазон свойства «${featureLabel(selectedFeature.название)}» должен входить в общий диапазон `
          + `[${generalInterval.минимум_числовой}; ${generalInterval.максимум_числовой}].`,
        );
        return;
      }
      setLocalError("");
      await props.onSave(selectedFeature.название, [
        {
          идентификатор: null,
          минимум_числовой: parsed.min,
          максимум_числовой: parsed.max,
          перечислимое_значение: null,
        },
      ]);
      return;
    }
    await props.onSave(
      selectedFeature.название,
      selectedFeature.возможные_значения.filter((value) => selectedValues.includes(formatValue(value))),
    );
  }

  if (features.length === 0) {
    return (
      <div className="class-value-browser">
        <ClassValueClassList
          classes={props.knowledgeBase.классы_автомобилей}
          selectedClass={props.selectedClass}
          onClassChange={props.onClassChange}
        />
        <div className="class-value-pane muted-pane">Для выбранного класса автомобиля не сформировано описание свойств класса.</div>
        <div className="class-value-pane" />
      </div>
    );
  }

  return (
    <div className="class-value-browser">
      <ClassValueClassList
        classes={props.knowledgeBase.классы_автомобилей}
        selectedClass={props.selectedClass}
        onClassChange={props.onClassChange}
      />
      <div className="class-value-pane">
        {features.map((feature) => (
          <button
            className={feature.название === selectedFeature?.название ? "class-value-nav-item active" : "class-value-nav-item"}
            key={feature.идентификатор}
            type="button"
            onClick={() => setSelectedFeatureName(feature.название)}
          >
            {featureLabel(feature.название)}
          </button>
        ))}
      </div>
      <div className="class-value-pane value-selection-pane">
        {selectedFeature?.тип_признака === "целочисленный" ? (
          <div className="range-editor">
            {generalInterval?.минимум_числовой != null && generalInterval?.максимум_числовой != null && (
              <p className="field-hint">
                Общий диапазон: [{generalInterval?.минимум_числовой}; {generalInterval?.максимум_числовой}]
              </p>
            )}
            <label className="input-block">
              <span>Минимум</span>
              <input
                type="number"
                value={classMinNumeric}
                min={generalInterval?.минимум_числовой ?? undefined}
                max={generalInterval?.максимум_числовой ?? undefined}
                onChange={(event) => setClassMinNumeric(event.target.value)}
              />
            </label>
            <label className="input-block">
              <span>Максимум</span>
              <input
                type="number"
                value={classMaxNumeric}
                min={generalInterval?.минимум_числовой ?? undefined}
                max={generalInterval?.максимум_числовой ?? undefined}
                onChange={(event) => setClassMaxNumeric(event.target.value)}
              />
            </label>
            {localError && <p className="error compact-error">{localError}</p>}
          </div>
        ) : (
          <div className="checkbox-grid value-choice-list">
            {selectedFeature?.возможные_значения.map((value) => {
              const formattedValue = formatValue(value);
              return (
                <label key={value.идентификатор ?? formattedValue}>
                  <input
                    checked={selectedValues.includes(formattedValue)}
                    type="checkbox"
                    onChange={(event) => {
                      setLocalError("");
                      setSelectedValues((current) => (
                        event.target.checked
                          ? [...current, formattedValue]
                          : current.filter((item) => item !== formattedValue)
                      ));
                    }}
                  />
                  {formattedValue}
                </label>
              );
            })}
          </div>
        )}
        <button className="primary-button compact save-in-pane" type="button" onClick={save}>
          Сохранить
        </button>
      </div>
    </div>
  );
}

function ClassValueClassList(props: {
  classes: KnowledgeBase["классы_автомобилей"];
  selectedClass: string;
  onClassChange: (className: string) => void;
}) {
  return (
    <div className="class-value-pane">
      {props.classes.map((item) => (
        <button
          className={item.название === props.selectedClass ? "class-value-nav-item active" : "class-value-nav-item"}
          key={item.идентификатор}
          type="button"
          onClick={() => props.onClassChange(item.название)}
        >
          {item.название}
        </button>
      ))}
    </div>
  );
}

function FeatureInput(props: { feature: Feature; value: string; onChange: (value: string) => void }) {
  const { feature, value, onChange } = props;
  const interval = feature.возможные_значения.find((item) => item.минимум_числовой !== null);
  const enumValues = feature.возможные_значения.filter((item) => item.перечислимое_значение !== null);

  return (
    <label className="input-block">
      <span>{featureLabel(feature.название)}</span>
      {feature.тип_признака === "целочисленный" ? (
        <input
          type="number"
          required
          value={value}
          min={interval?.минимум_числовой ?? undefined}
          max={interval?.максимум_числовой ?? undefined}
          onChange={(event) => onChange(event.target.value)}
        />
      ) : (
        <select required value={value} onChange={(event) => onChange(event.target.value)}>
          <option value="" disabled>Выберите значение</option>
          {enumValues.map((item) => (
            <option key={item.идентификатор ?? item.перечислимое_значение} value={item.перечислимое_значение ?? ""}>
              {item.перечислимое_значение}
            </option>
          ))}
        </select>
      )}
    </label>
  );
}

function ResultPanel({ result }: { result: ClassificationResult | null }) {
  const explanation = result?.класс_автомобиля
    ? result.объяснение
    : result?.объяснение.filter((line) => line !== "Класс автомобиля не определён.") ?? [];

  return (
    <div className="panel result-panel">
      <h2>Результат классификации</h2>
      {!result && <p>Результат будет выведен после запуска процедуры классификации.</p>}
      {result && (
        <>
          <div className={result.класс_автомобиля ? "result success" : "result error"}>
            {result.класс_автомобиля ? `Класс автомобиля: ${result.класс_автомобиля}` : "Класс автомобиля не определён."}
          </div>
          {result.вероятность !== null && <p>Вероятность принадлежности: {result.вероятность.toFixed(3)}</p>}
          {explanation.map((line) => <p key={line}>{formatMessageWithFeatureLabels(line)}</p>)}
          {result.опровергнутые_классы.map((item) => (
            <p key={`${item.класс_автомобиля}-${item.свойство}`}>{formatMessageWithFeatureLabels(item.сообщение)}</p>
          ))}
          {result.ранжированный_список_классов_кандидатов.length > 0 && (
            <div>
              <h3>Ранжированный список классов-кандидатов</h3>
              {result.ранжированный_список_классов_кандидатов.map((item) => (
                <p key={item.класс_автомобиля}>{item.класс_автомобиля}: {item.вероятность.toFixed(3)}</p>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}

function KnowledgeBaseView({ knowledgeBase }: { knowledgeBase: KnowledgeBase }) {
  const [selectedClass, setSelectedClass] = useState(knowledgeBase.классы_автомобилей[0]?.название ?? "");
  const selectedClassIndex = Math.max(
    0,
    knowledgeBase.классы_автомобилей.findIndex((item) => item.название === selectedClass),
  );
  const description =
    knowledgeBase.описание_свойств_класса.find((item) => item.класс_автомобиля === selectedClass)?.свойства ?? [];
  const classValues = knowledgeBase.значение_свойства_для_класса.filter((item) => item.класс_автомобиля === selectedClass);
  const rows = [...knowledgeBase.свойства]
    .sort((a, b) => featureSortIndex(a.название) - featureSortIndex(b.название))
    .map((feature) => ({
      свойство: feature.название,
      входит_в_описание: description.includes(feature.название),
      значения: classValues.find((item) => item.свойство === feature.название)?.значения ?? []
    }));

  return (
    <div className="knowledge-section">
      <div className="knowledge-content">
        <h2>Просмотр базы знаний</h2>
        <div
          className="segmented-control"
          role="tablist"
          aria-label="Классы автомобилей"
          style={{ "--selected-index": selectedClassIndex } as React.CSSProperties}
        >
          {knowledgeBase.классы_автомобилей.map((item) => (
            <button
              className={item.название === selectedClass ? "active" : ""}
              key={item.идентификатор}
              type="button"
              onClick={() => setSelectedClass(item.название)}
            >
              {item.название}
            </button>
          ))}
        </div>

        <h3>Свойства класса «{selectedClass}»</h3>
        <div className="class-values-table">
          {rows.map((row) => (
            <div className="class-values-row" key={row.свойство}>
              <span>{featureLabel(row.свойство)}</span>
              <strong className={row.входит_в_описание && row.значения.length > 0 ? "" : "missing-value"}>
                {row.входит_в_описание && row.значения.length > 0
                  ? row.значения.map(formatValue).join(", ")
                  : "значение не задано"}
              </strong>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function ValueList({ knowledgeBase }: { knowledgeBase: KnowledgeBase }) {
  return (
    <div className="knowledge-list">
      {knowledgeBase.свойства.map((feature) => (
        <p key={feature.идентификатор}>
          <strong>{featureLabel(feature.название)}</strong>: {feature.возможные_значения.map(formatValue).join(", ")}
        </p>
      ))}
    </div>
  );
}

function TermPanel({ title, items }: { title: string; items: string[] }) {
  return (
    <div className="panel">
      <h2>{title}</h2>
      {items.map((item) => <p key={item}>{item}</p>)}
    </div>
  );
}

function formatValue(value: PossibleValue): string {
  if (value.перечислимое_значение !== null) {
    return value.перечислимое_значение;
  }
  return `[${value.минимум_числовой}; ${value.максимум_числовой}]`;
}

function capitalizeFeature(value: string): string {
  return value.length > 0 ? value[0].toUpperCase() + value.slice(1) : value;
}
