// Задание 5. Сервис заметок: GET /api/notes отдаёт записи уже в нужном клиенту виде.
// Старт: node server.js   (http://localhost:3007/api/notes, порт — через PORT)
'use strict';

const http = require('node:http');
const path = require('node:path');
const { DatabaseSync } = require('node:sqlite');

const LISTEN_PORT = Number(process.env.PORT || 3007);
const DB_FILE = path.join(__dirname, 'api.db');

const db = new DatabaseSync(DB_FILE);
db.exec(`
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS users (
  id    INTEGER PRIMARY KEY AUTOINCREMENT,
  login TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS notes (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  title      TEXT NOT NULL,
  content    TEXT NOT NULL,
  id_user    INTEGER NOT NULL REFERENCES users(id),
  created_at TEXT NOT NULL
);
`);

// Демонстрационные данные заполняются один раз, пока таблица пользователей пуста.
// Первая заметка повторяет пример из приложения 2 (заголовок, автор user25 и дата
// 15.03.2027), текст остальных заметок придуман заново для этого варианта.
function ensureDemoData() {
  const alreadyThere = db.prepare('SELECT COUNT(*) AS n FROM users').get().n;
  if (alreadyThere > 0) return;

  const addUser = db.prepare('INSERT INTO users (login) VALUES (?)');
  for (const login of ['user25', 'anna_k', 'dmitry7', 'olga_m', 'mk_08']) {
    addUser.run(login);
  }

  const addNote = db.prepare(
    'INSERT INTO notes (title, content, id_user, created_at) VALUES (?, ?, ?, ?)');
  const demoNotes = [
    ['Конференция ИТ',
     'Участники конференции обсудили развитие отечественных программных платформ и вопросы перехода на независимый от импорта стек.',
     1, '2027-03-15'],
    ['Совещание по расписанию',
     'Согласовать изменения в расписании занятий на следующую неделю и назначенные аудитории.',
     2, '2027-04-02'],
    ['Обновление лабораторного стенда',
     'Заменить устаревшее оборудование в лаборатории и проверить доступность удалённого рабочего места.',
     3, '2027-04-09'],
    ['Защита курсовых проектов',
     'Уточнить очередность выступлений и требования к презентации результатов курсовых работ.',
     4, '2027-04-16'],
    ['Экскурсия в ИТ-компанию',
     'Организовать выезд группы, согласовать список участников и время встречи с представителем компании.',
     5, '2027-04-23'],
  ];
  for (const note of demoNotes) addNote.run(...note);
}
ensureDemoData();

function sendJson(res, status, payload) {
  const body = JSON.stringify(payload);
  res.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Content-Length': Buffer.byteLength(body),
    'Cache-Control': 'no-store',
    'Access-Control-Allow-Origin': '*',
    'Access-Control-Allow-Headers': 'Content-Type, X-Simulate-Error',
  });
  res.end(body);
}

// null — параметра нет, NaN — он передан, но положительным целым числом не является.
function intParam(rawValue) {
  if (rawValue === null || rawValue === '') return null;
  if (!/^\d+$/.test(String(rawValue).trim())) return NaN;
  const parsed = Number.parseInt(String(rawValue).trim(), 10);
  return parsed > 0 ? parsed : NaN;
}

// Дата из базы хранится как YYYY-MM-DD; клиенту нужна запись ДД.ММ.ГГГГ.
function reformatDay(stored) {
  const parts = String(stored).split('-');
  if (parts.length !== 3) return stored;
  const [year, month, day] = parts;
  return `${day}.${month}.${year}`;
}

// Сырые строки из JOIN превращаются здесь, на стороне сервера: заголовок склеивается
// с логином через « - », содержание уходит без изменений, дата переупаковывается.
function fetchNotes(onlyId, maxRows) {
  const rows = db.prepare(`
    SELECT n.id, n.title, n.content, n.created_at, u.login
    FROM notes n
    JOIN users u ON u.id = n.id_user
    WHERE (? IS NULL OR n.id = ?)
    ORDER BY n.id
    LIMIT ?
  `).all(onlyId, onlyId, maxRows);

  return rows.map((row) => ({
    id: row.id,
    title_user: `${row.title} - ${row.login}`,
    content: row.content,
    formatted_date: reformatDay(row.created_at),
  }));
}

