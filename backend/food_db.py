# food_db.py
# Расширенная и уточнённая база данных КБЖУ.
# Все значения приведены на 100 г продукта (если не указано иное).
#
# Правила заполнения:
#   * мясо, рыба, крупы, овощи и фрукты — в сыром виде, если в названии нет пометки
#     "отварной", "запеченный", "жареный" и т.п.;
#   * калорийность — из первоисточников (USDA FoodData Central, таблицы
#     Скурихина/Тутельяна, данные производителей), а не пересчёт 4/9/4,
#     поэтому для продуктов с большим количеством клетчатки (отруби, какао,
#     специи) и для алкоголя она сознательно не равна 4*Б + 9*Ж + 4*У;
#   * углеводы — общие (как на этикетках), а не "усвояемые", поэтому сумма
#     Б+Ж+У может немного превышать 100 г у продуктов с клетчаткой;
#   * названия — в нижнем регистре, единственном числе, в именительном падеже,
#     чтобы работал поиск в main.py (simplified lookup по подстроке);
#   * служебные поля записи (используются моделью в cooking.py):
#       "group"  — кулинарная группа: meat, fish, grain, legume, potato, veg,
#                  fat. Если поля нет — группа "other" (потери не считаются);
#       "cooked" — True для уже готовых продуктов (варёные, жареные, копчёные,
#                  консервированные и т.п.), чтобы не применять готовку дважды.

import re

