// Прогон проверок API заметок вручную (тот же смысл, что у тестов коллекции Postman).
// Сервер должен быть запущен: node server.js   Проверка: node test-api.js
'use strict';

const ROOT = process.env.BASE_URL || 'http://localhost:3007';
let okCount = 0;
let badCount = 0;

function expect(label, condition, hint) {
  if (condition) {
    okCount += 1;
    console.log(`  отлично  ${label}`);
  } else {
    badCount += 1;
    console.log(`  ПРОВАЛ   ${label}  ${hint === undefined ? '' : hint}`);
  }
}

async function fetchJson(suffix, init) {
  const response = await fetch(ROOT + suffix, init);
  const body = await response.json();
  return { response, body };
}

async function runChecks() {
  // Штатный список заметок.
  let { response, body } = await fetchJson('/api/notes');
  expect('список заметок отвечает кодом 200', response.status === 200, response.status);
  expect('ответ — массив', Array.isArray(body));
  expect('в массиве не меньше пяти записей', Array.isArray(body) && body.length >= 5, body && body.length);

  const first = (Array.isArray(body) && body[0]) || {};
  expect('у записи есть поле id', first.id !== undefined);
  expect('title_user собран как «заголовок - логин»',
    typeof first.title_user === 'string' && /^.+ - .+$/.test(first.title_user), first.title_user);
  expect('content пришёл строкой без изменений', typeof first.content === 'string' && first.content.length > 0);
  expect('дата имеет вид ДД.ММ.ГГГГ',
    /^\d{2}\.\d{2}\.\d{4}$/.test(first.formatted_date || ''), first.formatted_date);

  // Выборка по одному идентификатору.
  ({ response, body } = await fetchJson('/api/notes?id=3'));
  expect('фильтр по id снова даёт 200', response.status === 200, response.status);
  expect('фильтр по id возвращает ровно запись № 3',
    Array.isArray(body) && body.length === 1 && body[0].id === 3, JSON.stringify(body));

  // Несуществующий номер — это не ошибка, а пустой список.
  ({ response, body } = await fetchJson('/api/notes?id=999'));
  expect('запрос несуществующей записи тоже 200', response.status === 200, response.status);
  expect('при отсутствии записей возвращается []', Array.isArray(body) && body.length === 0, JSON.stringify(body));

  // Буквенное значение вместо числа клиент прислал зря — это ошибка 400.
  ({ response, body } = await fetchJson('/api/notes?id=abc'));
  expect('некорректный параметр id отклонён кодом 400', response.status === 400, response.status);
  expect('в ответе 400 лежит текстовое поле error', typeof body.error === 'string');

  // Имитация сбоя базы через служебный заголовок.
  ({ response, body } = await fetchJson('/api/notes', { headers: { 'X-Simulate-Error': '1' } }));
  expect('внутренняя ошибка оформлена кодом 500', response.status === 500, response.status);
  expect('тело ошибки — JSON с error', typeof body.error === 'string');

  console.log(`\nИтого: отлично — ${okCount}, провалов — ${badCount} (всего ${okCount + badCount})`);
  process.exit(badCount ? 1 : 0);
}

runChecks().catch((err) => {
  console.error('Проверки не стартовали:', err.message);
  process.exit(1);
});