// Оформленная главная страница сервиса (GET /): тот же синий дизайн, что
// в задании 4, — градиентный фон, карточка, чипы эндпоинтов и пример ответа.
const HOME_PAGE = `<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Сервис заметок — API</title>
  <style>
    * { box-sizing: border-box; }
    body { position: relative; }
    body::before {
      content: ""; position: fixed; inset: 0 0 auto 0; height: 6px; z-index: 10;
      background: linear-gradient(90deg, #1e3a8a, #2563eb 45%, #7c3aed 80%, #db2777);
    }
    body {
      margin: 0; min-height: 100vh; font-family: "Segoe UI", Tahoma, Arial, sans-serif; color: #0f172a;
      background:
        radial-gradient(900px 500px at 15% -10%, rgba(37,99,235,.28), transparent 60%),
        radial-gradient(800px 500px at 95% 0%, rgba(124,58,237,.20), transparent 55%),
        linear-gradient(135deg, #dbeafe 0%, #eef2ff 45%, #f8fafc 100%);
      background-attachment: fixed;
    }
    .page { min-height: 100vh; display: flex; align-items: center; justify-content: center; padding: 24px; }
    .card {
      position: relative; overflow: hidden; animation: cardIn .45s ease both;
      width: 100%; max-width: 640px; background: #fff; border: 1px solid rgba(148,163,184,.35);
      border-radius: 20px;
      box-shadow: 0 24px 60px rgba(15,23,42,.18), 0 4px 14px rgba(15,23,42,.08); padding: 30px 32px 24px;
    }
    .card::before {
      content: ""; position: absolute; inset: 0 0 auto 0; height: 6px;
      background: linear-gradient(90deg, #1e3a8a, #2563eb 45%, #7c3aed 80%, #db2777);
    }
    @keyframes cardIn { from { opacity: 0; transform: translateY(14px) scale(.995); } to { opacity: 1; transform: none; } }
    @media (prefers-reduced-motion: reduce) { .card { animation: none; } }
    .brand { display: flex; gap: 14px; align-items: center; margin-bottom: 8px; }
    .logo {
      width: 52px; height: 52px; border-radius: 16px; display: grid; place-items: center;
      background: linear-gradient(135deg, #2563eb, #7c3aed); color: #fff; font-weight: 800; font-size: 17px;
      box-shadow: 0 10px 22px rgba(37,99,235,.35), inset 0 1px 0 rgba(255,255,255,.35);
    }
    h1 { margin: 0; font-size: 23px; color: #1e3a8a; }
    @supports ((background-clip: text) or (-webkit-background-clip: text)) {
      .card h1 {
        background: linear-gradient(90deg, #1e3a8a, #2563eb 55%, #7c3aed);
        -webkit-background-clip: text; background-clip: text; color: transparent;
      }
    }
    .subtitle { margin: 3px 0 0; color: #64748b; font-size: 13px; }
    .badge-code {
      display: inline-block; margin: 10px 0 2px; padding: 4px 11px; border-radius: 999px;
      background: #eef2ff; border: 1px solid #c7d2fe; color: #3730a3; font-size: 12px; font-weight: 700;
    }
    p { font-size: 14px; line-height: 1.55; color: #334155; }
    .endpoint {
      display: flex; flex-wrap: wrap; align-items: center; gap: 10px;
      background: linear-gradient(90deg, #1e3a8a, #312e81 55%, #7c3aed);
      box-shadow: 0 12px 24px rgba(49, 46, 129, .35);
      border-radius: 14px; padding: 13px 15px; margin: 16px 0;
    }
    .method { background: linear-gradient(135deg, #059669, #10b981); color: #fff; font-weight: 800; font-size: 12px; border-radius: 8px; padding: 4px 9px; box-shadow: inset 0 1px 0 rgba(255,255,255,.3); }
    .endpoint code { color: #bfdbfe; font-family: Consolas, monospace; font-size: 13.5px; }
    table { width: 100%; border-collapse: separate; border-spacing: 0; font-size: 13px; border: 1px solid #e2e8f0; border-radius: 14px; overflow: hidden; margin: 14px 0; }
    th, td { padding: 9px 11px; border-bottom: 1px solid #e2e8f0; text-align: left; }
    tbody tr:last-child td { border-bottom: 0; }
    th { background: linear-gradient(90deg, #1e3a8a, #2563eb 55%, #7c3aed); color: #fff; font-size: 12px; text-transform: uppercase; letter-spacing: .05em; }
    code.param { background: #eff6ff; color: #1d4ed8; border: 1px solid #bfdbfe; border-radius: 7px; padding: 1px 7px; font-family: Consolas, monospace; font-size: 12.5px; font-weight: 700; }
    .status { display: inline-block; padding: 2px 9px; border-radius: 999px; font-size: 11.5px; font-weight: 800; }
    .s200 { background: #dcfce7; color: #166534; } .s400 { background: #fef3c7; color: #92400e; } .s500 { background: #fee2e2; color: #991b1b; }
    pre { background: #0f172a; color: #e2e8f0; border: 1px solid #1e293b; box-shadow: inset 0 1px 0 rgba(255,255,255,.06), 0 10px 20px rgba(15,23,42,.18); border-radius: 14px; padding: 13px 15px; overflow-x: auto; font-family: Consolas, monospace; font-size: 12.5px; line-height: 1.5; margin: 12px 0; }
    .links { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 18px; }
    .btn {
      display: inline-block; text-decoration: none; font-weight: 700; font-size: 14px;
      border-radius: 12px; padding: 11px 17px;
    }
    .btn.primary { background: linear-gradient(135deg, #2563eb, #1d4ed8 55%, #6d28d9); color: #fff; box-shadow: 0 10px 20px rgba(37,99,235,.28); }
    .btn.secondary { background: #fff; border: 1.5px solid #cbd5e1; color: #1e293b; }
    .btn { transition: transform .12s, filter .15s, box-shadow .15s; }
    .btn:hover { filter: brightness(1.06); transform: translateY(-1px); }
    .btn:active { transform: translateY(0); }
    .footer { margin: 18px 0 0; padding-top: 12px; border-top: 1px solid #e2e8f0; font-size: 12px; color: #64748b; }
    @media (max-width: 640px) { .page { padding: 14px; align-items: flex-start; } .card { padding: 24px 18px 20px; } }
  </style>
</head>
<body>
  <div class="page">
    <div class="card">
      <div class="brand">
        <div class="logo">API</div>
        <div>
          <h1>Сервис заметок</h1>
          <p class="subtitle">Задание 5 · интеграция программных модулей</p>
        </div>
      </div>
      <span class="badge-code">КИМ 09.02.07-5-2027 · вариант БУ · ПМ.02 (ИТС-31)</span>
      <p>Сервис читает заметки из базы данных и отдаёт их уже обработанными:
      заголовок склеивается с логином автора, содержание уходит без изменений,
      а дата переводится в формат ДД.ММ.ГГГГ.</p>

      <div class="endpoint"><span class="method">GET</span><code>/api/notes</code></div>

      <table>
        <thead><tr><th>Параметр</th><th>Что значит</th><th>Код при ошибке</th></tr></thead>
        <tbody>
          <tr><td><code class="param">id</code></td><td>номер одной заметки (необязательно)</td><td><span class="status s400">400</span></td></tr>
          <tr><td><code class="param">limit</code></td><td>предел числа записей (необязательно)</td><td><span class="status s400">400</span></td></tr>
          <tr><td>—</td><td>успешный ответ, в том числе <code>[]</code></td><td><span class="status s200">200</span></td></tr>
          <tr><td>—</td><td>внутренняя ошибка, тело как в приложении 2</td><td><span class="status s500">500</span></td></tr>
        </tbody>
      </table>

      <pre>{
  "id": 1,
  "title_user": "Конференция ИТ - user25",
  "content": "…",
  "formatted_date": "15.03.2027"
}</pre>

      <div class="links">
        <a class="btn primary" href="/api/notes">Открыть /api/notes</a>
        <a class="btn secondary" href="/api/health">Проверка сервиса</a>
      </div>
      <p class="footer">Подробно — в документации API (задание 6) и в коллекции Postman.</p>
    </div>
  </div>
</body>
</html>`;