FOOD_DB = {
    # ==========================================
    # 🍗 Мясо, птица и субпродукты (сырые)
    # ==========================================
    # --- курица ---
    "куриная грудка отварная": {"calories": 165, "protein": 31.0, "fat": 3.6, "carbs": 0.0, "group": "meat", "cooked": True},
    "куриная грудка": {"calories": 113, "protein": 23.6, "fat": 1.9, "carbs": 0.4, "group": "meat"},  # филе без кожи
    "куриная вырезка": {"calories": 110, "protein": 24.0, "fat": 1.5, "carbs": 0.0, "group": "meat"},
    "куриное бедро без кожи": {"calories": 158, "protein": 19.7, "fat": 8.5, "carbs": 0.0, "group": "meat"},
    "куриное бедро": {"calories": 185, "protein": 19.0, "fat": 11.5, "carbs": 0.0, "group": "meat"},  # с кожей
    "куриная ножка": {"calories": 161, "protein": 18.1, "fat": 9.7, "carbs": 0.0, "group": "meat"},
    "куриное крыло": {"calories": 191, "protein": 17.5, "fat": 12.9, "carbs": 0.0, "group": "meat"},
    "курица": {"calories": 215, "protein": 18.6, "fat": 15.1, "carbs": 0.0, "group": "meat"},  # тушка с кожей
    # --- субпродукты птицы ---
    "печень куриная": {"calories": 140, "protein": 19.0, "fat": 6.0, "carbs": 1.0, "group": "meat"},
    "сердце куриное": {"calories": 153, "protein": 15.5, "fat": 9.6, "carbs": 0.8, "group": "meat"},
    "желудки куриные": {"calories": 130, "protein": 20.1, "fat": 5.1, "carbs": 0.0, "group": "meat"},
    # --- индейка ---
    "индейка филе": {"calories": 114, "protein": 23.7, "fat": 1.5, "carbs": 0.0, "group": "meat"},
    "индейка бедро": {"calories": 140, "protein": 18.5, "fat": 7.0, "carbs": 0.0, "group": "meat"},
    "индейка": {"calories": 205, "protein": 22.0, "fat": 12.0, "carbs": 0.0, "group": "meat"},  # тушка с кожей
    # --- говядина и телятина ---
    "говядина вырезка": {"calories": 143, "protein": 20.0, "fat": 6.5, "carbs": 0.0, "group": "meat"},
    "говядина нежирная": {"calories": 170, "protein": 20.0, "fat": 10.0, "carbs": 0.0, "group": "meat"},
    "говядина": {"calories": 187, "protein": 18.9, "fat": 12.4, "carbs": 0.0, "group": "meat"},  # I категория
    "телятина": {"calories": 97, "protein": 19.7, "fat": 2.0, "carbs": 0.0, "group": "meat"},
    # --- свинина ---
    "свиная вырезка": {"calories": 143, "protein": 21.0, "fat": 5.7, "carbs": 0.0, "group": "meat"},
    "свинина нежирная": {"calories": 216, "protein": 18.0, "fat": 16.0, "carbs": 0.0, "group": "meat"},
    "свинина": {"calories": 266, "protein": 16.6, "fat": 21.6, "carbs": 0.0, "group": "meat"},  # мясная
    # --- прочее мясо ---
    "баранина": {"calories": 209, "protein": 15.6, "fat": 16.3, "carbs": 0.0, "group": "meat"},
    "кролик": {"calories": 199, "protein": 20.7, "fat": 12.9, "carbs": 0.0, "group": "meat"},
    "оленина": {"calories": 158, "protein": 21.0, "fat": 7.0, "carbs": 0.0, "group": "meat"},
    "конина": {"calories": 187, "protein": 20.0, "fat": 11.0, "carbs": 0.0, "group": "meat"},
    "утка": {"calories": 405, "protein": 15.8, "fat": 38.0, "carbs": 0.0, "group": "meat"},
    "гусь": {"calories": 364, "protein": 16.1, "fat": 33.3, "carbs": 0.0, "group": "meat"},
    # --- фарш ---
    "фарш говяжий": {"calories": 254, "protein": 17.2, "fat": 20.0, "carbs": 0.0, "group": "meat"},
    "фарш свиной": {"calories": 263, "protein": 16.9, "fat": 21.2, "carbs": 0.0, "group": "meat"},
    "фарш куриный": {"calories": 143, "protein": 17.4, "fat": 8.1, "carbs": 0.0, "group": "meat"},
    "фарш индейки": {"calories": 149, "protein": 18.0, "fat": 8.5, "carbs": 0.0, "group": "meat"},
    "фарш бараний": {"calories": 282, "protein": 16.0, "fat": 23.4, "carbs": 0.0, "group": "meat"},
    # --- субпродукты ---
    "печень говяжья": {"calories": 127, "protein": 17.9, "fat": 3.7, "carbs": 5.3, "group": "meat"},
    "печень свиная": {"calories": 109, "protein": 18.8, "fat": 3.6, "carbs": 0.0, "group": "meat"},
    "печень индейки": {"calories": 129, "protein": 18.0, "fat": 5.5, "carbs": 0.0, "group": "meat"},
    "сердце говяжье": {"calories": 96, "protein": 16.0, "fat": 3.5, "carbs": 0.0, "group": "meat"},
    "язык говяжий": {"calories": 146, "protein": 13.6, "fat": 10.9, "carbs": 0.0, "group": "meat"},
    "почки говяжьи": {"calories": 86, "protein": 13.6, "fat": 2.8, "carbs": 0.0, "group": "meat"},
    "легкое говяжье": {"calories": 92, "protein": 15.0, "fat": 3.0, "carbs": 0.5, "group": "meat"},
    "мозги говяжьи": {"calories": 124, "protein": 10.9, "fat": 8.6, "carbs": 1.0, "group": "meat"},

    # ==========================================
    # 🌭 Колбасы, сосиски, деликатесы (готовые)
    # ==========================================
    "колбаса докторская": {"calories": 257, "protein": 13.7, "fat": 22.8, "carbs": 0.0, "group": "meat", "cooked": True},
    "колбаса вареная": {"calories": 257, "protein": 12.8, "fat": 22.8, "carbs": 1.5, "group": "meat", "cooked": True},
    "колбаса полукопченая": {"calories": 370, "protein": 16.2, "fat": 32.5, "carbs": 1.0, "group": "meat", "cooked": True},
    "колбаса сырокопченая": {"calories": 470, "protein": 24.0, "fat": 42.0, "carbs": 0.5, "group": "meat", "cooked": True},
    "сосиски молочные": {"calories": 266, "protein": 11.0, "fat": 23.9, "carbs": 1.6, "group": "meat", "cooked": True},
    "сардельки": {"calories": 280, "protein": 12.5, "fat": 25.0, "carbs": 1.5, "group": "meat", "cooked": True},
    "ветчина": {"calories": 270, "protein": 22.0, "fat": 20.0, "carbs": 0.5, "group": "meat", "cooked": True},
    "бекон": {"calories": 458, "protein": 11.6, "fat": 45.0, "carbs": 0.0, "group": "meat", "cooked": True},
    "грудинка копченая": {"calories": 632, "protein": 7.6, "fat": 63.0, "carbs": 0.0, "group": "meat", "cooked": True},
    "сало": {"calories": 797, "protein": 2.4, "fat": 86.0, "carbs": 0.0, "group": "fat"},
    "шпик": {"calories": 810, "protein": 1.4, "fat": 89.0, "carbs": 0.0, "group": "fat"},
    "паштет печеночный": {"calories": 300, "protein": 10.0, "fat": 26.0, "carbs": 4.0, "group": "meat", "cooked": True},

    # ==========================================
    # 🐟 Рыба и морепродукты (сырые)
    # ==========================================
    "лосось дикий": {"calories": 142, "protein": 19.8, "fat": 6.3, "carbs": 0.0, "group": "fish"},
    "лосось": {"calories": 208, "protein": 20.0, "fat": 13.0, "carbs": 0.0, "group": "fish"},  # атлантический
    "семга": {"calories": 208, "protein": 20.0, "fat": 13.0, "carbs": 0.0, "group": "fish"},
    "форель": {"calories": 148, "protein": 20.8, "fat": 6.0, "carbs": 0.0, "group": "fish"},
    "кета": {"calories": 138, "protein": 20.0, "fat": 5.6, "carbs": 0.0, "group": "fish"},
    "нерка": {"calories": 157, "protein": 20.0, "fat": 8.0, "carbs": 0.0, "group": "fish"},
    "горбуша": {"calories": 140, "protein": 20.5, "fat": 6.0, "carbs": 0.0, "group": "fish"},
    "тунец": {"calories": 144, "protein": 23.0, "fat": 5.0, "carbs": 0.0, "group": "fish"},
    "скумбрия": {"calories": 191, "protein": 18.0, "fat": 13.2, "carbs": 0.0, "group": "fish"},
    "сардина": {"calories": 208, "protein": 24.6, "fat": 11.5, "carbs": 0.0, "group": "fish"},
    "сельдь соленая": {"calories": 217, "protein": 17.0, "fat": 15.5, "carbs": 0.0, "group": "fish", "cooked": True},
    "сельдь": {"calories": 161, "protein": 17.7, "fat": 10.0, "carbs": 0.0, "group": "fish"},
    "сайра": {"calories": 205, "protein": 18.5, "fat": 14.0, "carbs": 0.0, "group": "fish"},
    "килька": {"calories": 137, "protein": 17.1, "fat": 7.6, "carbs": 0.0, "group": "fish"},
    "мойва": {"calories": 157, "protein": 13.1, "fat": 11.5, "carbs": 0.0, "group": "fish"},
    "треска": {"calories": 82, "protein": 17.8, "fat": 0.7, "carbs": 0.0, "group": "fish"},
    "минтай": {"calories": 72, "protein": 15.9, "fat": 0.9, "carbs": 0.0, "group": "fish"},
    "хек": {"calories": 86, "protein": 16.6, "fat": 2.2, "carbs": 0.0, "group": "fish"},
    "навага": {"calories": 73, "protein": 16.0, "fat": 0.7, "carbs": 0.0, "group": "fish"},
    "судак": {"calories": 84, "protein": 19.2, "fat": 0.7, "carbs": 0.0, "group": "fish"},
    "окунь морской": {"calories": 79, "protein": 17.5, "fat": 0.7, "carbs": 0.0, "group": "fish"},
    "камбала": {"calories": 83, "protein": 16.5, "fat": 1.8, "carbs": 0.0, "group": "fish"},
    "карп": {"calories": 112, "protein": 16.0, "fat": 5.3, "carbs": 0.0, "group": "fish"},
    "тилапия": {"calories": 96, "protein": 20.1, "fat": 1.7, "carbs": 0.0, "group": "fish"},
    "пангасиус": {"calories": 90, "protein": 16.5, "fat": 2.5, "carbs": 0.0, "group": "fish"},
    "дорадо": {"calories": 96, "protein": 19.7, "fat": 1.5, "carbs": 0.0, "group": "fish"},
    "сибас": {"calories": 97, "protein": 19.5, "fat": 2.0, "carbs": 0.0, "group": "fish"},
    "угорь": {"calories": 184, "protein": 18.4, "fat": 11.7, "carbs": 0.0, "group": "fish"},
    "креветки": {"calories": 99, "protein": 24.0, "fat": 0.3, "carbs": 0.0, "group": "fish"},
    "кальмар": {"calories": 92, "protein": 15.6, "fat": 1.4, "carbs": 2.0, "group": "fish"},
    "осьминог": {"calories": 82, "protein": 14.9, "fat": 1.0, "carbs": 2.2, "group": "fish"},
    "мидии": {"calories": 86, "protein": 11.5, "fat": 2.2, "carbs": 3.3, "group": "fish"},
    "устрицы": {"calories": 68, "protein": 7.0, "fat": 2.5, "carbs": 4.0, "group": "fish"},
    "гребешок морской": {"calories": 88, "protein": 17.0, "fat": 1.0, "carbs": 2.0, "group": "fish"},
    "краб": {"calories": 87, "protein": 18.3, "fat": 1.0, "carbs": 0.0, "group": "fish", "cooked": True},  # мясо краба
    # --- икра и рыбные консервы ---
    "икра красная": {"calories": 250, "protein": 32.0, "fat": 15.0, "carbs": 0.0, "group": "fish", "cooked": True},
    "икра черная": {"calories": 235, "protein": 26.5, "fat": 14.0, "carbs": 0.0, "group": "fish", "cooked": True},
    "икра минтая": {"calories": 131, "protein": 28.4, "fat": 1.9, "carbs": 0.0, "group": "fish", "cooked": True},
    "шпроты в масле": {"calories": 363, "protein": 17.5, "fat": 32.4, "carbs": 0.0, "group": "fish", "cooked": True},
    "сайра в масле": {"calories": 262, "protein": 17.0, "fat": 20.0, "carbs": 0.0, "group": "fish", "cooked": True},
    "тунец в масле": {"calories": 198, "protein": 22.0, "fat": 11.5, "carbs": 0.0, "group": "fish", "cooked": True},
    "тунец в собственном соку": {"calories": 96, "protein": 22.0, "fat": 1.0, "carbs": 0.0, "group": "fish", "cooked": True},

    # ==========================================
    # 🍚 Крупы, мука и макаронные изделия (СУХИЕ)
    # ==========================================
    "рис басмати": {"calories": 349, "protein": 8.0, "fat": 0.5, "carbs": 77.5, "group": "grain"},
    "рис бурый": {"calories": 337, "protein": 7.4, "fat": 2.9, "carbs": 72.2, "group": "grain"},
    "рис дикий": {"calories": 357, "protein": 14.7, "fat": 1.1, "carbs": 68.0, "group": "grain"},
    "рис": {"calories": 344, "protein": 6.7, "fat": 0.7, "carbs": 78.9, "group": "grain"},  # белый, сухой
    "гречка": {"calories": 329, "protein": 12.6, "fat": 2.6, "carbs": 68.0, "group": "grain"},  # ядрица, сухая
    "овсянка": {"calories": 345, "protein": 11.9, "fat": 5.8, "carbs": 65.4, "group": "grain"},  # геркулес
    "овсяные хлопья": {"calories": 345, "protein": 11.9, "fat": 5.8, "carbs": 65.4, "group": "grain"},
    "пшено": {"calories": 348, "protein": 11.5, "fat": 3.3, "carbs": 69.3, "group": "grain"},
    "перловка": {"calories": 324, "protein": 9.3, "fat": 1.1, "carbs": 73.7, "group": "grain"},
    "ячневая крупа": {"calories": 322, "protein": 10.4, "fat": 1.3, "carbs": 71.7, "group": "grain"},
    "булгур": {"calories": 342, "protein": 12.3, "fat": 1.3, "carbs": 75.0, "group": "grain"},
    "кускус": {"calories": 376, "protein": 12.8, "fat": 0.6, "carbs": 77.4, "group": "grain"},
    "кукурузная крупа": {"calories": 325, "protein": 8.3, "fat": 1.2, "carbs": 71.0, "group": "grain"},
    "манная крупа": {"calories": 333, "protein": 10.3, "fat": 1.0, "carbs": 70.6, "group": "grain"},
    "киноа": {"calories": 368, "protein": 14.1, "fat": 6.1, "carbs": 57.2, "group": "grain"},
    "полба": {"calories": 338, "protein": 14.6, "fat": 2.4, "carbs": 70.0, "group": "grain"},
    "макароны из твердых сортов": {"calories": 350, "protein": 12.5, "fat": 1.5, "carbs": 70.0, "group": "grain"},
    "макароны": {"calories": 356, "protein": 10.9, "fat": 0.6, "carbs": 74.0, "group": "grain"},
    "вермишель": {"calories": 350, "protein": 10.5, "fat": 1.0, "carbs": 72.0, "group": "grain"},
    "лапша рисовая": {"calories": 359, "protein": 6.0, "fat": 0.6, "carbs": 82.0, "group": "grain"},
    "лапша гречневая": {"calories": 350, "protein": 12.0, "fat": 1.5, "carbs": 71.0, "group": "grain"},
    "мука пшеничная": {"calories": 364, "protein": 10.3, "fat": 1.1, "carbs": 76.3, "group": "grain"},
    "мука ржаная": {"calories": 350, "protein": 9.0, "fat": 1.0, "carbs": 75.0, "group": "grain"},
    "мука кукурузная": {"calories": 331, "protein": 6.7, "fat": 2.9, "carbs": 71.0, "group": "grain"},
    "мука овсяная": {"calories": 369, "protein": 13.0, "fat": 6.5, "carbs": 66.0, "group": "grain"},
    "панировочные сухари": {"calories": 395, "protein": 11.0, "fat": 5.0, "carbs": 72.0, "group": "grain", "cooked": True},
    "отруби пшеничные": {"calories": 216, "protein": 15.6, "fat": 3.8, "carbs": 64.5, "group": "grain"},  # много клетчатки
    "отруби овсяные": {"calories": 246, "protein": 17.3, "fat": 7.0, "carbs": 66.2, "group": "grain"},  # много клетчатки

    # ==========================================
    # 🍚 Крупы и макароны (ВАРЁНЫЕ)
    # ==========================================
    "рис бурый отварной": {"calories": 123, "protein": 2.7, "fat": 1.0, "carbs": 25.6, "group": "grain", "cooked": True},
    "рис отварной": {"calories": 130, "protein": 2.7, "fat": 0.3, "carbs": 28.2, "group": "grain", "cooked": True},
    "гречка отварная": {"calories": 110, "protein": 4.2, "fat": 1.1, "carbs": 21.0, "group": "grain", "cooked": True},
    "овсяная каша на воде": {"calories": 88, "protein": 3.0, "fat": 1.7, "carbs": 15.0, "group": "grain", "cooked": True},
    "овсянка на молоке": {"calories": 105, "protein": 3.2, "fat": 3.2, "carbs": 15.0, "group": "grain", "cooked": True},
    "пшено отварное": {"calories": 135, "protein": 4.5, "fat": 0.8, "carbs": 26.0, "group": "grain", "cooked": True},
    "перловка отварная": {"calories": 123, "protein": 3.1, "fat": 0.4, "carbs": 25.7, "group": "grain", "cooked": True},
    "булгур отварной": {"calories": 112, "protein": 3.1, "fat": 0.2, "carbs": 23.0, "group": "grain", "cooked": True},
    "кускус отварной": {"calories": 112, "protein": 3.8, "fat": 0.2, "carbs": 23.0, "group": "grain", "cooked": True},
    "киноа отварная": {"calories": 120, "protein": 4.4, "fat": 1.9, "carbs": 21.3, "group": "grain", "cooked": True},
    "манная каша на воде": {"calories": 80, "protein": 2.5, "fat": 0.3, "carbs": 16.5, "group": "grain", "cooked": True},
    "кукурузная каша на воде": {"calories": 91, "protein": 2.5, "fat": 0.5, "carbs": 19.5, "group": "grain", "cooked": True},
    "макароны отварные": {"calories": 131, "protein": 5.0, "fat": 1.0, "carbs": 25.0, "group": "grain", "cooked": True},
    "лапша рисовая отварная": {"calories": 108, "protein": 1.8, "fat": 0.2, "carbs": 24.9, "group": "grain", "cooked": True},

    # ==========================================
    # 🫘 Бобовые и соевые продукты
    # ==========================================
    "фасоль красная": {"calories": 298, "protein": 21.0, "fat": 2.0, "carbs": 47.0, "group": "legume"},  # сухая
    "фасоль белая": {"calories": 300, "protein": 22.0, "fat": 1.6, "carbs": 46.0, "group": "legume"},  # сухая
    "фасоль стручковая": {"calories": 31, "protein": 1.8, "fat": 0.2, "carbs": 7.0, "group": "legume"},
    "чечевица": {"calories": 295, "protein": 24.0, "fat": 1.5, "carbs": 46.3, "group": "legume"},  # сухая
    "горох": {"calories": 298, "protein": 20.5, "fat": 2.0, "carbs": 49.5, "group": "legume"},  # сухой
    "нут": {"calories": 364, "protein": 19.0, "fat": 6.0, "carbs": 61.0, "group": "legume"},  # сухой
    "соя": {"calories": 446, "protein": 36.5, "fat": 19.9, "carbs": 30.2, "group": "legume"},  # сухая
    "маш": {"calories": 341, "protein": 23.9, "fat": 1.2, "carbs": 62.0, "group": "legume"},  # сухой
    "чечевица отварная": {"calories": 116, "protein": 9.0, "fat": 0.4, "carbs": 20.0, "group": "legume", "cooked": True},
    "фасоль отварная": {"calories": 127, "protein": 8.7, "fat": 0.5, "carbs": 22.8, "group": "legume", "cooked": True},
    "нут отварной": {"calories": 164, "protein": 8.9, "fat": 2.6, "carbs": 27.4, "group": "legume", "cooked": True},
    "горох отварной": {"calories": 118, "protein": 8.3, "fat": 0.4, "carbs": 21.0, "group": "legume", "cooked": True},
    "горошек зеленый": {"calories": 81, "protein": 5.4, "fat": 0.4, "carbs": 14.5, "group": "legume"},
    "горошек зеленый консервированный": {"calories": 55, "protein": 3.6, "fat": 0.2, "carbs": 8.0, "group": "legume", "cooked": True},
    "горошек консервированный": {"calories": 55, "protein": 3.6, "fat": 0.2, "carbs": 8.0, "group": "legume", "cooked": True},
    "кукуруза консервированная": {"calories": 87, "protein": 3.3, "fat": 1.2, "carbs": 15.0, "group": "legume", "cooked": True},
    "фасоль консервированная": {"calories": 90, "protein": 5.0, "fat": 0.5, "carbs": 13.0, "group": "legume", "cooked": True},
    "эдамаме": {"calories": 121, "protein": 11.9, "fat": 5.2, "carbs": 8.9, "group": "legume"},
    "тофу": {"calories": 76, "protein": 8.0, "fat": 4.8, "carbs": 1.9, "group": "legume", "cooked": True},
    "темпе": {"calories": 192, "protein": 20.3, "fat": 10.8, "carbs": 7.6, "group": "legume", "cooked": True},
    "сейтан": {"calories": 141, "protein": 25.0, "fat": 1.5, "carbs": 10.0, "group": "legume", "cooked": True},

    # ==========================================
    # 🥔 Овощи, зелень и грибы
    # ==========================================
    # --- картофель и корнеплоды ---
    "картофель фри": {"calories": 312, "protein": 3.4, "fat": 15.0, "carbs": 41.0, "group": "potato", "cooked": True},
    "картофель по-деревенски": {"calories": 250, "protein": 3.4, "fat": 12.0, "carbs": 32.0, "group": "potato", "cooked": True},
    "картофельное пюре": {"calories": 90, "protein": 2.0, "fat": 2.5, "carbs": 15.0, "group": "potato", "cooked": True},
    "картофель печеный": {"calories": 93, "protein": 2.5, "fat": 0.1, "carbs": 21.0, "group": "potato", "cooked": True},
    "картофель отварной": {"calories": 82, "protein": 2.0, "fat": 0.1, "carbs": 17.0, "group": "potato", "cooked": True},
    "картофель молодой": {"calories": 61, "protein": 2.4, "fat": 0.1, "carbs": 12.4, "group": "potato"},
    "картофель": {"calories": 77, "protein": 2.0, "fat": 0.1, "carbs": 17.0, "group": "potato"},
    "картошка": {"calories": 77, "protein": 2.0, "fat": 0.1, "carbs": 17.0, "group": "potato"},
    "батат": {"calories": 86, "protein": 1.6, "fat": 0.1, "carbs": 20.1, "group": "potato"},
    "морковь отварная": {"calories": 35, "protein": 0.8, "fat": 0.3, "carbs": 7.0, "group": "veg", "cooked": True},
    "морковь": {"calories": 33, "protein": 1.3, "fat": 0.1, "carbs": 7.0, "group": "veg"},
    "свекла отварная": {"calories": 44, "protein": 1.8, "fat": 0.1, "carbs": 9.6, "group": "veg", "cooked": True},
    "свекла": {"calories": 43, "protein": 1.5, "fat": 0.1, "carbs": 8.8, "group": "veg"},
    "редис": {"calories": 16, "protein": 0.6, "fat": 0.1, "carbs": 3.4, "group": "veg"},
    "редька": {"calories": 36, "protein": 1.9, "fat": 0.2, "carbs": 6.7, "group": "veg"},
    "репа": {"calories": 32, "protein": 1.1, "fat": 0.1, "carbs": 6.2, "group": "veg"},
    "дайкон": {"calories": 18, "protein": 0.6, "fat": 0.1, "carbs": 4.1, "group": "veg"},
    "сельдерей корень": {"calories": 42, "protein": 1.5, "fat": 0.3, "carbs": 9.2, "group": "veg"},
    "топинамбур": {"calories": 73, "protein": 2.1, "fat": 0.1, "carbs": 17.4, "group": "potato"},
    # --- лук и чеснок ---
    "лук зеленый": {"calories": 19, "protein": 1.3, "fat": 0.1, "carbs": 3.2, "group": "veg"},
    "лук порей": {"calories": 61, "protein": 1.5, "fat": 0.3, "carbs": 14.2, "group": "veg"},
    "лук красный": {"calories": 40, "protein": 1.1, "fat": 0.1, "carbs": 9.3, "group": "veg"},
    "лук": {"calories": 41, "protein": 1.4, "fat": 0.2, "carbs": 8.2, "group": "veg"},
    "чеснок": {"calories": 149, "protein": 6.4, "fat": 0.5, "carbs": 33.1, "group": "veg"},
    # --- томаты и огурцы ---
    "помидор черри": {"calories": 18, "protein": 0.8, "fat": 0.2, "carbs": 3.5, "group": "veg"},
    "томаты вяленые": {"calories": 258, "protein": 14.0, "fat": 3.0, "carbs": 43.5, "group": "veg", "cooked": True},
    "помидор": {"calories": 20, "protein": 1.1, "fat": 0.2, "carbs": 3.7, "group": "veg"},
    "огурец соленый": {"calories": 13, "protein": 0.8, "fat": 0.1, "carbs": 1.6, "group": "veg", "cooked": True},
    "огурец": {"calories": 15, "protein": 0.7, "fat": 0.1, "carbs": 3.1, "group": "veg"},
    # --- капуста ---
    "капуста белокочанная": {"calories": 28, "protein": 1.8, "fat": 0.1, "carbs": 4.7, "group": "veg"},  # базовая
    "капуста брюссельская": {"calories": 43, "protein": 3.4, "fat": 0.3, "carbs": 9.0, "group": "veg"},
    "капуста пекинская": {"calories": 16, "protein": 1.2, "fat": 0.2, "carbs": 2.0, "group": "veg"},
    "капуста квашеная": {"calories": 23, "protein": 1.8, "fat": 0.1, "carbs": 3.0, "group": "veg", "cooked": True},
    "капуста краснокочанная": {"calories": 31, "protein": 0.8, "fat": 0.2, "carbs": 7.4, "group": "veg"},
    "капуста цветная": {"calories": 30, "protein": 2.5, "fat": 0.3, "carbs": 4.2, "group": "veg"},
    "брокколи": {"calories": 34, "protein": 2.8, "fat": 0.4, "carbs": 6.6, "group": "veg"},
    # --- прочие овощи ---
    "кабачки": {"calories": 24, "protein": 1.2, "fat": 0.3, "carbs": 4.6, "group": "veg"},
    "кабачок": {"calories": 24, "protein": 1.2, "fat": 0.3, "carbs": 4.6, "group": "veg"},
    "баклажаны": {"calories": 25, "protein": 1.0, "fat": 0.2, "carbs": 5.9, "group": "veg"},
    "баклажан": {"calories": 25, "protein": 1.0, "fat": 0.2, "carbs": 5.9, "group": "veg"},
    "перец болгарский": {"calories": 31, "protein": 1.0, "fat": 0.3, "carbs": 6.0, "group": "veg"},
    "перец чили": {"calories": 40, "protein": 1.9, "fat": 0.4, "carbs": 8.8, "group": "veg"},
    "тыква": {"calories": 26, "protein": 1.0, "fat": 0.1, "carbs": 6.5, "group": "veg"},
    "спаржа": {"calories": 20, "protein": 2.2, "fat": 0.1, "carbs": 3.9, "group": "veg"},
    "артишок": {"calories": 47, "protein": 3.3, "fat": 0.2, "carbs": 10.5, "group": "veg"},
    "кукуруза": {"calories": 86, "protein": 3.2, "fat": 1.2, "carbs": 17.0, "group": "veg"},
    "авокадо": {"calories": 160, "protein": 2.0, "fat": 14.7, "carbs": 8.5},
    "оливки зеленые": {"calories": 145, "protein": 1.0, "fat": 15.3, "carbs": 3.8},
    "маслины": {"calories": 168, "protein": 1.0, "fat": 16.0, "carbs": 6.0},
    "каперсы": {"calories": 23, "protein": 2.4, "fat": 0.9, "carbs": 4.9, "group": "veg"},
    "имбирь": {"calories": 80, "protein": 1.8, "fat": 0.8, "carbs": 15.8, "group": "veg"},
    "хрен корень": {"calories": 48, "protein": 1.5, "fat": 0.7, "carbs": 11.3, "group": "veg"},
    "морская капуста": {"calories": 25, "protein": 0.9, "fat": 0.2, "carbs": 3.0, "group": "veg"},
    # --- зелень ---
    "сельдерей стебель": {"calories": 16, "protein": 0.7, "fat": 0.2, "carbs": 3.0, "group": "veg"},
    "петрушка": {"calories": 36, "protein": 3.7, "fat": 0.4, "carbs": 7.6, "group": "veg"},
    "укроп": {"calories": 43, "protein": 3.5, "fat": 1.1, "carbs": 7.0, "group": "veg"},
    "кинза": {"calories": 23, "protein": 2.1, "fat": 0.5, "carbs": 3.7, "group": "veg"},
    "базилик": {"calories": 23, "protein": 3.2, "fat": 0.6, "carbs": 2.7, "group": "veg"},
    "шпинат": {"calories": 23, "protein": 2.9, "fat": 0.4, "carbs": 3.6, "group": "veg"},
    "руккола": {"calories": 25, "protein": 2.6, "fat": 0.7, "carbs": 3.7, "group": "veg"},
    "салат листовой": {"calories": 15, "protein": 1.4, "fat": 0.2, "carbs": 2.9, "group": "veg"},
    "салат айсберг": {"calories": 14, "protein": 0.9, "fat": 0.1, "carbs": 3.0, "group": "veg"},
    # --- грибы ---
    "белые грибы сушеные": {"calories": 286, "protein": 30.3, "fat": 4.8, "carbs": 28.0, "group": "veg", "cooked": True},
    "белые грибы": {"calories": 34, "protein": 3.7, "fat": 1.7, "carbs": 1.1, "group": "veg"},
    "шампиньоны": {"calories": 27, "protein": 4.3, "fat": 1.0, "carbs": 0.1, "group": "veg"},
    "вешенки": {"calories": 33, "protein": 3.3, "fat": 0.4, "carbs": 6.1, "group": "veg"},
    "лисички": {"calories": 19, "protein": 1.5, "fat": 0.5, "carbs": 3.0, "group": "veg"},
    "опята": {"calories": 22, "protein": 2.2, "fat": 1.2, "carbs": 1.1, "group": "veg"},

    # ==========================================
    # 🍎 Фрукты, ягоды и сухофрукты
    # ==========================================
    "яблоко зеленое": {"calories": 47, "protein": 0.4, "fat": 0.2, "carbs": 11.8},
    "яблоко": {"calories": 52, "protein": 0.3, "fat": 0.2, "carbs": 13.8},
    "груша": {"calories": 57, "protein": 0.4, "fat": 0.1, "carbs": 15.2},
    "банан": {"calories": 89, "protein": 1.1, "fat": 0.3, "carbs": 22.8},
    "апельсин": {"calories": 47, "protein": 0.9, "fat": 0.1, "carbs": 11.8},
    "мандарин": {"calories": 53, "protein": 0.8, "fat": 0.3, "carbs": 13.3},
    "грейпфрут": {"calories": 42, "protein": 0.8, "fat": 0.1, "carbs": 10.7},
    "помело": {"calories": 38, "protein": 0.8, "fat": 0.1, "carbs": 9.6},
    "лимон": {"calories": 29, "protein": 1.1, "fat": 0.3, "carbs": 6.5},
    "лайм": {"calories": 30, "protein": 0.7, "fat": 0.2, "carbs": 8.0},
    "виноград": {"calories": 69, "protein": 0.7, "fat": 0.2, "carbs": 18.1},
    "клубника": {"calories": 32, "protein": 0.7, "fat": 0.3, "carbs": 7.7},
    "малина": {"calories": 52, "protein": 1.2, "fat": 0.7, "carbs": 11.9},
    "ежевика": {"calories": 43, "protein": 1.4, "fat": 0.5, "carbs": 9.6},
    "черника": {"calories": 57, "protein": 0.7, "fat": 0.3, "carbs": 14.5},
    "голубика": {"calories": 57, "protein": 0.7, "fat": 0.3, "carbs": 14.5},
    "смородина черная": {"calories": 63, "protein": 1.4, "fat": 0.4, "carbs": 15.4},
    "смородина красная": {"calories": 56, "protein": 1.4, "fat": 0.2, "carbs": 13.8},
    "крыжовник": {"calories": 44, "protein": 0.9, "fat": 0.2, "carbs": 10.5},
    "брусника": {"calories": 46, "protein": 0.7, "fat": 0.5, "carbs": 10.4},
    "клюква": {"calories": 46, "protein": 0.4, "fat": 0.1, "carbs": 12.2},
    "облепиха": {"calories": 82, "protein": 1.2, "fat": 5.4, "carbs": 5.7},
    "шиповник": {"calories": 109, "protein": 1.6, "fat": 0.7, "carbs": 24.0},
    "вишня": {"calories": 50, "protein": 1.0, "fat": 0.3, "carbs": 12.2},
    "черешня": {"calories": 63, "protein": 1.1, "fat": 0.2, "carbs": 16.0},
    "слива": {"calories": 46, "protein": 0.7, "fat": 0.3, "carbs": 11.4},
    "алыча": {"calories": 27, "protein": 0.2, "fat": 0.1, "carbs": 6.4},
    "персик": {"calories": 39, "protein": 0.9, "fat": 0.3, "carbs": 9.5},
    "нектарин": {"calories": 44, "protein": 1.1, "fat": 0.3, "carbs": 10.6},
    "абрикос": {"calories": 48, "protein": 1.4, "fat": 0.4, "carbs": 11.1},
    "арбуз": {"calories": 30, "protein": 0.6, "fat": 0.2, "carbs": 7.6},
    "дыня": {"calories": 34, "protein": 0.8, "fat": 0.2, "carbs": 8.2},
    "ананас": {"calories": 50, "protein": 0.5, "fat": 0.1, "carbs": 13.1},
    "киви": {"calories": 61, "protein": 1.1, "fat": 0.5, "carbs": 14.7},
    "манго": {"calories": 60, "protein": 0.8, "fat": 0.4, "carbs": 15.0},
    "папайя": {"calories": 43, "protein": 0.5, "fat": 0.3, "carbs": 10.8},
    "гранат": {"calories": 83, "protein": 1.7, "fat": 1.2, "carbs": 18.7},
    "хурма": {"calories": 70, "protein": 0.6, "fat": 0.2, "carbs": 18.6},
    "инжир": {"calories": 74, "protein": 0.8, "fat": 0.3, "carbs": 19.2},
    "фейхоа": {"calories": 49, "protein": 1.2, "fat": 0.8, "carbs": 10.6},
    # --- сухофрукты ---
    "изюм": {"calories": 299, "protein": 3.1, "fat": 0.5, "carbs": 79.2},
    "курага": {"calories": 241, "protein": 3.4, "fat": 0.5, "carbs": 62.6},
    "урюк": {"calories": 213, "protein": 5.0, "fat": 0.4, "carbs": 53.0},
    "чернослив": {"calories": 240, "protein": 2.2, "fat": 0.7, "carbs": 63.9},
    "финики": {"calories": 282, "protein": 2.5, "fat": 0.4, "carbs": 75.0},
    "инжир сушеный": {"calories": 249, "protein": 3.3, "fat": 0.9, "carbs": 63.9},
    "банан сушеный": {"calories": 346, "protein": 3.9, "fat": 1.5, "carbs": 88.3},
    "яблоко сушеное": {"calories": 238, "protein": 1.0, "fat": 0.3, "carbs": 64.0},
    "клюква сушеная": {"calories": 308, "protein": 0.1, "fat": 0.5, "carbs": 82.4},

    # ==========================================
    # 🥛 Молочные продукты, сыры и яйца
    # ==========================================
    "молоко топленое": {"calories": 67, "protein": 2.9, "fat": 4.0, "carbs": 4.7},
    "молоко козье": {"calories": 68, "protein": 3.6, "fat": 4.1, "carbs": 4.5},
    "молоко": {"calories": 60, "protein": 3.0, "fat": 3.2, "carbs": 4.7},  # 3.2%
    "молоко 2.5%": {"calories": 52, "protein": 2.9, "fat": 2.5, "carbs": 4.7},
    "молоко 1%": {"calories": 42, "protein": 3.3, "fat": 1.0, "carbs": 4.8},
    "молоко обезжиренное": {"calories": 34, "protein": 3.0, "fat": 0.1, "carbs": 4.9},
    "молоко соевое": {"calories": 33, "protein": 3.3, "fat": 1.8, "carbs": 1.2},
    "молоко миндальное": {"calories": 17, "protein": 0.6, "fat": 1.1, "carbs": 0.6},
    "кефир": {"calories": 56, "protein": 2.8, "fat": 3.2, "carbs": 4.0},  # 3.2%
    "кефир 1%": {"calories": 40, "protein": 3.0, "fat": 1.0, "carbs": 4.0},
    "кефир обезжиренный": {"calories": 30, "protein": 3.0, "fat": 0.1, "carbs": 4.0},
    "ряженка": {"calories": 67, "protein": 2.9, "fat": 4.0, "carbs": 4.2},
    "простокваша": {"calories": 55, "protein": 2.8, "fat": 2.5, "carbs": 5.0},
    "айран": {"calories": 24, "protein": 1.5, "fat": 1.0, "carbs": 1.5},
    "тан": {"calories": 24, "protein": 1.3, "fat": 0.8, "carbs": 2.0},
    "кумыс": {"calories": 50, "protein": 2.1, "fat": 1.9, "carbs": 5.0},
    "йогурт натуральный": {"calories": 66, "protein": 3.5, "fat": 3.2, "carbs": 4.5},
    "йогурт греческий 2%": {"calories": 73, "protein": 9.0, "fat": 2.0, "carbs": 4.0},
    "йогурт греческий 10%": {"calories": 133, "protein": 8.0, "fat": 10.0, "carbs": 4.0},
    "йогурт обезжиренный": {"calories": 51, "protein": 4.3, "fat": 0.1, "carbs": 7.0},
    "йогурт с наполнителем": {"calories": 105, "protein": 3.2, "fat": 2.5, "carbs": 17.0},
    "сметана 10%": {"calories": 115, "protein": 3.0, "fat": 10.0, "carbs": 2.9},
    "сметана 15%": {"calories": 162, "protein": 2.6, "fat": 15.0, "carbs": 3.2},
    "сметана 20%": {"calories": 206, "protein": 2.8, "fat": 20.0, "carbs": 3.2},
    "сметана": {"calories": 293, "protein": 2.6, "fat": 30.0, "carbs": 2.8},  # 30%
    "творог 18%": {"calories": 236, "protein": 14.0, "fat": 18.0, "carbs": 2.8},
    "творог": {"calories": 159, "protein": 16.7, "fat": 9.0, "carbs": 2.0},  # 9%
    "творог 5%": {"calories": 122, "protein": 17.0, "fat": 5.0, "carbs": 1.8},
    "творог обезжиренный": {"calories": 86, "protein": 18.0, "fat": 0.6, "carbs": 1.5},
    "творог зерненый": {"calories": 105, "protein": 12.0, "fat": 5.0, "carbs": 2.0},
    "творожный сыр": {"calories": 250, "protein": 6.0, "fat": 24.0, "carbs": 3.0},
    "сыр": {"calories": 364, "protein": 23.4, "fat": 29.5, "carbs": 0.0},  # среднее по твёрдым сортам
    "сыр российский": {"calories": 364, "protein": 23.4, "fat": 29.5, "carbs": 0.0},
    "сыр голландский": {"calories": 352, "protein": 26.3, "fat": 26.6, "carbs": 0.0},
    "сыр чеддер": {"calories": 403, "protein": 24.9, "fat": 33.1, "carbs": 1.3},
    "сыр моцарелла": {"calories": 299, "protein": 22.2, "fat": 22.4, "carbs": 2.4},
    "сыр пармезан": {"calories": 431, "protein": 38.5, "fat": 29.0, "carbs": 3.2},
    "сыр фета": {"calories": 264, "protein": 14.2, "fat": 21.3, "carbs": 4.1},
    "сыр бри": {"calories": 334, "protein": 20.8, "fat": 27.7, "carbs": 0.5},
    "сыр камамбер": {"calories": 300, "protein": 19.8, "fat": 24.3, "carbs": 0.5},
    "брынза": {"calories": 260, "protein": 17.0, "fat": 20.0, "carbs": 0.0},
    "сулугуни": {"calories": 290, "protein": 20.0, "fat": 22.0, "carbs": 1.0},
    "адыгейский сыр": {"calories": 264, "protein": 18.5, "fat": 19.0, "carbs": 1.5},
    "плавленый сыр": {"calories": 275, "protein": 16.0, "fat": 21.0, "carbs": 3.0},
    "сливки 10%": {"calories": 118, "protein": 3.0, "fat": 10.0, "carbs": 4.0},
    "сливки 20%": {"calories": 205, "protein": 2.8, "fat": 20.0, "carbs": 3.7},
    "сливки 35%": {"calories": 335, "protein": 2.2, "fat": 35.0, "carbs": 3.0},
    "сгущенное молоко": {"calories": 321, "protein": 7.2, "fat": 8.5, "carbs": 56.0},
    "сгущенка": {"calories": 321, "protein": 7.2, "fat": 8.5, "carbs": 56.0},
    # --- яйца ---
    "яйцо вареное": {"calories": 155, "protein": 12.6, "fat": 10.6, "carbs": 0.6},
    "яйцо": {"calories": 143, "protein": 12.6, "fat": 9.5, "carbs": 0.7},  # 1 шт ~ 50 г
    "яичный белок": {"calories": 52, "protein": 10.9, "fat": 0.2, "carbs": 0.7},
    "яичный желток": {"calories": 322, "protein": 15.9, "fat": 26.5, "carbs": 3.6},
    "яйцо перепелиное": {"calories": 168, "protein": 13.1, "fat": 11.1, "carbs": 0.6},

    # ==========================================
    # 🧈 Масла, жиры, соусы и приправы
    # ==========================================
    "оливковое масло": {"calories": 884, "protein": 0.0, "fat": 100.0, "carbs": 0.0, "group": "fat"},
    "подсолнечное масло": {"calories": 884, "protein": 0.0, "fat": 100.0, "carbs": 0.0, "group": "fat"},
    "кунжутное масло": {"calories": 884, "protein": 0.0, "fat": 100.0, "carbs": 0.0, "group": "fat"},
    "льняное масло": {"calories": 884, "protein": 0.0, "fat": 100.0, "carbs": 0.0, "group": "fat"},
    "растительное масло": {"calories": 884, "protein": 0.0, "fat": 100.0, "carbs": 0.0, "group": "fat"},
    "кокосовое масло": {"calories": 892, "protein": 0.0, "fat": 99.1, "carbs": 0.0, "group": "fat"},
    "сливочное масло": {"calories": 748, "protein": 0.5, "fat": 82.5, "carbs": 0.8, "group": "fat"},  # 82.5%
    "топленое масло": {"calories": 892, "protein": 0.3, "fat": 99.0, "carbs": 0.0, "group": "fat"},
    "маргарин": {"calories": 717, "protein": 0.2, "fat": 81.0, "carbs": 0.4, "group": "fat"},
    "майонез": {"calories": 627, "protein": 2.4, "fat": 67.0, "carbs": 3.9, "group": "fat"},
    "майонез легкий": {"calories": 260, "protein": 0.7, "fat": 25.0, "carbs": 7.0, "group": "fat"},
    "кетчуп": {"calories": 101, "protein": 1.2, "fat": 0.1, "carbs": 23.5},
    "томатная паста": {"calories": 82, "protein": 4.5, "fat": 0.5, "carbs": 13.9},
    "горчица": {"calories": 66, "protein": 4.4, "fat": 3.3, "carbs": 5.3},
    "соевый соус": {"calories": 53, "protein": 8.0, "fat": 0.1, "carbs": 4.9},
    "песто": {"calories": 450, "protein": 5.0, "fat": 46.0, "carbs": 6.0},
    "уксус": {"calories": 0, "protein": 0.0, "fat": 0.0, "carbs": 0.0},

    # ==========================================
    # 🍞 Хлеб, выпечка и сладости
    # ==========================================
    "хлеб бородинский": {"calories": 208, "protein": 6.8, "fat": 1.3, "carbs": 40.0},
    "хлеб ржаной": {"calories": 190, "protein": 6.5, "fat": 1.0, "carbs": 40.1},
    "хлеб цельнозерновой": {"calories": 247, "protein": 13.0, "fat": 3.4, "carbs": 41.0},
    "хлеб с отрубями": {"calories": 248, "protein": 8.0, "fat": 2.5, "carbs": 45.0},
    "хлеб белый": {"calories": 236, "protein": 7.9, "fat": 1.0, "carbs": 51.9},
    "батон нарезной": {"calories": 262, "protein": 7.5, "fat": 2.9, "carbs": 51.4},
    "лаваш": {"calories": 275, "protein": 7.9, "fat": 0.6, "carbs": 57.5},
    "багет": {"calories": 274, "protein": 9.0, "fat": 1.5, "carbs": 56.0},
    "булочка для бургера": {"calories": 278, "protein": 9.5, "fat": 5.0, "carbs": 50.0},
    "круассан": {"calories": 406, "protein": 8.2, "fat": 21.0, "carbs": 45.0},
    "печенье овсяное": {"calories": 437, "protein": 6.5, "fat": 17.5, "carbs": 65.0},
    "печенье песочное": {"calories": 480, "protein": 5.5, "fat": 22.0, "carbs": 65.0},
    "крекер": {"calories": 417, "protein": 9.0, "fat": 10.0, "carbs": 72.0},
    "вафли": {"calories": 500, "protein": 5.0, "fat": 25.0, "carbs": 65.0},
    "пряники": {"calories": 350, "protein": 4.8, "fat": 2.8, "carbs": 75.0},
    "торт бисквитный": {"calories": 350, "protein": 5.0, "fat": 15.0, "carbs": 48.0},
    "эклер": {"calories": 300, "protein": 5.0, "fat": 20.0, "carbs": 24.0},
    "шоколад молочный": {"calories": 535, "protein": 7.6, "fat": 29.7, "carbs": 59.4},
    "шоколад темный": {"calories": 598, "protein": 7.8, "fat": 42.6, "carbs": 45.9},  # 70%
    "шоколад белый": {"calories": 539, "protein": 6.0, "fat": 32.1, "carbs": 59.2},
    "какао-порошок": {"calories": 228, "protein": 19.6, "fat": 13.7, "carbs": 57.9},  # много клетчатки
    "сахар": {"calories": 399, "protein": 0.0, "fat": 0.0, "carbs": 99.8},
    "мед": {"calories": 304, "protein": 0.3, "fat": 0.0, "carbs": 82.4},
    "варенье": {"calories": 250, "protein": 0.4, "fat": 0.1, "carbs": 62.0},
    "джем": {"calories": 240, "protein": 0.4, "fat": 0.1, "carbs": 59.0},
    "зефир": {"calories": 326, "protein": 0.8, "fat": 0.1, "carbs": 79.4},
    "пастила": {"calories": 324, "protein": 0.5, "fat": 0.0, "carbs": 80.0},
    "мармелад": {"calories": 293, "protein": 0.4, "fat": 0.1, "carbs": 76.0},
    "халва": {"calories": 516, "protein": 12.7, "fat": 29.9, "carbs": 43.0},
    "мороженое пломбир": {"calories": 232, "protein": 3.7, "fat": 15.0, "carbs": 20.0},
    "мороженое молочное": {"calories": 181, "protein": 3.2, "fat": 8.0, "carbs": 24.0},
    "конфеты шоколадные": {"calories": 500, "protein": 4.5, "fat": 25.0, "carbs": 63.0},
    "батончик шоколадный": {"calories": 480, "protein": 6.0, "fat": 22.0, "carbs": 64.0},
    "протеиновый батончик": {"calories": 350, "protein": 30.0, "fat": 10.0, "carbs": 35.0},
    # --- сахарозаменители ---
    # Столовые заменители (стевия, сукралоза) не дают калорий, поэтому 0 на 100 г.
    "сахарозаменитель": {"calories": 0, "protein": 0.0, "fat": 0.0, "carbs": 0.0},
    "заменитель сахара": {"calories": 0, "protein": 0.0, "fat": 0.0, "carbs": 0.0},
    "стевия": {"calories": 0, "protein": 0.0, "fat": 0.0, "carbs": 0.0},
    "сукралоза": {"calories": 0, "protein": 0.0, "fat": 0.0, "carbs": 0.0},
    "сахарин": {"calories": 0, "protein": 0.0, "fat": 0.0, "carbs": 0.0},
    # Полиолы усваиваются частично (2–2.6 ккал/г), поэтому калорийность
    # сознательно не равна 4×углеводы — как и у клетчатки.
    "эритрит": {"calories": 20, "protein": 0.0, "fat": 0.0, "carbs": 99.0},
    "эритритол": {"calories": 20, "protein": 0.0, "fat": 0.0, "carbs": 99.0},
    "ксилит": {"calories": 240, "protein": 0.0, "fat": 0.0, "carbs": 99.0},
    "сорбит": {"calories": 260, "protein": 0.0, "fat": 0.0, "carbs": 99.0},
    "мальтит": {"calories": 210, "protein": 0.0, "fat": 0.0, "carbs": 99.0},
    "изомальт": {"calories": 200, "protein": 0.0, "fat": 0.0, "carbs": 99.0},

    # ==========================================
    # 🥜 Орехи, семечки и пасты
    # ==========================================
    "грецкий орех": {"calories": 654, "protein": 15.2, "fat": 65.2, "carbs": 13.7},
    "миндаль": {"calories": 579, "protein": 21.2, "fat": 49.9, "carbs": 21.6},
    "фундук": {"calories": 628, "protein": 15.0, "fat": 61.0, "carbs": 16.7},
    "кешью": {"calories": 553, "protein": 18.2, "fat": 43.9, "carbs": 30.2},
    "фисташки": {"calories": 560, "protein": 20.2, "fat": 45.3, "carbs": 27.2},
    "арахис": {"calories": 567, "protein": 25.8, "fat": 49.2, "carbs": 16.1},
    "кедровые орехи": {"calories": 673, "protein": 13.7, "fat": 68.4, "carbs": 13.1},
    "бразильский орех": {"calories": 659, "protein": 14.3, "fat": 67.1, "carbs": 11.7},
    "макадамия": {"calories": 718, "protein": 7.9, "fat": 75.8, "carbs": 13.8},
    "пекан": {"calories": 691, "protein": 9.2, "fat": 72.0, "carbs": 13.9},
    "семечки подсолнечника": {"calories": 584, "protein": 20.8, "fat": 51.5, "carbs": 20.0},
    "тыквенные семечки": {"calories": 559, "protein": 30.2, "fat": 49.0, "carbs": 10.7},
    "кунжут": {"calories": 573, "protein": 17.7, "fat": 49.7, "carbs": 23.4},
    "семена льна": {"calories": 534, "protein": 18.3, "fat": 42.2, "carbs": 28.9},
    "семена чиа": {"calories": 486, "protein": 16.5, "fat": 30.7, "carbs": 42.1},
    "арахисовая паста": {"calories": 588, "protein": 25.0, "fat": 50.0, "carbs": 20.0},

    # ==========================================
    # 🥤 Напитки
    # ==========================================
    "вода": {"calories": 0, "protein": 0.0, "fat": 0.0, "carbs": 0.0},
    "минеральная вода": {"calories": 0, "protein": 0.0, "fat": 0.0, "carbs": 0.0},
    "чай черный": {"calories": 1, "protein": 0.0, "fat": 0.0, "carbs": 0.3},  # без сахара
    "чай зеленый": {"calories": 1, "protein": 0.0, "fat": 0.0, "carbs": 0.2},  # без сахара
    "кофе": {"calories": 2, "protein": 0.1, "fat": 0.0, "carbs": 0.0},  # без сахара
    "сок апельсиновый": {"calories": 45, "protein": 0.7, "fat": 0.2, "carbs": 10.4},
    "сок яблочный": {"calories": 46, "protein": 0.1, "fat": 0.1, "carbs": 11.3},
    "сок томатный": {"calories": 17, "protein": 0.8, "fat": 0.1, "carbs": 3.5},
    "сок гранатовый": {"calories": 54, "protein": 0.1, "fat": 0.3, "carbs": 12.7},
    "сок виноградный": {"calories": 60, "protein": 0.4, "fat": 0.1, "carbs": 14.8},
    "сок мультифруктовый": {"calories": 50, "protein": 0.3, "fat": 0.1, "carbs": 12.0},
    "сок": {"calories": 48, "protein": 0.5, "fat": 0.1, "carbs": 11.5},  # среднее по фруктовым сокам
    "кока-кола": {"calories": 42, "protein": 0.0, "fat": 0.0, "carbs": 10.6},
    "пепси": {"calories": 43, "protein": 0.0, "fat": 0.0, "carbs": 10.9},
    "спрайт": {"calories": 40, "protein": 0.0, "fat": 0.0, "carbs": 10.0},
    "лимонад": {"calories": 40, "protein": 0.0, "fat": 0.0, "carbs": 10.0},
    "энергетик": {"calories": 45, "protein": 0.0, "fat": 0.0, "carbs": 11.0},
    "компот": {"calories": 60, "protein": 0.2, "fat": 0.0, "carbs": 15.0},
    "кисель": {"calories": 60, "protein": 0.1, "fat": 0.0, "carbs": 15.0},
    "морс": {"calories": 40, "protein": 0.1, "fat": 0.0, "carbs": 10.0},
    "квас": {"calories": 27, "protein": 0.2, "fat": 0.0, "carbs": 5.0},
    # --- алкоголь (калории в основном из этанола, 7 ккал/г) ---
    "пиво светлое": {"calories": 43, "protein": 0.5, "fat": 0.0, "carbs": 3.6},
    "сидр": {"calories": 46, "protein": 0.0, "fat": 0.0, "carbs": 4.0},
    "шампанское": {"calories": 76, "protein": 0.1, "fat": 0.0, "carbs": 1.4},
    "вино белое": {"calories": 82, "protein": 0.1, "fat": 0.0, "carbs": 2.6},
    "вино красное": {"calories": 85, "protein": 0.1, "fat": 0.0, "carbs": 2.6},
    "водка": {"calories": 231, "protein": 0.0, "fat": 0.0, "carbs": 0.0},
    "виски": {"calories": 250, "protein": 0.0, "fat": 0.0, "carbs": 0.1},

    # ==========================================
    # 🍲 Готовые блюда и полуфабрикаты (на 100 г)
    # ==========================================
    # --- супы ---
    "борщ": {"calories": 45, "protein": 1.1, "fat": 2.2, "carbs": 5.0},
    "щи из свежей капусты": {"calories": 38, "protein": 1.0, "fat": 2.8, "carbs": 3.5},
    "солянка": {"calories": 90, "protein": 5.0, "fat": 6.0, "carbs": 5.0},
    "окрошка": {"calories": 60, "protein": 2.5, "fat": 3.5, "carbs": 5.0},
    "уха": {"calories": 46, "protein": 4.0, "fat": 1.5, "carbs": 4.0},
    "гороховый суп": {"calories": 66, "protein": 3.0, "fat": 2.0, "carbs": 9.0},
    "куриный суп": {"calories": 60, "protein": 4.0, "fat": 2.5, "carbs": 5.0},
    "рассольник": {"calories": 60, "protein": 3.0, "fat": 3.0, "carbs": 6.0},
    "харчо": {"calories": 75, "protein": 4.0, "fat": 4.0, "carbs": 6.0},
    "холодец": {"calories": 100, "protein": 10.0, "fat": 6.0, "carbs": 1.0},
    # --- вторые блюда ---
    "плов с курицей": {"calories": 180, "protein": 8.0, "fat": 6.5, "carbs": 22.0},
    "плов с говядиной": {"calories": 195, "protein": 8.0, "fat": 8.0, "carbs": 22.0},
    "гречка с маслом": {"calories": 140, "protein": 4.5, "fat": 4.5, "carbs": 21.0},
    "пельмени": {"calories": 275, "protein": 11.4, "fat": 14.3, "carbs": 25.0},
    "вареники с картошкой": {"calories": 200, "protein": 5.0, "fat": 4.0, "carbs": 35.0},
    "вареники с творогом": {"calories": 220, "protein": 9.0, "fat": 5.0, "carbs": 33.0},
    "блины": {"calories": 230, "protein": 6.0, "fat": 8.0, "carbs": 33.0},
    "оладьи": {"calories": 250, "protein": 6.0, "fat": 9.0, "carbs": 35.0},
    "сырники": {"calories": 220, "protein": 13.0, "fat": 10.0, "carbs": 20.0},
    "творожная запеканка": {"calories": 200, "protein": 12.0, "fat": 8.0, "carbs": 20.0},
    "драники": {"calories": 220, "protein": 4.0, "fat": 12.0, "carbs": 24.0},
    "омлет": {"calories": 155, "protein": 10.0, "fat": 11.0, "carbs": 2.0},
    "яичница": {"calories": 200, "protein": 13.0, "fat": 16.0, "carbs": 1.0},
    "котлета говяжья": {"calories": 250, "protein": 15.0, "fat": 18.0, "carbs": 7.0},
    "куриная котлета": {"calories": 190, "protein": 16.0, "fat": 10.0, "carbs": 8.0},
    "котлета по-киевски": {"calories": 330, "protein": 17.0, "fat": 24.0, "carbs": 12.0},
    "тефтели": {"calories": 200, "protein": 12.0, "fat": 12.0, "carbs": 10.0},
    "голубцы": {"calories": 160, "protein": 8.0, "fat": 8.0, "carbs": 14.0},
    "шашлык свиной": {"calories": 300, "protein": 20.0, "fat": 24.0, "carbs": 2.0},
    "шашлык куриный": {"calories": 170, "protein": 22.0, "fat": 8.0, "carbs": 1.0},
    "куриное филе запеченное": {"calories": 165, "protein": 31.0, "fat": 3.6, "carbs": 0.0},
    "индейка запеченная": {"calories": 190, "protein": 29.0, "fat": 7.0, "carbs": 0.0},
    "рыба запеченная": {"calories": 130, "protein": 20.0, "fat": 5.0, "carbs": 0.0},
    "макароны с сыром": {"calories": 180, "protein": 7.0, "fat": 7.0, "carbs": 22.0},
    "паста болоньезе": {"calories": 150, "protein": 7.0, "fat": 5.0, "carbs": 20.0},
    "лазанья": {"calories": 200, "protein": 11.0, "fat": 10.0, "carbs": 17.0},
    "рагу овощное": {"calories": 70, "protein": 2.0, "fat": 4.0, "carbs": 6.0},
    "капуста тушеная": {"calories": 60, "protein": 2.0, "fat": 3.0, "carbs": 6.0},
    "хумус": {"calories": 166, "protein": 7.9, "fat": 9.6, "carbs": 14.3},
    # --- каши на молоке ---
    "каша рисовая на молоке": {"calories": 97, "protein": 3.0, "fat": 2.5, "carbs": 16.0},
    "каша манная на молоке": {"calories": 100, "protein": 3.0, "fat": 3.2, "carbs": 15.0},
    "каша овсяная на молоке": {"calories": 105, "protein": 3.2, "fat": 3.2, "carbs": 15.0},
    # --- фастфуд ---
    "пицца маргарита": {"calories": 266, "protein": 11.0, "fat": 10.0, "carbs": 33.0},
    "пицца пепперони": {"calories": 298, "protein": 13.0, "fat": 14.0, "carbs": 30.0},
    "шаурма": {"calories": 220, "protein": 12.0, "fat": 12.0, "carbs": 18.0},
    "бургер": {"calories": 295, "protein": 15.0, "fat": 14.0, "carbs": 26.0},
    "наггетсы": {"calories": 296, "protein": 15.0, "fat": 17.0, "carbs": 20.0},
    "рыбные палочки": {"calories": 250, "protein": 12.0, "fat": 12.0, "carbs": 22.0},
    "суши": {"calories": 150, "protein": 6.0, "fat": 3.0, "carbs": 25.0},
    # --- салаты ---
    "салат оливье": {"calories": 180, "protein": 5.0, "fat": 14.0, "carbs": 9.0},
    "салат цезарь": {"calories": 190, "protein": 10.0, "fat": 14.0, "carbs": 7.0},
    "винегрет": {"calories": 100, "protein": 1.5, "fat": 7.0, "carbs": 8.0},
    "салат греческий": {"calories": 130, "protein": 3.0, "fat": 11.0, "carbs": 4.0},
    # --- тесто и полуфабрикаты ---
    "хинкали": {"calories": 230, "protein": 10.0, "fat": 9.0, "carbs": 28.0},
    "манты": {"calories": 240, "protein": 11.0, "fat": 11.0, "carbs": 25.0},
    "чебурек": {"calories": 300, "protein": 8.0, "fat": 18.0, "carbs": 28.0},
    "беляш": {"calories": 280, "protein": 9.0, "fat": 15.0, "carbs": 26.0},
    "пирожок с картошкой": {"calories": 250, "protein": 5.0, "fat": 10.0, "carbs": 35.0},
    "сосиска в тесте": {"calories": 300, "protein": 8.0, "fat": 17.0, "carbs": 28.0},

    # ==========================================
    # 💪 Спортивное питание
    # ==========================================
    "протеин сывороточный": {"calories": 380, "protein": 80.0, "fat": 5.0, "carbs": 8.0},
    "казеин": {"calories": 370, "protein": 75.0, "fat": 3.0, "carbs": 10.0},
    "гейнер": {"calories": 380, "protein": 15.0, "fat": 5.0, "carbs": 70.0},
    "креатин": {"calories": 0, "protein": 0.0, "fat": 0.0, "carbs": 0.0},

    # ==========================================
    # 🧂 Прочее: специи, добавки, загустители
    # ==========================================
    "соль": {"calories": 0, "protein": 0.0, "fat": 0.0, "carbs": 0.0},
    "сода": {"calories": 0, "protein": 0.0, "fat": 0.0, "carbs": 0.0},
    "дрожжи сухие": {"calories": 325, "protein": 40.4, "fat": 7.6, "carbs": 41.2},  # много клетчатки
    "желатин": {"calories": 355, "protein": 87.2, "fat": 0.0, "carbs": 0.0},
    "крахмал": {"calories": 381, "protein": 0.3, "fat": 0.1, "carbs": 94.6},
    "перец черный": {"calories": 251, "protein": 10.4, "fat": 3.3, "carbs": 64.0},  # много клетчатки
    "корица": {"calories": 261, "protein": 4.0, "fat": 1.2, "carbs": 80.6},
    "лавровый лист": {"calories": 313, "protein": 7.6, "fat": 8.4, "carbs": 75.0},  # много клетчатки
    "ванильный экстракт": {"calories": 288, "protein": 0.1, "fat": 0.1, "carbs": 12.7},  # спиртовой
}

