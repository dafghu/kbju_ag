# cooking.py
# Модель изменения КБЖУ при кулинарной обработке.
#
# Почему не «минус 5–10 % от КБЖУ»:
#   * белки, жиры и углеводы при нагреве практически не разрушаются,
#     поэтому энергия блюда не уменьшается на процент «на всякий случай»;
#   * реальные механизмы потерь конкретны:
#       - вымывание крахмала/сахаров в отвар (только варка со сливом воды);
#       - вытекание жира при запекании жирного мяса и рыбы;
#       - впитывание масла при жарке (единственный случай, когда
#         энергетическая ценность растёт; масло задаётся пользователем);
#   * каждый макронутриент считается отдельно, а калорийность не умножается
#     на коэффициент, а пересчитывается по изменению БЖУ (4/9/4). Поэтому
#     для сырых продуктов сохраняются исходные значения справочника.
#
# Значения потерь — консервативные оценки по данным USDA (Table of Nutrient
# Retention Factors, Release 6; Food Yields, AH-102) и литературе по пищевой
# химии. Это именно оценки: точные потери зависят от куска, температуры,
# посуды и времени, поэтому модель намеренно не «уточняет» их до десятых.

from __future__ import annotations

from dataclasses import dataclass

# Способы приготовления: код -> подпись для интерфейса.
METHODS: dict[str, str] = {
    "raw": "Без приготовления (сырое)",
    "boiled": "Варка",
    "fried": "Жарка",
    "baked": "Запекание",
    "stewed": "Тушение",
}

# Варка со сливом отвара: доля нутриента, остающаяся в продукте.
# Применяется только к сырым продуктам и только если пользователь
# подтвердил, что отвар сливается (drained=True).
BOIL_LEACHING: dict[str, dict[str, float]] = {
    "meat": {"protein": 0.97},              # 3 % белка уходит в бульон
    "fish": {"protein": 0.98},              # рыба теряет меньше
    "grain": {"protein": 0.98, "carbs": 0.95},   # вымывание крахмала
    "legume": {"protein": 0.98, "carbs": 0.95},
    "potato": {"protein": 0.98, "carbs": 0.95},
}

# Запекание: доля жира, которая стекает из продукта. У нежирного продукта
# стекать почти нечему, поэтому коэффициент масштабируется по жирности
# (см. _bake_fat_drip).
BAKE_FAT_DRIP: dict[str, float] = {
    "meat": 0.15,
    "fish": 0.10,
}
BAKE_PROTEIN_RETENTION = 0.98  # небольшие потери с соком и каплями

# Для справки: при жарке и тушении потери макронутриентов не моделируются.
# Жарка не уменьшает КБЖУ, а масло добавляется отдельной позицией в расчёте
# (main.py), чтобы не придумывать «впитанное масло» за пользователя.

KCAL_PER_G_PROTEIN = 4.0
KCAL_PER_G_FAT = 9.0
KCAL_PER_G_CARBS = 4.0


@dataclass(frozen=True)
class Nutrients:
    protein: float
    fat: float
    carbs: float


@dataclass(frozen=True)
class Adjustment:
    nutrients: Nutrients
    effects: tuple[str, ...] = ()


def is_known_method(method: str) -> bool:
    return method in METHODS


def adjust(kbju: dict, method: str, drained: bool = False) -> Adjustment:
    """Пересчитывает БЖУ на 100 г с учётом способа приготовления.

    kbju — запись из FOOD_DB (нужны protein/fat/carbs и служебные
    поля group/cooked).
    """
    group = kbju.get("group", "other")
    cooked = bool(kbju.get("cooked", False))

    protein = float(kbju["protein"])
    fat = float(kbju["fat"])
    carbs = float(kbju["carbs"])

    if method == "raw" or not is_known_method(method):
        return Adjustment(Nutrients(protein, fat, carbs))

    # Уже готовый продукт повторно не «готовим»: иначе потери
    # применялись бы дважды (например, «гречка отварная» + метод «варка»).
    if cooked:
        return Adjustment(
            Nutrients(protein, fat, carbs),
            ("already_cooked",),
        )

    if method == "boiled" and drained:
        rule = BOIL_LEACHING.get(group)
        if rule:
            protein *= rule.get("protein", 1.0)
            carbs *= rule.get("carbs", 1.0)
            return Adjustment(
                Nutrients(protein, fat, carbs),
                ("boil_leaching",),
            )

    elif method == "baked" and group in BAKE_FAT_DRIP:
        drip = _bake_fat_drip(fat, BAKE_FAT_DRIP[group])
        protein *= BAKE_PROTEIN_RETENTION
        fat *= 1.0 - drip
        return Adjustment(
            Nutrients(protein, fat, carbs),
            ("bake_drip",),
        )

    # Варка без слива отвара, тушение, жарка без масла:
    # макронутриенты остаются в блюде.
    return Adjustment(Nutrients(protein, fat, carbs))


def _bake_fat_drip(fat_per_100g: float, base_drip: float) -> float:
    """Доля стекающего жира: у нежирного продукта она меньше."""
    return base_drip * min(1.0, max(fat_per_100g, 0.0) / 10.0)


def calories_with_delta(
    base_calories: float,
    before: Nutrients,
    after: Nutrients,
) -> float:
    """Калорийность после изменения БЖУ.

    За базу берётся калорийность из справочника (а не пересчёт 4/9/4),
    чтобы не «переписывать» данные источника для клетчатки и алкоголя.
    Меняется только вклад изменённых нутриентов.
    """
    return base_calories + (
        KCAL_PER_G_PROTEIN * (after.protein - before.protein)
        + KCAL_PER_G_FAT * (after.fat - before.fat)
        + KCAL_PER_G_CARBS * (after.carbs - before.carbs)
    )