const notesServer = http.createServer((req, res) => {
  try {
    if (req.method === 'OPTIONS') {
      res.writeHead(204, {
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Methods': 'GET, OPTIONS',
        'Access-Control-Allow-Headers': 'Content-Type, X-Simulate-Error',
      });
      return res.end();
    }

    const url = new URL(req.url, 'http://localhost');

    if (url.pathname === '/' && req.method === 'GET') {
      res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' });
      return res.end(HOME_PAGE);
    }

    if (url.pathname === '/api/health' && req.method === 'GET') {
      return sendJson(res, 200, { status: 'ok', service: 'notes-api' });
    }

    if (url.pathname !== '/api/notes') {
      return sendJson(res, 404, { error: 'Маршрут не существует' });
    }
    if (req.method !== 'GET') {
      return sendJson(res, 400, { error: 'Этот адрес работает только с методом GET' });
    }

    // Учебный крючок для теста на 500: без него ошибку БД снаружи не вызвать.
    if (url.searchParams.get('simulate_error') === '1' || req.headers['x-simulate-error'] === '1') {
      throw new Error('Ошибка подключения к базе данных');
    }

    const onlyId = intParam(url.searchParams.get('id'));
    const maxRows = intParam(url.searchParams.get('limit'));
    if (Number.isNaN(onlyId)) {
      return sendJson(res, 400, { error: 'Параметр id указан неверно: ожидается положительное целое число' });
    }
    if (Number.isNaN(maxRows)) {
      return sendJson(res, 400, { error: 'Параметр limit указан неверно: ожидается положительное целое число' });
    }

    const notes = fetchNotes(onlyId, maxRows === null ? 100 : maxRows);
    return sendJson(res, 200, notes);
  } catch (error) {
    console.error(error);
    return sendJson(res, 500, { error: 'Ошибка подключения к базе данных' });
  }
});

notesServer.listen(LISTEN_PORT, () => {
  console.log(`API запущено: http://localhost:${LISTEN_PORT}/api/notes`);
});
