# schemas.py
from pydantic import BaseModel, Field
from typing import List

class IngredientItem(BaseModel):
    """Один ингредиент, извлечённый из текста."""
    name: str = Field(
        description="Название продукта на русском, в именительном падеже, единственном числе. Например: 'куриная грудка', 'рис', 'оливковое масло'."
    )
    grams: float = Field(
        description="Масса ингредиента в граммах. Если указана столовая ложка — переведи в граммы (1 ст.л. ≈ 15 г, 1 ч.л. ≈ 5 г). Если указано 'половина' или 'щепотка' — дай разумную оценку."
    )

class ParsedIngredients(BaseModel):
    """Результат парсинга: список ингредиентов."""
    items: List[IngredientItem] = Field(
        description="Список ингредиентов, извлечённых из текста пользователя."
    )