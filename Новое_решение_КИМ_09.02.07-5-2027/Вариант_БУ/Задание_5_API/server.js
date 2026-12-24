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

// Главная страница сервиса (GET /): тёмный градиентный дизайн — герой-блок
// с эндпоинтом, карточки полей ответа, таблица параметров и тёмная
// кодовая панель с примером JSON. Сам API (GET /api/notes) не меняется.
const HOME_PAGE = `<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Сервис заметок — API</title>
  <style>
    * { box-sizing: border-box; }
    body {
      margin: 0; min-height: 100vh; color: #eef2ff;
      font-family: "Segoe UI", Tahoma, Arial, sans-serif;
      background:
        radial-gradient(1000px 600px at 12% -10%, rgba(34,211,238,.30), transparent 60%),
        radial-gradient(900px 600px at 92% 0%, rgba(236,72,153,.24), transparent 55%),
        radial-gradient(850px 700px at 50% 112%, rgba(124,58,237,.32), transparent 60%),
        linear-gradient(160deg, #0b1026 0%, #172554 48%, #312e81 100%);
      background-attachment: fixed;
    }
    body::before {
      content: ""; position: fixed; inset: 0 0 auto 0; height: 6px; z-index: 20;
      background: linear-gradient(90deg, #06b6d4, #2563eb, #7c3aed, #ec4899, #06b6d4);
      background-size: 200% 100%;
      animation: stripMove 9s linear infinite;
    }
    body::after {
      content: ""; position: fixed; inset: 0; z-index: 0; pointer-events: none; opacity: .5;
      background-image: radial-gradient(rgba(255,255,255,.13) 1px, transparent 1.4px);
      background-size: 26px 26px;
    }
    @keyframes stripMove { from { background-position: 0% 0; } to { background-position: 200% 0; } }
    @keyframes rise { from { opacity: 0; transform: translateY(16px); } to { opacity: 1; transform: none; } }
    @media (prefers-reduced-motion: reduce) {
      body::before, .shell, .hero-art svg { animation: none; }
    }
    .page { position: relative; z-index: 1; display: flex; justify-content: center; padding: 36px 20px 46px; }
    .shell { width: 100%; max-width: 980px; display: grid; gap: 18px; animation: rise .5s ease both; }
    .panel {
      background: linear-gradient(160deg, rgba(255,255,255,.11), rgba(255,255,255,.05));
      border: 1px solid rgba(255,255,255,.17); border-radius: 22px;
      box-shadow: 0 24px 60px rgba(2,6,23,.45), inset 0 1px 0 rgba(255,255,255,.12);
      backdrop-filter: blur(10px); -webkit-backdrop-filter: blur(10px);
    }
    .hero { position: relative; overflow: hidden; padding: 30px 32px 26px; }
    .hero::after {
      content: "API"; position: absolute; right: 6px; bottom: -34px; z-index: 0; pointer-events: none;
      font-size: 132px; font-weight: 900; letter-spacing: 2px; color: rgba(255,255,255,.055);
    }
    .hero-art { width: 228px; flex: 0 0 auto; position: relative; z-index: 1; }
    .hero-art svg { width: 100%; height: auto; display: block; filter: drop-shadow(0 16px 26px rgba(2,6,23,.5)); animation: floatY 4.5s ease-in-out infinite alternate; }
    @keyframes floatY { from { transform: translateY(0); } to { transform: translateY(-8px); } }
    .stats { position: relative; display: flex; flex-wrap: wrap; gap: 10px; margin-top: 18px; }
    .stat {
      padding: 9px 15px; border-radius: 999px; font-size: 13px; color: #e0e7ff;
      background: rgba(255,255,255,.08); border: 1px solid rgba(255,255,255,.18);
    }
    .stat b { color: #67e8f9; font-weight: 900; margin-right: 5px; }
    .live-dot {
      display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-right: 7px; vertical-align: 1px;
      background: #34d399; box-shadow: 0 0 0 0 rgba(52,211,153,.55); animation: pulseDot 1.8s ease-out infinite;
    }
    @keyframes pulseDot {
      0% { box-shadow: 0 0 0 0 rgba(52,211,153,.55); }
      100% { box-shadow: 0 0 0 9px rgba(52,211,153,0); }
    }
    .hero::before {
      content: ""; position: absolute; width: 420px; height: 420px; border-radius: 50%;
      right: -140px; top: -180px; pointer-events: none;
      background: radial-gradient(circle, rgba(34,211,238,.35), transparent 65%);
    }
    .hero-top { position: relative; display: flex; justify-content: space-between; align-items: flex-start; gap: 18px; flex-wrap: wrap; }
    .brand { display: flex; gap: 16px; align-items: center; }
    .logo {
      width: 64px; height: 64px; border-radius: 19px; display: grid; place-items: center; flex: 0 0 auto;
      background: linear-gradient(135deg, #06b6d4, #2563eb 50%, #a855f7 85%);
      color: #fff; font-weight: 900; font-size: 20px; letter-spacing: .5px;
      box-shadow: 0 16px 34px rgba(37,99,235,.5), inset 0 1px 0 rgba(255,255,255,.4);
    }
    .eyebrow { font-size: 11px; font-weight: 800; letter-spacing: .16em; text-transform: uppercase; color: #a5b4fc; }
    h1 { margin: 3px 0 2px; font-size: 35px; line-height: 1.1; }
    @supports ((background-clip: text) or (-webkit-background-clip: text)) {
      h1 {
        background: linear-gradient(90deg, #ffffff, #a5f3fc 48%, #c4b5fd);
        -webkit-background-clip: text; background-clip: text; color: transparent;
      }
    }
    .subtitle { margin: 0; color: #c7d2fe; font-size: 14px; }
    .statuses { display: flex; gap: 8px; flex-wrap: wrap; }
    .chip {
      padding: 6px 12px; border-radius: 999px; font-size: 12px; font-weight: 800;
      border: 1px solid rgba(255,255,255,.22); background: rgba(255,255,255,.08); color: #e0e7ff;
    }
    .chip.ok { background: rgba(16,185,129,.22); border-color: rgba(52,211,153,.5); color: #a7f3d0; }
    .chip.warn { background: rgba(245,158,11,.20); border-color: rgba(251,191,36,.5); color: #fde68a; }
    .chip.err { background: rgba(239,68,68,.20); border-color: rgba(248,113,113,.5); color: #fecaca; }
    p.lead { position: relative; margin: 18px 0 0; font-size: 15.5px; line-height: 1.65; color: #e0e7ff; max-width: 760px; }
    .endpoint {
      position: relative; display: flex; flex-wrap: wrap; align-items: center; gap: 12px;
      margin-top: 20px; padding: 15px 18px; border-radius: 16px;
      background: rgba(2,6,23,.55); border: 1px solid rgba(165,243,252,.25);
      box-shadow: inset 0 1px 0 rgba(255,255,255,.08);
    }
    .method {
      background: linear-gradient(135deg, #059669, #10b981); color: #fff; font-weight: 900; font-size: 12px;
      letter-spacing: .06em; border-radius: 999px; padding: 6px 13px;
      box-shadow: 0 8px 18px rgba(16,185,129,.4), inset 0 1px 0 rgba(255,255,255,.35);
    }
    .endpoint code { color: #a5f3fc; font-family: Consolas, monospace; font-size: 16px; font-weight: 700; }
    .endpoint .hint { margin-left: auto; color: #94a3b8; font-size: 12.5px; }
    .features { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }
    .feature { position: relative; overflow: hidden; padding: 19px 20px; transition: transform .15s, box-shadow .15s; }
    .feature::before { content: ""; position: absolute; inset: 0 0 auto 0; height: 4px; background: linear-gradient(90deg, #06b6d4, #2563eb, #7c3aed); }
    .feature:nth-child(2)::before { background: linear-gradient(90deg, #ec4899, #f59e0b, #ef4444); }
    .feature:nth-child(3)::before { background: linear-gradient(90deg, #10b981, #06b6d4, #2563eb); }
    .feature:nth-child(2) .icon { background: linear-gradient(135deg, #ec4899, #f59e0b); }
    .feature:nth-child(3) .icon { background: linear-gradient(135deg, #10b981, #06b6d4); }
    .feature:hover { transform: translateY(-3px); box-shadow: 0 30px 60px rgba(2,6,23,.55); }
    .icon {
      width: 40px; height: 40px; border-radius: 12px; display: grid; place-items: center; margin-bottom: 11px;
      font-size: 19px; color: #fff; background: linear-gradient(135deg, rgba(6,182,212,.85), rgba(124,58,237,.85));
      box-shadow: inset 0 1px 0 rgba(255,255,255,.35);
    }
    .feature h3 { margin: 0 0 6px; font-size: 15px; font-family: Consolas, monospace; color: #a5f3fc; }
    .feature p { margin: 0; font-size: 13.5px; line-height: 1.55; color: #c7d2fe; }
    .table-panel { padding: 8px 20px 14px; }
    table { width: 100%; border-collapse: separate; border-spacing: 0; font-size: 13.5px; }
    th, td { padding: 11px 10px; text-align: left; }
    th { color: #bfdbfe; font-size: 11.5px; text-transform: uppercase; letter-spacing: .09em; border-bottom: 1px solid rgba(255,255,255,.16); }
    td { color: #e0e7ff; border-bottom: 1px solid rgba(255,255,255,.08); }
    tbody tr:last-child td { border-bottom: 0; }
    tbody tr { transition: background .12s; }
    tbody tr:hover { background: rgba(255,255,255,.05); }
    code.param {
      background: rgba(34,211,238,.14); color: #67e8f9; border: 1px solid rgba(103,232,249,.35);
      border-radius: 7px; padding: 1px 7px; font-family: Consolas, monospace; font-size: 12.5px; font-weight: 700;
    }
    .status { display: inline-block; padding: 2px 10px; border-radius: 999px; font-size: 11.5px; font-weight: 800; }
    .s200 { background: rgba(16,185,129,.22); color: #6ee7b7; } .s400 { background: rgba(245,158,11,.22); color: #fcd34d; } .s500 { background: rgba(239,68,68,.22); color: #fca5a5; }
    .code-panel { overflow: hidden; border-radius: 22px; background: #050816; border: 1px solid rgba(255,255,255,.16); box-shadow: 0 24px 60px rgba(2,6,23,.5); }
    .code-head {
      display: flex; align-items: center; gap: 12px; padding: 12px 18px;
      border-bottom: 1px solid rgba(255,255,255,.09); color: #94a3b8;
      font-family: Consolas, monospace; font-size: 12.5px;
    }
    .dots { display: inline-flex; gap: 7px; }
    .dots i { width: 11px; height: 11px; border-radius: 50%; display: inline-block; }
    .dots i:nth-child(1) { background: #f87171; } .dots i:nth-child(2) { background: #fbbf24; } .dots i:nth-child(3) { background: #34d399; }
    pre { margin: 0; padding: 18px 20px; overflow-x: auto; font-family: Consolas, monospace; font-size: 13.5px; line-height: 1.6; color: #e2e8f0; }
    pre .k { color: #67e8f9; } pre .s { color: #86efac; } pre .n { color: #f9a8d4; }
    .links { display: flex; flex-wrap: wrap; gap: 12px; }
    .btn {
      display: inline-block; text-decoration: none; font-weight: 800; font-size: 14.5px;
      border-radius: 14px; padding: 13px 20px; transition: transform .13s, box-shadow .15s, filter .15s;
    }
    .btn.primary {
      background: linear-gradient(90deg, #06b6d4, #2563eb 55%, #7c3aed); color: #fff;
      box-shadow: 0 14px 30px rgba(37,99,235,.45), inset 0 1px 0 rgba(255,255,255,.3);
    }
    .btn.secondary {
      background: rgba(255,255,255,.08); border: 1px solid rgba(255,255,255,.3); color: #eef2ff;
    }
    .btn:hover { transform: translateY(-2px); filter: brightness(1.08); }
    .btn:active { transform: translateY(0); }
    .footer { margin: 2px 0 0; text-align: center; font-size: 13px; color: #a5b4fc; }
    @media (max-width: 760px) {
      .features { grid-template-columns: 1fr; }
      .hero { padding: 24px 20px 20px; }
      h1 { font-size: 28px; }
      .page { padding: 22px 14px 34px; }
      .endpoint .hint { margin-left: 0; }
      .hero-art { display: none; }
    }
  </style>
</head>
<body>
  <div class="page">
    <main class="shell">
      <section class="panel hero">
        <div class="hero-top">
          <div class="brand">
            <div class="logo">API</div>
            <div>
              <div class="eyebrow">КИМ 09.02.07-5-2027 · вариант БУ · ПМ.02 (ИТС-31)</div>
              <h1>Сервис заметок</h1>
              <p class="subtitle">Задание 5 · интеграция программных модулей</p>
            </div>
          </div>
          <div class="hero-art" aria-hidden="true">
            <svg viewBox="0 0 240 150" xmlns="http://www.w3.org/2000/svg">
              <defs>
                <linearGradient id="artG1" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#06b6d4"/><stop offset="1" stop-color="#2563eb"/></linearGradient>
                <linearGradient id="artG2" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#7c3aed"/><stop offset="1" stop-color="#ec4899"/></linearGradient>
                <linearGradient id="artG3" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#10b981"/><stop offset="1" stop-color="#06b6d4"/></linearGradient>
              </defs>
              <path d="M74 80 L142 52 L198 86" fill="none" stroke="#a5b4fc" stroke-width="2" stroke-dasharray="5 4" opacity=".75"/>
              <rect x="16" y="44" width="112" height="76" rx="12" fill="url(#artG1)"/>
              <rect x="28" y="58" width="74" height="8" rx="4" fill="#ffffff" opacity=".9"/>
              <rect x="28" y="74" width="92" height="6" rx="3" fill="#ffffff" opacity=".55"/>
              <rect x="28" y="86" width="84" height="6" rx="3" fill="#ffffff" opacity=".55"/>
              <rect x="28" y="98" width="56" height="6" rx="3" fill="#ffffff" opacity=".4"/>
              <rect x="118" y="16" width="104" height="70" rx="12" fill="url(#artG2)"/>
              <text x="170" y="58" text-anchor="middle" font-family="Segoe UI, Arial" font-size="18" font-weight="800" fill="#ffffff">GET</text>
              <rect x="136" y="68" width="68" height="7" rx="3.5" fill="#ffffff" opacity=".8"/>
              <rect x="86" y="94" width="120" height="44" rx="12" fill="url(#artG3)"/>
              <circle cx="108" cy="116" r="8" fill="#ffffff" opacity=".92"/>
              <rect x="124" y="109" width="66" height="7" rx="3.5" fill="#ffffff" opacity=".88"/>
              <rect x="124" y="121" width="44" height="6" rx="3" fill="#ffffff" opacity=".6"/>
            </svg>
          </div>
          <div class="statuses">
            <span class="chip ok">200 · OK</span><span class="chip warn">400</span><span class="chip err">500</span>
          </div>
        </div>
        <p class="lead">Сервис читает заметки из базы данных и отдаёт их уже обработанными:
        заголовок склеивается с логином автора, содержание уходит без изменений,
        а дата переводится в формат ДД.ММ.ГГГГ.</p>
        <div class="stats"><span class="stat"><b>1</b>эндпоинт</span><span class="stat"><b>4</b>поля в ответе</span><span class="stat"><b>200 · 400 · 500</b>коды ответов</span></div>
        <div class="endpoint"><span class="method">GET</span><code>/api/notes</code><span class="hint"><span class="live-dot"></span>JSON · без авторизации</span></div>
      </section>

      <section class="features">
        <article class="panel feature">
          <span class="icon">✎</span>
          <h3>title_user</h3>
          <p>Заголовок заметки, склеенный с логином автора через дефис.</p>
        </article>
        <article class="panel feature">
          <span class="icon">▤</span>
          <h3>content</h3>
          <p>Содержание заметки передаётся клиенту без изменений.</p>
        </article>
        <article class="panel feature">
          <span class="icon">◷</span>
          <h3>formatted_date</h3>
          <p>Дата создания, переведённая в формат ДД.ММ.ГГГГ.</p>
        </article>
      </section>

      <section class="panel table-panel">
        <table>
          <thead><tr><th>Параметр</th><th>Что значит</th><th>Код при ошибке</th></tr></thead>
          <tbody>
            <tr><td><code class="param">id</code></td><td>номер одной заметки (необязательно)</td><td><span class="status s400">400</span></td></tr>
            <tr><td><code class="param">limit</code></td><td>предел числа записей (необязательно)</td><td><span class="status s400">400</span></td></tr>
            <tr><td>—</td><td>успешный ответ, в том числе <code>[]</code></td><td><span class="status s200">200</span></td></tr>
            <tr><td>—</td><td>внутренняя ошибка, тело как в приложении 2</td><td><span class="status s500">500</span></td></tr>
          </tbody>
        </table>
      </section>

      <section class="code-panel">
        <div class="code-head"><span class="dots"><i></i><i></i><i></i></span><span>Пример ответа · GET /api/notes?id=1</span></div>
        <pre>{
  <span class="k">"id"</span>: <span class="n">1</span>,
  <span class="k">"title_user"</span>: <span class="s">"Конференция ИТ - user25"</span>,
  <span class="k">"content"</span>: <span class="s">"…"</span>,
  <span class="k">"formatted_date"</span>: <span class="s">"15.03.2027"</span>
}</pre>
      </section>

      <div class="links">
        <a class="btn primary" href="/api/notes">Открыть /api/notes</a>
        <a class="btn secondary" href="/api/health">Проверка сервиса</a>
      </div>
      <p class="footer">Подробно — в документации API (задание 6) и в коллекции Postman.</p>
    </main>
  </div>
</body>
</html>`;

