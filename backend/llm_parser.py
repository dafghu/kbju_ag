# llm_parser.py
import os
import json
from pathlib import Path
from openai import BadRequestError, OpenAI
from dotenv import load_dotenv
from schemas import ParsedIngredients

# Путь явный: приложение запускают и из корня проекта, и из backend/.
# На хостинге переменные окружения уже заданы, и load_dotenv их не перезапишет.
load_dotenv(Path(__file__).resolve().parent / ".env")

# Клиент ZvenoAI. API полностью совместим с OpenAI SDK,
# нужно поменять только base_url и api_key.
client = OpenAI(
    api_key=os.getenv("LLM_API_KEY"),
    base_url=os.getenv("LLM_BASE_URL", "https://api.deepseek.com"),
    # Без явного таймаута SDK ждёт до 10 минут и делает 2 ретрая —
    # на бесплатном инстансе это выглядит как «сайт не отвечает».
    timeout=30.0,
    max_retries=1,
)

MODEL_NAME = os.getenv("LLM_MODEL", "deepseek-chat")

# Проверяется один раз за процесс: поддержал ли провайдер response_format
# с JSON-схемой. Для DeepSeek это False, и мы не повторяем заведомо
# неудачный запрос на каждом расчёте.
_structured_output_supported = True

SYSTEM_PROMPT = """Ты — точный парсер ингредиентов для калькулятора КБЖУ.
Твоя единственная задача — извлечь из текста пользователя список продуктов и их массу в граммах.
Правила:
1. Названия продуктов приводи к именительному падежу, единственному числу, на русском.
2. Если указана столовая ложка (ст.л.) — считай 15 г. Чайная ложка (ч.л.) — 5 г. Стакан — 200 г.
3. Если указано "половина", "щепотка", "по вкусу" — дай разумную оценку в граммах (например, половина луковицы ≈ 40 г, щепотка соли ≈ 1 г).
4. Не добавляй продукты, которых нет в тексте. Не считай калории. Только извлечение.
5. Если текст пустой или не содержит продуктов — верни пустой список.
6. Верни ответ СТРОГО в формате JSON, без пояснений и markdown:
{"items": [{"name": "название продукта", "grams": 100}, ...]}
"""

def parse_with_llm(text: str) -> list[tuple[str, float]]:
    """
    Отправляет текст в LLM и возвращает список (название, граммы).
    Сначала пробует строгий structured output. Если провайдер его не
    поддерживает, запоминает это и дальше сразу идёт через JSON-ответ.
    """
    global _structured_output_supported

    if _structured_output_supported:
        try:
            # Попытка №1: строгий structured output.
            response = client.beta.chat.completions.parse(
                model=MODEL_NAME,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": text},
                ],
                response_format=ParsedIngredients,
                temperature=0.0,
            )
            parsed = response.choices[0].message.parsed
            if parsed is not None:
                return [(item.name, item.grams) for item in parsed.items]

        except BadRequestError:
            # Провайдер (например, DeepSeek) не поддерживает response_format
            # с JSON-схемой. Это не ошибка приложения — переключаемся на
            # обычный JSON-ответ и больше не тратим запрос впустую.
            _structured_output_supported = False
            print(
                "[LLM] structured output не поддерживается провайдером — "
                "использую JSON-ответ."
            )
        except Exception as e:
            print(f"[LLM structured output не сработал] {type(e).__name__}: {e}")

    # Попытка №2: обычный текстовый запрос + ручное извлечение JSON.
    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": text},
            ],
            temperature=0.0,
        )
        raw = response.choices[0].message.content or ""
        return _extract_items_from_text(raw)

    except Exception as e:
        print(f"[LLM fallback error] {type(e).__name__}: {e}")
        return []

def _extract_items_from_text(raw: str) -> list[tuple[str, float]]:
    """
    Аккуратно извлекает JSON из текстового ответа модели.
    Модель может обернуть JSON в ```json ... ``` или добавить пояснения.
    """
    raw = raw.strip()

    # Убираем markdown-обёртку, если она есть
    if raw.startswith("```"):
        # удаляем первую строку (```json) и последнюю (```)
        lines = raw.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        raw = "\n".join(lines).strip()

    try:
        data = json.loads(raw)
        items = data.get("items", [])
        result = []
        for item in items:
            name = str(item.get("name", "")).strip()
            grams = float(item.get("grams", 0))
            if name and grams > 0:
                result.append((name, grams))
        return result
    except (json.JSONDecodeError, AttributeError, ValueError, TypeError) as e:
        print(f"[JSON parse error] {e}. Raw ответ: {raw[:300]}")
        return []