# main.py
import os
import re
import sys
from pathlib import Path
from typing import Literal

# Приложение могут запускать по-разному:
#   uvicorn main:app --app-dir backend   (main уже в sys.path)
#   uvicorn backend.main:app             (backend в sys.path, но не его содержимое)
# Поэтому папку с модулями добавляем явно — до локальных импортов ниже.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from cooking import (
    KCAL_PER_G_FAT,
    METHODS,
    Nutrients,
    adjust,
    calories_with_delta,
    is_known_method,
)
from food_db import FOOD_DB, UNIT_GRAMS
from llm_parser import parse_with_llm
from nutrition import calculate_target

WEB_ROOT = Path(__file__).resolve().parent.parent / "static"
FRONTEND_ASSETS = {"index.html", "style.css", "app.js", "manifest.json", "sw.js"}
ICON_ASSETS = {"icon-192.png", "icon-512.png", "apple-touch-icon.png"}

app = FastAPI(title="КБЖУ Агент API")

# Читаем .env до разбора переменных окружения: llm_parser делает то же самое,
# но импортируется ниже, а ALLOWED_ORIGINS нужен уже здесь.
load_dotenv(Path(__file__).resolve().parent / ".env")

# Дополнительные origin'ы на случай, если фронтенд вынесен на отдельный домен.
# Задаются через запятую, например:
# ALLOWED_ORIGINS=https://my-frontend.netlify.app
EXTRA_ORIGINS = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", "").split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    # Любой локальный порт: 8000, 5500 (Live Server), 3000 и т.д.
    allow_origins=EXTRA_ORIGINS,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_methods=["*"],
    allow_headers=["*"],
)


class MealRequest(BaseModel):
    ingredients: str
    cooking_method: str = "raw"
    drained: bool = False  # сливается ли отвар после варки
    oil_grams: float = Field(default=0.0, ge=0, le=1000)  # масло для готовки
    # Необязательные веса: без них блюдо считается равным сумме граммовок,
    # а порция не рассчитывается (её можно указать после расчёта в интерфейсе).
    total_weight_g: float | None = Field(default=None, ge=0, le=100000)
    portion_weight_g: float | None = Field(default=None, ge=0, le=100000)


class TargetRequest(BaseModel):
    """Параметры тела для расчёта дневной нормы КБЖУ."""

    sex: Literal["male", "female"]
    age: int = Field(ge=14, le=100)
    height_cm: float = Field(ge=100, le=250)
    weight_kg: float = Field(ge=25, le=350)
    activity: Literal[
        "sedentary", "light", "moderate", "high", "very_high"
    ] = "moderate"
    goal: Literal["lose", "maintain", "gain"] = "maintain"


def parse_ingredients_regex(text: str) -> list[tuple[str, float]]:
    """
    Старый regex-парсер. Оставлен как fallback на случай, если LLM недоступна.
    """
    items = []
    for chunk in re.split(r"[,;\n]", text):
        chunk = chunk.strip().lower()
        if not chunk:
            continue

        unit_pattern = "|".join(re.escape(u) for u in sorted(UNIT_GRAMS, key=len, reverse=True))
        pattern = rf"(\d+(?:[.,]\d+)?)\s*({unit_pattern}|г|гр|g|мл)?"
        match = re.search(pattern, chunk)
        if not match:
            continue

        amount = float(match.group(1).replace(",", "."))
        unit = (match.group(2) or "г").strip()

        if unit in UNIT_GRAMS:
            grams = amount * UNIT_GRAMS[unit]
        elif unit in ("мл",):
            grams = amount
        else:
            grams = amount

        name = chunk[:match.start()].strip()
        name = re.sub(r"\s+", " ", name)
        if name and grams > 0:
            items.append((name, grams))

    return items


def lookup_food(name: str) -> tuple[str, dict] | None:
    name = name.strip().lower()
    if name in FOOD_DB:
        return name, FOOD_DB[name]

    # Вхождений может быть несколько. Из названий, целиком входящих в запрос,
    # берём самое длинное («сахарозаменитель» — это не «сахар», «оливковое
    # масло» — не просто «масло»). Если же запрос короче названия, берём
    # самое короткое: «курица» ближе к «курица», чем к «куриная грудка».
    contained = [key for key in FOOD_DB if key in name]
    if contained:
        key = max(contained, key=len)
        return key, FOOD_DB[key]

    containing = [key for key in FOOD_DB if name in key]
    if containing:
        key = min(containing, key=len)
        return key, FOOD_DB[key]

    return None