// Страница списка заметок для браузера: тот же /api/notes, но когда клиент
// просит HTML (открыли адрес в браузере), показываем список в виде
// оформленного JSON — ключи синим, строки розовым, числа зелёным, тексты
// заметок настоящие из базы. Для программ (fetch, Postman, curl) ответ
// остаётся прежним JSON — там Accept не содержит text/html.
const NOTES_CSS = `
    * { box-sizing: border-box; }
    body { margin: 0; font-family: "Segoe UI", Tahoma, Arial, sans-serif; color: #111827; background: #ffffff; }
    .topbar {
      position: sticky; top: 0; z-index: 5; display: flex; align-items: center; gap: 12px;
      padding: 12px 20px; background: rgba(255,255,255,.94); border-bottom: 1px solid #e5e7eb;
      backdrop-filter: blur(8px); -webkit-backdrop-filter: blur(8px);
    }
    .method { background: #059669; color: #fff; font-weight: 800; font-size: 12px; letter-spacing: .05em; border-radius: 7px; padding: 4px 10px; }
    .path { font-family: Consolas, monospace; font-weight: 700; color: #111827; font-size: 15px; }
    .count { margin-left: auto; color: #6b7280; font-size: 13px; white-space: nowrap; }
    .toolbar {
      display: flex; align-items: center; gap: 22px; padding: 10px 20px 0;
      border-bottom: 1px solid #eef0f3; font-size: 13.5px; color: #4b5563;
    }
    .toolbar .tab { padding-bottom: 9px; }
    .toolbar .tab.active { color: #2563eb; font-weight: 800; border-bottom: 2px solid #2563eb; margin-bottom: -1px; }
    .toolbar .back { margin-left: auto; color: #2563eb; font-weight: 700; text-decoration: none; padding-bottom: 8px; }
    .toolbar .back:hover { text-decoration: underline; }
    main { max-width: 1020px; margin: 0 auto; padding: 6px 20px 42px; }
    .note { padding: 15px 2px 13px; border-bottom: 1px solid #e5e7eb; }
    .note-head { display: flex; align-items: baseline; gap: 8px; font-family: Consolas, monospace; font-size: 14px; }
    .idx { color: #1d4ed8; font-weight: 800; }
    .brace { color: #6b7280; }
    .note-id { margin-left: auto; font-size: 12px; color: #9ca3af; }
    .row {
      display: grid; grid-template-columns: 182px 1fr; gap: 14px;
      padding: 3px 0 3px 28px; font-family: Consolas, monospace; font-size: 14.5px; line-height: 1.55;
    }
    .k { color: #1d4ed8; font-weight: 700; }
    .v.str { color: #c2255c; overflow-wrap: anywhere; }
    .v.num { color: #087f23; font-weight: 700; }
    .note-foot { padding-left: 28px; color: #6b7280; font-family: Consolas, monospace; font-size: 14px; }
    .empty { text-align: center; padding: 72px 0; color: #6b7280; }
    .empty-code { font-family: Consolas, monospace; font-size: 36px; color: #111827; }
    @media (max-width: 640px) {
      .row { grid-template-columns: 1fr; gap: 1px; padding-left: 14px; }
      .toolbar { gap: 14px; font-size: 12.5px; }
    }
`;

