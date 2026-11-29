// app.js

// ---------- Шаг 1: параметры тела ----------
const profileCard = document.getElementById('profile-card');
const profileForm = document.getElementById('profile-form');
const profileBtn = document.getElementById('profile-btn');
const profileError = document.getElementById('profile-error');
const targetResult = document.getElementById('target-result');
const profileTitle = document.getElementById('profile-title');
const profileSubtitle = document.getElementById('profile-subtitle');

// Заголовки формы запоминаем как есть, чтобы вернуть их при редактировании.
const PROFILE_FORM_TEXT = {
    title: profileTitle.textContent,
    subtitle: profileSubtitle.textContent,
};

// ---------- Шаг 2: расчёт блюда ----------
const mealCard = document.getElementById('meal-card');
const mealSubtitle = document.getElementById('meal-subtitle');
const form = document.getElementById('meal-form');
const resultSection = document.getElementById('result');
const resultContent = document.getElementById('result-content');
const calculateBtn = document.getElementById('calculate-btn');

// Порт, на котором запущен FastAPI.
const API_PORT = 8001;

// Для деплоя задайте полный URL, например:
// const BACKEND_URL_OVERRIDE = 'https://my-app.onrender.com/api/calculate';
const BACKEND_URL_OVERRIDE = '';

function resolveApiUrl(path) {
    if (BACKEND_URL_OVERRIDE) {
        // Обратная совместимость: override может указывать прямо на
        // /api/calculate. Остальные эндпоинты берём от того же корня.
        if (path === '/api/calculate') return BACKEND_URL_OVERRIDE;
        return BACKEND_URL_OVERRIDE.replace(/\/api\/calculate\/?$/, '') + path;
    }

    // На проде (Render и т.п.) фронтенд отдаёт тот же бэкенд,
    // поэтому всегда идём на относительный путь своего origin.
    // Без этой проверки на https://app.onrender.com порт пустой,
    // и запрос уходил бы на несуществующий :8001.
    const isLocal = ['localhost', '127.0.0.1'].includes(window.location.hostname);
    if (!isLocal) return path;

    // Локально: если страницу отдаёт сам FastAPI — тот же origin.
    if (window.location.port === String(API_PORT)) return path;

    // Локально (статический сервер на 8000, Live Server на 5500 и т.п.)
    // обращаемся к бэкенду на localhost/127.0.0.1:8001.
    const protocol = window.location.protocol === 'https:' ? 'https:' : 'http:';
    return `${protocol}//${window.location.hostname}:${API_PORT}${path}`;
}

const TARGET_URL = resolveApiUrl('/api/target');
const BACKEND_URL = resolveApiUrl('/api/calculate');

// Дневная норма, посчитанная на шаге 1. Из неё же считаем долю блюда.
let dailyTarget = null;

const STORAGE_KEY = 'kbju.profile.v1';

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

// ---------- Сохранение параметров ----------

function loadState() {
    try {
        const raw = localStorage.getItem(STORAGE_KEY);
        if (!raw) return null;
        const state = JSON.parse(raw);
        return state && typeof state === 'object' ? state : null;
    } catch (error) {
        console.warn('Не удалось прочитать сохранённые параметры:', error);
        return null;
    }
}

function saveState(profile, target) {
    try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify({ profile, target }));
    } catch (error) {
        console.warn('Не удалось сохранить параметры:', error);
    }
}

// ---------- Шаг 1: форма параметров ----------

const checkedValue = (name) => {
    const input = document.querySelector(`input[name="${name}"]:checked`);
    return input ? input.value : null;
};

function readProfile() {
    return {
        sex: checkedValue('sex') || 'male',
        age: Number(document.getElementById('age').value),
        height_cm: Number(document.getElementById('height').value),
        weight_kg: Number(document.getElementById('weight').value),
        activity: document.getElementById('activity').value,
        goal: checkedValue('goal') || 'maintain',
    };
}

function applyProfile(profile) {
    if (!profile) return;

    for (const name of ['sex', 'goal']) {
        const value = profile[name];
        if (!value) continue;
        const input = document.querySelector(
            `input[name="${name}"][value="${value}"]`,
        );
        if (input) input.checked = true;
    }

    const fields = {
        height: profile.height_cm,
        weight: profile.weight_kg,
        age: profile.age,
        activity: profile.activity,
    };

    for (const [id, value] of Object.entries(fields)) {
        if (value === undefined || value === null || value === '') continue;
        document.getElementById(id).value = value;
    }
}

