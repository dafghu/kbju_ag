// app.js
const form = document.getElementById('meal-form');
const resultSection = document.getElementById('result');
const resultContent = document.getElementById('result-content');
const calculateBtn = document.getElementById('calculate-btn');

// Порт, на котором запущен FastAPI.
const API_PORT = 8001;

// Для деплоя задайте полный URL, например:
// const BACKEND_URL_OVERRIDE = 'https://my-app.onrender.com/api/calculate';
const BACKEND_URL_OVERRIDE = '';

function resolveBackendUrl() {
    if (BACKEND_URL_OVERRIDE) return BACKEND_URL_OVERRIDE;

    // На проде (Render и т.п.) фронтенд отдаёт тот же бэкенд,
    // поэтому всегда идём на относительный путь своего origin.
    // Без этой проверки на https://app.onrender.com порт пустой,
    // и запрос уходил бы на несуществующий :8001.
    const isLocal = ['localhost', '127.0.0.1'].includes(window.location.hostname);
    if (!isLocal) return '/api/calculate';

    // Локально: если страницу отдаёт сам FastAPI — тот же origin.
    if (window.location.port === String(API_PORT)) {
        return '/api/calculate';
    }

    // Локально (статический сервер на 8000, Live Server на 5500 и т.п.)
    // обращаемся к бэкенду на localhost/127.0.0.1:8001.
    const protocol = window.location.protocol === 'https:' ? 'https:' : 'http:';
    return `${protocol}//${window.location.hostname}:${API_PORT}/api/calculate`;
}

const BACKEND_URL = resolveBackendUrl();

const reduceMotion = () =>
    window.matchMedia('(prefers-reduced-motion: reduce)').matches;

const escapeHtml = (value) =>
    String(value).replace(/[&<>"']/g, (ch) => ({
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#39;',
    }[ch]));

const formatNumber = (value) => {
    const number = Number(value);
    if (!Number.isFinite(number)) return '0';
    return number.toLocaleString('ru-RU', { maximumFractionDigits: 1 });
};

const macroChip = (type, label, value) =>
    `<span class="macro macro--${type}">${label} ${formatNumber(value)}</span>`;

form.addEventListener('submit', async (event) => {
    // КРИТИЧЕСКИ ВАЖНО: предотвращаем перезагрузку страницы
    event.preventDefault();

    const ingredientsText = document.getElementById('ingredients').value;
    const cookingMethod = document.getElementById('cooking-method').value;
    const drained = document.getElementById('drained').checked;
    const oilGrams = parseFloat(document.getElementById('oil-grams').value) || 0;

    if (!ingredientsText.trim()) {
        alert('Пожалуйста, опишите ингредиенты.');
        return;
    }

    calculateBtn.disabled = true;
    calculateBtn.textContent = 'Считаем…';

    try {
        const response = await fetch(BACKEND_URL, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                ingredients: ingredientsText,
                cooking_method: cookingMethod,
                drained: drained,
                oil_grams: oilGrams,
            }),
        });

        if (!response.ok) throw new Error(`Ошибка сервера: ${response.status}`);

        const data = await response.json();
        showResult(data);

    } catch (error) {
        console.error('Ошибка:', error);
        showResult({
            error: 'Не удалось связаться с API. Запустите бэкенд '
                + '(cd backend, затем uvicorn main:app --port 8001) '
                + 'и откройте http://localhost:8001.',
        });
    } finally {
        calculateBtn.disabled = false;
        calculateBtn.textContent = 'Рассчитать КБЖУ';
    }
});

function revealResult() {
    resultSection.classList.remove('hidden');
    resultSection.scrollIntoView({
        behavior: reduceMotion() ? 'auto' : 'smooth',
        block: 'nearest',
    });
}

// Пересчёт итогов на другую массу: порцию или 100 г готового блюда.
const scaleNutrients = (data, factor) => ({
    calories: Number(data.calories) * factor,
    protein: Number(data.protein) * factor,
    fat: Number(data.fat) * factor,
    carbs: Number(data.carbs) * factor,
});

function per100Html(data, factor) {
    const values = scaleNutrients(data, factor);
    return `
        <span class="per100-label">На 100 г</span>
        <span class="per100-kcal">${formatNumber(values.calories)} ккал</span>
        ${macroChip('protein', 'Б', values.protein)}
        ${macroChip('fat', 'Ж', values.fat)}
        ${macroChip('carbs', 'У', values.carbs)}
    `;
}

function portionCardHtml(data, dish, portion) {
    const values = scaleNutrients(data, portion / dish);
    const share = Math.round((portion / dish) * 100);

    return `
        <div class="portion-card">
            <span class="portion-kcal">
                ${formatNumber(values.calories)} <span>ккал</span>
            </span>
            <span class="macros">
                ${macroChip('protein', 'Б', values.protein)}
                ${macroChip('fat', 'Ж', values.fat)}
                ${macroChip('carbs', 'У', values.carbs)}
            </span>
            <p class="portion-share">
                Порция ${formatNumber(portion)} г — это ${share} % готового блюда.
            </p>
        </div>
    `;
}