def build_cooking_notes(
    method: str,
    requested_method: str,
    drained: bool,
    oil_grams: float,
    effects: dict[str, int],
    fat_dripped_g: float,
    protein_leached_g: float,
    carb_leached_g: float,
) -> list[str]:
    """Короткие пояснения к тому, что именно было учтено."""
    notes: list[str] = []

    if method != requested_method:
        notes.append(
            f"Неизвестный способ приготовления «{requested_method}» — "
            "расчёт выполнен без обработки."
        )

    if method == "boiled":
        if drained and effects["boil_leaching"]:
            lost = []
            if carb_leached_g > 0.05:
                lost.append(f"углеводов {carb_leached_g:.1f} г")
            if protein_leached_g > 0.05:
                lost.append(f"белка {protein_leached_g:.1f} г")
            if lost:
                notes.append("Варка со сливом отвара: вымылось " + " и ".join(lost) + ".")
        elif drained:
            notes.append(
                "Варка со сливом отвара: для этих продуктов заметных потерь БЖУ нет."
            )
        else:
            notes.append("Варка без слива отвара: макронутриенты остаются в блюде.")

    elif method == "baked":
        if effects["bake_drip"]:
            notes.append(
                f"Запекание: стекло {fat_dripped_g:.1f} г жира "
                f"(≈{fat_dripped_g * KCAL_PER_G_FAT:.0f} ккал)."
            )
        else:
            notes.append("Запекание: испаряется только вода, БЖУ не меняется.")

    elif method == "fried":
        notes.append(
            "Жарка не уменьшает БЖУ: при использовании масла укажите его "
            "в поле «Масло для готовки» — оно добавится отдельной позицией."
        )

    elif method == "stewed":
        notes.append("Тушение: всё остаётся в посуде, потерь макронутриентов нет.")

    if effects["already_cooked"]:
        notes.append(
            f"Продукты, уже прошедшие готовку, повторно не пересчитывались: "
            f"{effects['already_cooked']} шт."
        )

    if oil_grams > 0:
        notes.append(
            f"Добавлено масла: {oil_grams:g} г "
            f"(+{oil_grams * KCAL_PER_G_FAT:.0f} ккал)."
        )

    return notes


def scale_nutrients(values: dict[str, float], factor: float) -> dict[str, float]:
    """Пересчитывает КБЖУ на другую массу — порцию или 100 г блюда."""
    return {key: round(value * factor, 1) for key, value in values.items()}