function validateProfile(profile) {
    if (!(profile.height_cm >= 100 && profile.height_cm <= 250)) {
        return 'Укажите рост от 100 до 250 см.';
    }
    if (!(profile.weight_kg >= 25 && profile.weight_kg <= 350)) {
        return 'Укажите вес от 25 до 350 кг.';
    }
    if (!(profile.age >= 14 && profile.age <= 100)) {
        return 'Укажите возраст от 14 до 100 лет.';
    }
    return null;
}

function showProfileError(message) {
    profileError.textContent = message;
    profileError.classList.remove('hidden');
}

function clearProfileError() {
    profileError.textContent = '';
    profileError.classList.add('hidden');
}

function setButtonBusy(button, busy, idleText, busyText) {
    button.disabled = busy;
    button.textContent = busy ? busyText : idleText;
}

async function postJson(url, body) {
    const response = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
    });
    if (!response.ok) throw new Error(`Ошибка сервера: ${response.status}`);
    return response.json();
}

const backendHint = () => 'Не удалось связаться с API. Запустите бэкенд '
    + '(cd backend, затем uvicorn main:app --port 8001) '
    + 'и откройте http://localhost:8001.';

function targetPills(target) {
    const profile = target.profile || {};
    const pills = [];

    if (profile.sex_label) {
        pills.push(`<span class="pill">${escapeHtml(profile.sex_label)}</span>`);
    }
    if (profile.height_cm && profile.weight_kg) {
        pills.push(
            `<span class="pill">${formatNumber(profile.height_cm)} см · `
            + `${formatNumber(profile.weight_kg)} кг</span>`,
        );
    }
    if (profile.age) {
        pills.push(`<span class="pill">${formatNumber(profile.age)} лет</span>`);
    }
    if (target.bmi) {
        pills.push(
            `<span class="pill">ИМТ ${formatNumber(target.bmi)} · `
            + `${escapeHtml(target.bmi_category || '')}</span>`,
        );
    }

    return pills.join('');
}

function targetHtml(target) {
    const notes = (target.notes || [])
        .map((note) => `<li>${escapeHtml(note)}</li>`)
        .join('');

    return `
        <div class="target-head">
            <div class="target-total">
                <span class="target-kcal">
                    ${Math.round(Number(target.calories))}
                    <span>ккал в день</span>
                </span>
                <span class="target-goal">${escapeHtml(target.goal_label || '')}</span>
            </div>
            <button type="button" class="link-btn" id="edit-profile">Изменить</button>
        </div>

        <div class="summary summary--three">
            <div class="stat stat--protein">
                <span class="stat-label">Белки</span>
                <span class="stat-value">${formatNumber(target.protein)}</span>
                <span class="stat-unit">г</span>
            </div>
            <div class="stat stat--fat">
                <span class="stat-label">Жиры</span>
                <span class="stat-value">${formatNumber(target.fat)}</span>
                <span class="stat-unit">г</span>
            </div>
            <div class="stat stat--carbs">
                <span class="stat-label">Углеводы</span>
                <span class="stat-value">${formatNumber(target.carbs)}</span>
                <span class="stat-unit">г</span>
            </div>
        </div>

        <div class="target-meta">${targetPills(target)}</div>

        <div class="target-facts">
            <span>Основной обмен:
                <strong>${Math.round(Number(target.bmr) || 0)}</strong> ккал</span>
            <span>С активностью:
                <strong>${Math.round(Number(target.tdee) || 0)}</strong> ккал</span>
        </div>

        ${notes ? `
            <div class="notes">
                <p class="notes-title">Как посчитано</p>
                <ul class="notes-list">${notes}</ul>
            </div>
        ` : ''}

        <button type="button" class="btn-secondary" id="go-meal">
            Перейти к расчёту блюда
        </button>
    `;
}

function renderTarget(target, { scroll = true } = {}) {
    dailyTarget = target;

    targetResult.innerHTML = targetHtml(target);
    targetResult.classList.remove('hidden');
    profileForm.classList.add('hidden');

    profileTitle.textContent = 'Ваша дневная норма';
    profileSubtitle.textContent = 'Ориентир на день. Параметры можно изменить '
        + 'в любой момент.';

    // После нормы открываем второй шаг — расчёт блюда.
    mealCard.classList.remove('hidden');
    mealSubtitle.textContent = `Дневная норма: `
        + `${Math.round(Number(target.calories))} ккал · `
        + `Б ${formatNumber(target.protein)} · `
        + `Ж ${formatNumber(target.fat)} · `
        + `У ${formatNumber(target.carbs)}.`;

    // Норма изменилась — старый результат блюда к ней уже не относится.
    resultSection.classList.add('hidden');
    resultContent.innerHTML = '';

    document.getElementById('edit-profile')
        .addEventListener('click', startEditing);

    document.getElementById('go-meal').addEventListener('click', () => {
        mealCard.scrollIntoView({
            behavior: reduceMotion() ? 'auto' : 'smooth',
            block: 'start',
        });
        document.getElementById('ingredients').focus({ preventScroll: true });
    });

    if (scroll) {
        targetResult.scrollIntoView({
            behavior: reduceMotion() ? 'auto' : 'smooth',
            block: 'nearest',
        });
    }
}