const ERROR_CSS = `
    * { box-sizing: border-box; }
    body {
      margin: 0; min-height: 100vh; display: grid; place-items: center; padding: 24px;
      font-family: "Segoe UI", Tahoma, Arial, sans-serif; background: #ffffff; color: #111827;
    }
    .card { text-align: center; max-width: 520px; }
    .status { font-size: 56px; font-weight: 900; color: #dc2626; line-height: 1; }
    .msg { color: #374151; font-size: 15px; }
    pre {
      text-align: left; background: #fff1f2; border: 1px solid #fecdd3; border-radius: 12px;
      padding: 13px 16px; overflow-x: auto; font-family: Consolas, monospace; font-size: 13px; color: #be123c;
    }
    a { color: #2563eb; font-weight: 700; text-decoration: none; }
    a:hover { text-decoration: underline; }
`;

function wantsHtml(req) {
  return String(req.headers.accept || '').includes('text/html');
}

function escHtml(value) {
  return String(value === null || value === undefined ? '' : value)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function sendHtmlError(res, status, message) {
  res.writeHead(status, {
    'Content-Type': 'text/html; charset=utf-8',
    'Cache-Control': 'no-store',
    'Access-Control-Allow-Origin': '*',
  });
  return res.end(`<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${status} — ошибка API</title>
  <style>${ERROR_CSS}</style>
</head>
<body>
  <main class="card">
    <div class="status">${status}</div>
    <p class="msg">Сервис заметок не выполнил запрос</p>
    <pre>${escHtml(JSON.stringify({ error: message }))}</pre>
    <a href="/">На главную страницу сервиса</a>
  </main>
</body>
</html>`);
}

function renderNotesHtml(notes) {
  const rows = notes.map((note, i) => `
      <section class="note">
        <div class="note-head"><span class="idx">${i}:</span><span class="brace">{</span><span class="note-id">id ${escHtml(note.id)}</span></div>
        <div class="row"><span class="k">id</span><span class="v num">${escHtml(note.id)}</span></div>
        <div class="row"><span class="k">title_user</span><span class="v str">${escHtml(JSON.stringify(note.title_user))}</span></div>
        <div class="row"><span class="k">content</span><span class="v str">${escHtml(JSON.stringify(note.content))}</span></div>
        <div class="row"><span class="k">formatted_date</span><span class="v str">${escHtml(JSON.stringify(note.formatted_date))}</span></div>
        <div class="note-foot">}</div>
      </section>`).join('');
  const list = notes.length
    ? rows
    : `<div class="empty"><div class="empty-code">[]</div><p>Ничего не найдено</p></div>`;
  return `<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>GET /api/notes — заметки</title>
  <style>${NOTES_CSS}</style>
</head>
<body>
  <header class="topbar">
    <span class="method">GET</span><span class="path">/api/notes</span>
    <span class="count">всего: ${notes.length}</span>
  </header>
  <div class="toolbar">
    <span class="tab active">JSON</span><span class="tab">Необработанные данные</span><span class="tab">Заголовки</span>
    <a class="back" href="/">На главную</a>
  </div>
  <main>${list}
  </main>
</body>
</html>`;
}

const notesServer = http.createServer((req, res) => {
  let browserHtml = false;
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
    browserHtml = wantsHtml(req);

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
      return browserHtml
        ? sendHtmlError(res, 400, 'Параметр id указан неверно: ожидается положительное целое число')
        : sendJson(res, 400, { error: 'Параметр id указан неверно: ожидается положительное целое число' });
    }
    if (Number.isNaN(maxRows)) {
      return browserHtml
        ? sendHtmlError(res, 400, 'Параметр limit указан неверно: ожидается положительное целое число')
        : sendJson(res, 400, { error: 'Параметр limit указан неверно: ожидается положительное целое число' });
    }

    const notes = fetchNotes(onlyId, maxRows === null ? 100 : maxRows);
    if (browserHtml) {
      res.writeHead(200, {
        'Content-Type': 'text/html; charset=utf-8',
        'Cache-Control': 'no-store',
        'Access-Control-Allow-Origin': '*',
      });
      return res.end(renderNotesHtml(notes));
    }
    return sendJson(res, 200, notes);
  } catch (error) {
    console.error(error);
    return browserHtml
      ? sendHtmlError(res, 500, 'Ошибка подключения к базе данных')
      : sendJson(res, 500, { error: 'Ошибка подключения к базе данных' });
  }
});

notesServer.listen(LISTEN_PORT, () => {
  console.log(`API запущено: http://localhost:${LISTEN_PORT}/api/notes`);
});