@app.post("/api/calculate")
def calculate(request: MealRequest):
    # 1. Пытаемся распарсить через LLM
    parsed = parse_with_llm(request.ingredients)

    # 2. Если LLM не справилась — используем старый regex-парсер
    if not parsed:
        parsed = parse_ingredients_regex(request.ingredients)

    requested_method = request.cooking_method.strip().lower()
    method = requested_method if is_known_method(requested_method) else "raw"

    if not parsed:
        return {
            "error": "Не удалось распознать ингредиенты. Попробуйте переформулировать запрос.",
            "calories": 0, "protein": 0, "fat": 0, "carbs": 0,
            "dish_weight_g": 0,
            "per_100g": None,
            "per_portion": None,
            "details": [],
            "cooking": {
                "method": method,
                "label": METHODS[method],
                "drained": bool(request.drained),
                "oil_grams": round(request.oil_grams, 1),
                "notes": [],
            },
        }

    totals = {"calories": 0.0, "protein": 0.0, "fat": 0.0, "carbs": 0.0}
    details = []
    effects = {"boil_leaching": 0, "bake_drip": 0, "already_cooked": 0}
    fat_dripped_g = 0.0
    protein_leached_g = 0.0
    carb_leached_g = 0.0

    for name, grams in parsed:
        found = lookup_food(name)
        if found is None:
            details.append({
                "name": name,
                "grams": grams,
                "found": False,
            })
            continue

        canonical_name, kbju = found
        before = Nutrients(
            float(kbju["protein"]),
            float(kbju["fat"]),
            float(kbju["carbs"]),
        )
        adjustment = adjust(kbju, method, request.drained)
        after = adjustment.nutrients

        # Калорийность не умножаем на коэффициент: меняем только вклад
        # тех нутриентов, которые реально изменились.
        per_100_calories = calories_with_delta(
            float(kbju["calories"]), before, after
        )

        k = grams / 100.0
        item = {
            "name": canonical_name,
            "grams": grams,
            "calories": round(per_100_calories * k, 1),
            "protein": round(after.protein * k, 1),
            "fat": round(after.fat * k, 1),
            "carbs": round(after.carbs * k, 1),
            "found": True,
        }
        details.append(item)

        for effect in adjustment.effects:
            effects[effect] = effects.get(effect, 0) + 1

        fat_dripped_g += max(0.0, before.fat - after.fat) * k
        protein_leached_g += max(0.0, before.protein - after.protein) * k
        carb_leached_g += max(0.0, before.carbs - after.carbs) * k

        for key in totals:
            totals[key] += item[key]

    # Масло для готовки — отдельная позиция, а не «потеря» продукта.
    oil_grams = round(float(request.oil_grams), 1)
    if oil_grams > 0:
        oil_item = {
            "name": "масло добавленное",
            "grams": oil_grams,
            "calories": round(oil_grams * KCAL_PER_G_FAT, 1),
            "protein": 0.0,
            "fat": oil_grams,
            "carbs": 0.0,
            "found": True,
        }
        details.append(oil_item)
        for key in totals:
            totals[key] += oil_item[key]

    # Итог = сумма уже округлённых строк разбивки, поэтому цифры всегда сходятся.
    for key in totals:
        totals[key] = round(totals[key], 1)

    notes = build_cooking_notes(
        method=method,
        requested_method=requested_method,
        drained=request.drained,
        oil_grams=oil_grams,
        effects=effects,
        fat_dripped_g=fat_dripped_g,
        protein_leached_g=protein_leached_g,
        carb_leached_g=carb_leached_g,
    )

    # Вес готового блюда. По умолчанию — сумма граммовок и масла: вода при
    # варке/запекании не моделируется, поэтому фактический вес можно передать
    # явно (его же можно поправить в интерфейсе уже после расчёта).
    ingredients_weight = sum(grams for _, grams in parsed) + oil_grams
    dish_weight = round(
        float(request.total_weight_g)
        if request.total_weight_g is not None
        else ingredients_weight,
        1,
    )

    per_100g = (
        scale_nutrients(totals, 100.0 / dish_weight) if dish_weight > 0 else None
    )

    portion = request.portion_weight_g
    per_portion = None
    if portion is not None and portion > 0 and dish_weight > 0:
        per_portion = {"weight_g": round(float(portion), 1)}
        per_portion.update(scale_nutrients(totals, float(portion) / dish_weight))

    return {
        "calories": totals["calories"],
        "protein": totals["protein"],
        "fat": totals["fat"],
        "carbs": totals["carbs"],
        "dish_weight_g": dish_weight,
        "per_100g": per_100g,
        "per_portion": per_portion,
        "cooking_method": method,
        "cooking": {
            "method": method,
            "label": METHODS[method],
            "drained": bool(request.drained),
            "oil_grams": oil_grams,
            "notes": notes,
        },
        "parsed_ingredients": [{"name": n, "grams": g} for n, g in parsed],
        "details": details,
    }


@app.post("/api/target")
def daily_target(request: TargetRequest):
    """Дневная норма КБЖУ по полу, возрасту, росту, весу и активности."""
    return calculate_target(
        sex=request.sex,
        age=request.age,
        height_cm=float(request.height_cm),
        weight_kg=float(request.weight_kg),
        activity=request.activity,
        goal=request.goal,
    )


@app.get("/api/status")
def status():
    return {"status": "ok", "message": "КБЖУ Агент API работает. См. /docs"}


# Бэкенд отдаёт и сам интерфейс, чтобы не нужно было поднимать второй сервер.
# Отдаём только известные файлы — backend/, .env и остальное недоступны.
@app.get("/", include_in_schema=False)
def frontend_index():
    return FileResponse(WEB_ROOT / "index.html", headers={"Cache-Control": "no-cache"})


@app.get("/icons/{filename}", include_in_schema=False)
def frontend_icon(filename: str):
    if filename not in ICON_ASSETS:
        raise HTTPException(status_code=404, detail="Not found")
    return FileResponse(
        WEB_ROOT / "icons" / filename,
        headers={"Cache-Control": "public, max-age=86400"},
    )


@app.get("/{filename}", include_in_schema=False)
def frontend_asset(filename: str):
    if filename not in FRONTEND_ASSETS:
        raise HTTPException(status_code=404, detail="Not found")
    # no-cache: браузер и промежуточные прокси обязаны перепроверять файл,
    # иначе после деплоя может остаться старая версия CSS/JS.
    return FileResponse(
        WEB_ROOT / filename,
        headers={"Cache-Control": "no-cache"},
    )