function startEditing() {
    applyProfile(dailyTarget && dailyTarget.profile);

    targetResult.classList.add('hidden');
    targetResult.innerHTML = '';
    profileForm.classList.remove('hidden');
    clearProfileError();

    profileTitle.textContent = PROFILE_FORM_TEXT.title;
    profileSubtitle.textContent = PROFILE_FORM_TEXT.subtitle;

    profileCard.scrollIntoView({
        behavior: reduceMotion() ? 'auto' : 'smooth',
        block: 'start',
    });
    document.getElementById('height').focus({ preventScroll: true });
}

profileForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    clearProfileError();

    const profile = readProfile();
    const problem = validateProfile(profile);
    if (problem) {
        showProfileError(problem);
        return;
    }

    setButtonBusy(profileBtn, true, 'Рассчитать норму', 'Считаем…');

    try {
        const target = await postJson(TARGET_URL, profile);
        saveState(profile, target);
        renderTarget(target);
    } catch (error) {
        console.error('Ошибка расчёта нормы:', error);
        showProfileError(backendHint());
    } finally {
        setButtonBusy(profileBtn, false, 'Рассчитать норму', 'Считаем…');
    }
});

// ---------- Шаг 2: расчёт блюда ----------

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

    setButtonBusy(calculateBtn, true, 'Рассчитать КБЖУ', 'Считаем…');

    try {
        const data = await postJson(BACKEND_URL, {
            ingredients: ingredientsText,
            cooking_method: cookingMethod,
            drained: drained,
            oil_grams: oilGrams,
        });

        showResult(data);

    } catch (error) {
        console.error('Ошибка:', error);
        showResult({ error: backendHint() });
    } finally {
        setButtonBusy(calculateBtn, false, 'Рассчитать КБЖУ', 'Считаем…');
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

// Доля блюда от дневной нормы, посчитанной на шаге 1.
function dailyShareHtml(data) {
    if (!dailyTarget || !(Number(dailyTarget.calories) > 0)) return '';

    const target = Number(dailyTarget.calories);
    const percent = Math.round((Number(data.calories) / target) * 100);
    const width = Math.max(0, Math.min(100, percent));

    const rows = [
        ['protein', 'Б', data.protein, dailyTarget.protein],
        ['fat', 'Ж', data.fat, dailyTarget.fat],
        ['carbs', 'У', data.carbs, dailyTarget.carbs],
    ];

    const chips = rows.map(([type, label, value, norm]) =>
        `<span class="macro macro--${type}">`
        + `${label} ${formatNumber(value)} из ${formatNumber(norm)}</span>`,
    ).join('');

    return `
        <div class="share${percent > 100 ? ' share--over' : ''}">
            <div class="share-top">
                <span class="share-value">${percent} %</span>
                <span class="share-label">
                    от дневной нормы калорий · ${formatNumber(target)} ккал
                </span>
            </div>
            <div class="share-bar">
                <span style="width: ${width}%"></span>
            </div>
            <span class="macros share-macros">${chips}</span>
        </div>
    `;
}

function portionCardHtml(data, dish, portion) {
    const values = scaleNutrients(data, portion / dish);
    const share = Math.round((portion / dish) * 100);
    const dailyShare = dailyTarget && Number(dailyTarget.calories) > 0
        ? Math.round((values.calories / Number(dailyTarget.calories)) * 100)
        : null;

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
            ${dailyShare !== null ? `
                <p class="portion-share">
                    Это ${dailyShare} % дневной нормы калорий.
                </p>
            ` : ''}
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

    html += dailyShareHtml(data);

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

// ---------- Восстановление сохранённых параметров ----------

function restoreState() {
    const state = loadState();
    if (!state) return;

    if (state.profile) applyProfile(state.profile);

    if (state.target && Number(state.target.calories) > 0) {
        renderTarget(state.target, { scroll: false });
    }
}

restoreState();
