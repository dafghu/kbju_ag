# nutrition.py
"""Дневная норма КБЖУ по параметрам тела.

Основной обмен, BMR, считается по формуле Харриса–Бенедикта в редакции
1984 года (Roza & Shizgal). Дальше BMR умножается на коэффициент активности,
калорийность корректируется под цель, а калории делятся на белки, жиры
и углеводы.
"""

from typing import Final

SEX_LABELS: Final = {"male": "Мужчина", "female": "Женщина"}

# Коэффициенты физической активности (PAL).
ACTIVITY_COEFFICIENTS: Final = {
    "sedentary": 1.2,
    "light": 1.375,
    "moderate": 1.55,
    "high": 1.725,
    "very_high": 1.9,
}

ACTIVITY_LABELS: Final = {
    "sedentary": "Сидячий образ жизни",
    "light": "Лёгкая активность: 1–3 тренировки в неделю",
    "moderate": "Средняя активность: 3–5 тренировок в неделю",
    "high": "Высокая активность: 6–7 тренировок в неделю",
    "very_high": "Очень высокая: физическая работа или 2 тренировки в день",
}

# Цель меняет калорийность на ±15 % — умеренный темп без резких ограничений.
GOAL_FACTORS: Final = {"lose": 0.85, "maintain": 1.0, "gain": 1.15}

GOAL_LABELS: Final = {
    "lose": "Похудение",
    "maintain": "Поддержание веса",
    "gain": "Набор массы",
}

# Доля калорий на белки и жиры. Углеводы получают остаток, поэтому
# 4×Б + 9×Ж + 4×У в точности равно целевой калорийности.
MACRO_SPLIT: Final = {
    "lose": {"protein": 0.30, "fat": 0.28},
    "maintain": {"protein": 0.25, "fat": 0.30},
    "gain": {"protein": 0.25, "fat": 0.25},
}

# Ниже этих значений самостоятельно снижать калорийность не стоит.
MIN_CALORIES: Final = {"male": 1500, "female": 1200}

KCAL_PER_G_PROTEIN: Final = 4
KCAL_PER_G_FAT: Final = 9
KCAL_PER_G_CARBS: Final = 4


def bmi_category(bmi: float) -> str:
    """Категория ИМТ по классификации ВОЗ."""
    if bmi < 18.5:
        return "недостаточный вес"
    if bmi < 25:
        return "норма"
    if bmi < 30:
        return "избыточный вес"
    return "ожирение"


def basal_metabolic_rate(
    sex: str,
    age: int,
    height_cm: float,
    weight_kg: float,
) -> float:
    """Основной обмен по Харрису–Бенедикту (редакция 1984), ккал/сутки."""
    if sex == "male":
        return 88.362 + 13.397 * weight_kg + 4.799 * height_cm - 5.677 * age
    return 447.593 + 9.247 * weight_kg + 3.098 * height_cm - 4.330 * age


def calculate_target(
    *,
    sex: str,
    age: int,
    height_cm: float,
    weight_kg: float,
    activity: str,
    goal: str,
) -> dict:
    """Считает дневную норму калорий и макронутриентов.

    Ожидает уже провалидированные значения: пол, активность и цель — из
    перечислений выше, размеры тела — в разумных пределах (это проверяет
    pydantic-схема в main.py).
    """
    bmr = basal_metabolic_rate(sex, age, height_cm, weight_kg)
    activity_factor = ACTIVITY_COEFFICIENTS[activity]
    tdee = bmr * activity_factor

    goal_factor = GOAL_FACTORS[goal]
    raw_calories = tdee * goal_factor
    minimum = MIN_CALORIES[sex]
    calories = max(raw_calories, minimum)

    split = MACRO_SPLIT[goal]
    protein_g = calories * split["protein"] / KCAL_PER_G_PROTEIN
    fat_g = calories * split["fat"] / KCAL_PER_G_FAT
    carbs_g = (
        calories
        - protein_g * KCAL_PER_G_PROTEIN
        - fat_g * KCAL_PER_G_FAT
    ) / KCAL_PER_G_CARBS

    bmi = weight_kg / ((height_cm / 100) ** 2)
    category = bmi_category(bmi)

    notes: list[str] = [
        f"Основной обмен по формуле Харриса–Бенедикта — {round(bmr)} ккал, "
        f"с учётом активности — {round(tdee)} ккал."
    ]

    if goal != "maintain":
        percent = round((goal_factor - 1) * 100)
        notes.append(
            f"Цель «{GOAL_LABELS[goal]}»: "
            f"{'плюс' if percent > 0 else 'минус'} {abs(percent)} % "
            "к суточной норме."
        )

    if calories > raw_calories + 0.5:
        notes.append(
            f"Расчётная калорийность ниже безопасного минимума, поэтому "
            f"поднята до {minimum} ккал. Сильнее урезать рацион без врача "
            "не стоит."
        )

    if category == "недостаточный вес" and goal == "lose":
        notes.append(
            "При недостаточном весе снижать калорийность не рекомендуется — "
            "лучше выбрать поддержание или набор."
        )

    if age < 18:
        notes.append(
            "Формула выведена для взрослых: до 18 лет норму лучше уточнить "
            "у врача."
        )

    notes.append(
        "Значения ориентировочные: формула не учитывает состав тела, "
        "заболевания, беременность и индивидуальные особенности."
    )

    return {
        "calories": round(calories, 1),
        "protein": round(protein_g, 1),
        "fat": round(fat_g, 1),
        "carbs": round(carbs_g, 1),
        "bmr": round(bmr, 1),
        "tdee": round(tdee, 1),
        "bmi": round(bmi, 1),
        "bmi_category": category,
        "goal": goal,
        "goal_label": GOAL_LABELS[goal],
        "activity": activity,
        "activity_label": ACTIVITY_LABELS[activity],
        "macro_split": {
            "protein": round(split["protein"] * 100),
            "fat": round(split["fat"] * 100),
            "carbs": round(100 - split["protein"] * 100 - split["fat"] * 100),
        },
        "profile": {
            "sex": sex,
            "sex_label": SEX_LABELS[sex],
            "age": age,
            "height_cm": height_cm,
            "weight_kg": weight_kg,
            "activity": activity,
            "activity_label": ACTIVITY_LABELS[activity],
            "goal": goal,
            "goal_label": GOAL_LABELS[goal],
        },
        "notes": notes,
    }