# В базе названия записаны через «е», но пользователи часто вводят «ё»
# (свёкла, копчёная, мёд). Дублируем такие позиции, чтобы поиск находил
# продукт при любом написании.
YO_REPLACEMENTS = {
    "свекла": "свёкла",
    "семга": "сёмга",
    "мед": "мёд",
    "желток": "жёлток",
    "желтый": "жёлтый",
    "легкое": "лёгкое",
    "печенка": "печёнка",
    "печеночный": "печёночный",
    "копченый": "копчёный",
    "копченая": "копчёная",
    "копченое": "копчёное",
    "копченые": "копчёные",
    "копчености": "копчёности",
    "вареный": "варёный",
    "вареная": "варёная",
    "вареное": "варёное",
    "вареные": "варёные",
    "тушеный": "тушёный",
    "тушеная": "тушёная",
    "тушеное": "тушёное",
    "тушеные": "тушёные",
    "тушенка": "тушёнка",
    "запеченный": "запечённый",
    "запеченная": "запечённая",
    "запеченное": "запечённое",
    "запеченные": "запечённые",
    "печеный": "печёный",
    "печеная": "печёная",
    "печеное": "печёное",
    "печеные": "печёные",
    "соленый": "солёный",
    "соленая": "солёная",
    "соленое": "солёное",
    "соленые": "солёные",
    "сушеный": "сушёный",
    "сушеная": "сушёная",
    "сушеное": "сушёное",
    "сушеные": "сушёные",
    "моченый": "мочёный",
    "моченая": "мочёная",
    "моченое": "мочёное",
    "моченые": "мочёные",
    "топленый": "топлёный",
    "топленая": "топлёная",
    "топленое": "топлёное",
    "топленые": "топлёные",
    "сгущенный": "сгущённый",
    "сгущенная": "сгущённая",
    "сгущенное": "сгущённое",
    "сгущенные": "сгущённые",
    "сгущенка": "сгущёнка",
    "кипяченый": "кипячёный",
    "кипяченая": "кипячёная",
    "кипяченое": "кипячёное",
    "кипяченые": "кипячёные",
    "охлажденный": "охлаждённый",
    "охлажденная": "охлаждённая",
    "охлажденное": "охлаждённое",
    "охлажденные": "охлаждённые",
    "зеленый": "зелёный",
    "зеленая": "зелёная",
    "зеленое": "зелёное",
    "зеленые": "зелёные",
    "черный": "чёрный",
    "черная": "чёрная",
    "черное": "чёрное",
    "черные": "чёрные",
    "темный": "тёмный",
    "темная": "тёмная",
    "темное": "тёмное",
    "темные": "тёмные",
    "пшенный": "пшённый",
    "пшенная": "пшённая",
    "пшенное": "пшённое",
    "пшенные": "пшённые",
    "пшенка": "пшёнка",
    "ребра": "рёбра",
    "ребрышки": "рёбрышки",
    "лен": "лён",
}