function portionBlockHtml(dishWeight) {
    return `
        <div class="portion">
            <p class="portion-title">КБЖУ на порцию</p>
            <p class="hint">
                Вес блюда подставлен из суммы граммовок. Если при готовке вода
                выкипела или добавилась, поправьте его — пересчёт мгновенный.
            </p>
            <div class="portion-fields">
                <div class="field">
                    <label for="dish-weight">Вес готового блюда, г</label>
                    <input type="number" id="dish-weight" min="1" step="1"
                           inputmode="numeric" value="${Number(dishWeight) || ''}">
                </div>
                <div class="field">
                    <label for="portion-weight">Вес одной порции, г</label>
                    <input type="number" id="portion-weight" min="1" step="1"
                           inputmode="numeric" placeholder="например 250">
                </div>
            </div>
            <div id="portion-result" class="portion-result" aria-live="polite"></div>
        </div>
    `;
}

function attachPortionHandlers(data) {
    const dishInput = document.getElementById('dish-weight');
    const portionInput = document.getElementById('portion-weight');
    const out = document.getElementById('portion-result');
    const per100 = document.getElementById('per100');
    if (!dishInput || !portionInput || !out) return;

    const update = () => {
        const dish = parseFloat(dishInput.value);
        const portion = parseFloat(portionInput.value);

        if (per100 && dish > 0) {
            per100.innerHTML = per100Html(data, 100 / dish);
        }

        if (!(dish > 0)) {
            out.innerHTML = '<p class="hint">Укажите вес готового блюда — без него порцию не посчитать.</p>';
            return;
        }
        if (!(portion > 0)) {
            out.innerHTML = '<p class="hint">Впишите вес порции — покажем её КБЖУ.</p>';
            return;
        }

        out.innerHTML = portionCardHtml(data, dish, portion);
    };

    dishInput.addEventListener('input', update);
    portionInput.addEventListener('input', update);
    update();
}

function showResult(data) {
    if (data.error) {
        resultContent.innerHTML = `<div class="alert">${escapeHtml(data.error)}</div>`;
        revealResult();
        return;
    }

    const cooking = data.cooking || {};
    const pills = [];

    if (cooking.label) {
        pills.push(`<span class="pill pill--accent">${escapeHtml(cooking.label)}</span>`);
    }
    if (cooking.drained) {
        pills.push('<span class="pill">со сливом отвара</span>');
    }
    if (cooking.oil_grams > 0) {
        pills.push(`<span class="pill">+${formatNumber(cooking.oil_grams)} г масла</span>`);
    }

    let html = '';

    if (pills.length) {
        html += `<div class="result-top">${pills.join('')}</div>`;
    }

    html += `
        <div class="summary">
            <div class="stat stat--kcal">
                <span class="stat-label">Калории</span>
                <span class="stat-value">${formatNumber(data.calories)}</span>
                <span class="stat-unit">ккал</span>
            </div>
            <div class="stat stat--protein">
                <span class="stat-label">Белки</span>
                <span class="stat-value">${formatNumber(data.protein)}</span>
                <span class="stat-unit">г</span>
            </div>
            <div class="stat stat--fat">
                <span class="stat-label">Жиры</span>
                <span class="stat-value">${formatNumber(data.fat)}</span>
                <span class="stat-unit">г</span>
            </div>
            <div class="stat stat--carbs">
                <span class="stat-label">Углеводы</span>
                <span class="stat-value">${formatNumber(data.carbs)}</span>
                <span class="stat-unit">г</span>
            </div>
        </div>
    `;

    // Вес блюда: из ответа API, а если его нет — сумма граммовок в разбивке.
    const dishWeight = Number(data.dish_weight_g)
        || (data.details || []).reduce(
            (sum, item) => sum + (Number(item.grams) || 0),
            0,
        );

    if (dishWeight > 0) {
        html += `<div class="per100" id="per100">${per100Html(data, 100 / dishWeight)}</div>`;
    }

    html += '<ul class="ingredients">';

    for (const item of data.details || []) {
        if (item.found === false) {
            html += `
                <li class="ingredient ingredient--missing">
                    <div class="ingredient-main">
                        <span class="ingredient-name">${escapeHtml(item.name)}</span>
                        <span class="ingredient-grams">${formatNumber(item.grams)} г</span>
                    </div>
                    <span class="badge badge--missing">нет в базе</span>
                </li>
            `;
        } else {
            html += `
                <li class="ingredient">
                    <div class="ingredient-main">
                        <span class="ingredient-name">${escapeHtml(item.name)}</span>
                        <span class="ingredient-grams">${formatNumber(item.grams)} г</span>
                    </div>
                    <div class="ingredient-values">
                        <span class="ingredient-kcal">${formatNumber(item.calories)} ккал</span>
                        <span class="macros">
                            ${macroChip('protein', 'Б', item.protein)}
                            ${macroChip('fat', 'Ж', item.fat)}
                            ${macroChip('carbs', 'У', item.carbs)}
                        </span>
                    </div>
                </li>
            `;
        }
    }

    html += '</ul>';

    if (cooking.notes && cooking.notes.length) {
        const notes = cooking.notes
            .map((note) => `<li>${escapeHtml(note)}</li>`)
            .join('');

        html += `
            <div class="notes">
                <p class="notes-title">Что учтено при готовке</p>
                <ul class="notes-list">${notes}</ul>
            </div>
        `;
    }

    if (dishWeight > 0) {
        html += portionBlockHtml(dishWeight);
    }

    resultContent.innerHTML = html;
    attachPortionHandlers(data);
    revealResult();
}
