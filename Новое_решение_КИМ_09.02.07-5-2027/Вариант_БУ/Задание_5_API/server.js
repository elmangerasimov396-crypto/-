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