def _add_yo_aliases() -> None:
    """Добавляет в FOOD_DB варианты названий, записанных через «ё»."""
    patterns = [
        (re.compile(rf"\b{re.escape(source)}\b"), target)
        for source, target in YO_REPLACEMENTS.items()
    ]

    for name in list(FOOD_DB):
        alias = name
        for pattern, target in patterns:
            alias = pattern.sub(target, alias)
        if alias != name:
            FOOD_DB.setdefault(alias, FOOD_DB[name])


_add_yo_aliases()

# Модель изменения КБЖУ при готовке вынесена в cooking.py.
# Единого коэффициента «на всё блюдо» больше нет: потери зависят от
# нутриента, группы продукта и физического процесса (вымывание, стекание
# жира, впитывание масла), а калорийность пересчитывается из БЖУ.

# Единицы измерения для regex-fallback (main.py строит из них регулярку)
UNIT_GRAMS = {
    "ст.л": 15,
    "ст.л.": 15,
    "ст. л": 15,
    "ст. л.": 15,
    "ч.л": 5,
    "ч.л.": 5,
    "ч. л": 5,
    "ч. л.": 5,
    "стакан": 200,
    "чашка": 200,
    "шт": 50,  # средний вес яйца
    "зубчик": 5,
    "щепотка": 1,
    "горсть": 30,
}
