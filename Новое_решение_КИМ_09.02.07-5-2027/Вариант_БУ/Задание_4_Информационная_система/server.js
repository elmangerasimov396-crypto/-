// Задание 4. Вход в систему: проверка пароля, пазл-капча, блокировка, админка.
// Старт: node server.js  (http://localhost:3107, порт можно сменить через PORT)
'use strict';

const http = require('http');
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const { DatabaseSync } = require('node:sqlite');

const LISTEN_PORT = Number(process.env.PORT || 3107);
const APP_ROOT = __dirname;
const STATIC_DIR = path.join(APP_ROOT, 'public');
const DB_FILE = path.join(APP_ROOT, 'data', 'app.db');
const BLOCK_AFTER = 3;                 // подряд идущих ошибок до блокировки
const TILE_ORDER_OK = [1, 2, 3, 4];    // правильное положение фрагментов

fs.mkdirSync(path.dirname(DB_FILE), { recursive: true });
const store = new DatabaseSync(DB_FILE);
store.exec(`
CREATE TABLE IF NOT EXISTS accounts (
  account_id  INTEGER PRIMARY KEY AUTOINCREMENT,
  login_name  TEXT NOT NULL UNIQUE,
  secret_hash TEXT NOT NULL,
  account_role TEXT NOT NULL DEFAULT 'user' CHECK (account_role IN ('admin', 'user')),
  locked_flag INTEGER NOT NULL DEFAULT 0,
  wrong_tries INTEGER NOT NULL DEFAULT 0,
  enrolled_at TEXT NOT NULL DEFAULT (datetime('now'))
);
`);

// Пароль не лежит в базе открытым текстом: хранится ссылка вида «соль:хэш(scrypt)».
function digestSecret(plainText, saltHex) {
  const salt = saltHex || crypto.randomBytes(16).toString('hex');
  return salt + ':' + crypto.scryptSync(plainText, salt, 64).toString('hex');
}

function secretMatches(plainText, storedValue) {
  const parts = String(storedValue).split(':');
  if (parts.length !== 2) return false;
  const expected = Buffer.from(parts[1], 'hex');
  const actual = crypto.scryptSync(plainText, parts[0], 64);
  return actual.length === expected.length && crypto.timingSafeEqual(actual, expected);
}

function seedAccount(login, password, role) {
  const existing = store.prepare('SELECT account_id FROM accounts WHERE login_name = ?').get(login);
  if (!existing) {
    store.prepare('INSERT INTO accounts (login_name, secret_hash, account_role) VALUES (?, ?, ?)')
      .run(login, digestSecret(password), role);
  }
}

// Стартовые записи (придуманы для этого варианта, в ТЗ они не заданы).
seedAccount('director', 'Director27', 'admin');
seedAccount('petrov', 'Petrov27', 'user');
seedAccount('smirnova', 'Smirnova27', 'user');

const liveSessions = new Map();   // sid -> { accountId, expiresAt }
const puzzlePasses = new Map();   // token -> { login, expiresAt }
const PUBLIC_FIELDS = 'account_id, login_name, account_role, locked_flag, wrong_tries, enrolled_at';

function sendJson(res, status, payload, extraHeaders) {
  const body = JSON.stringify(payload);
  res.writeHead(status, Object.assign({
    'Content-Type': 'application/json; charset=utf-8',
    'Content-Length': Buffer.byteLength(body),
    'Cache-Control': 'no-store',
  }, extraHeaders || {}));
  res.end(body);
}

function readJsonBody(req) {
  return new Promise((resolve, reject) => {
    let chunks = '';
    req.on('data', (chunk) => {
      chunks += chunk;
      if (chunks.length > 1_000_000) {
        reject(new Error('Тело запроса слишком большое'));
        req.destroy();
      }
    });
    req.on('end', () => {
      if (!chunks) return resolve({});
      try { resolve(JSON.parse(chunks)); }
      catch (_err) { reject(new Error('Некорректный JSON в запросе')); }
    });
    req.on('error', reject);
  });
}

function readCookies(req) {
  const jar = {};
  for (const piece of String(req.headers.cookie || '').split(';')) {
    const eq = piece.indexOf('=');
    if (eq > 0) jar[piece.slice(0, eq).trim()] = decodeURIComponent(piece.slice(eq + 1).trim());
  }
  return jar;
}

function sessionAccount(req) {
  const sid = readCookies(req).sid;
  const session = sid && liveSessions.get(sid);
  if (!session) return null;
  if (session.expiresAt < Date.now()) {
    liveSessions.delete(sid);
    return null;
  }
  return store.prepare(`SELECT ${PUBLIC_FIELDS} FROM accounts WHERE account_id = ?`)
    .get(session.accountId) || null;
}

function requireSession(req, res) {
  const account = sessionAccount(req);
  if (!account) {
    sendJson(res, 401, { error: 'Сначала войдите в систему' });
    return null;
  }
  return account;
}

function requireAdministrator(req, res) {
  const account = requireSession(req, res);
  if (!account) return null;
  if (account.account_role !== 'admin') {
    sendJson(res, 403, { error: 'Этот раздел доступен только администратору' });
    return null;
  }
  return account;
}

// Одна неудачная попытка для существующей записи; на третьей подряд блокируем вход.
function registerWrongTry(account) {
  if (!account) return { lockedNow: false, tries: 0 };
  const tries = Number(account.wrong_tries) + 1;
  const lockedNow = tries >= BLOCK_AFTER;
  store.prepare('UPDATE accounts SET wrong_tries = ?, locked_flag = ? WHERE account_id = ?')
    .run(tries, lockedNow ? 1 : 0, account.account_id);
  return { lockedNow, tries };
}

function findByLogin(login) {
  return store.prepare('SELECT * FROM accounts WHERE login_name = ?').get(login) || null;
}

const MIME_TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.svg': 'image/svg+xml',
  '.json': 'application/json; charset=utf-8',
  '.ico': 'image/x-icon',
};

function serveStaticFile(res, urlPath) {
  const relative = urlPath === '/' ? '/index.html' : decodeURIComponent(urlPath);
  const absolute = path.normalize(path.join(STATIC_DIR, relative));
  if (!absolute.startsWith(STATIC_DIR)) {
    res.writeHead(403);
    return res.end('Forbidden');
  }
  fs.readFile(absolute, (err, bytes) => {
    if (err) {
      res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
      return res.end('Не найдено');
    }
    const type = MIME_TYPES[path.extname(absolute).toLowerCase()] || 'application/octet-stream';
    res.writeHead(200, { 'Content-Type': type });
    res.end(bytes);
  });
}

// Дословные формулировки из технического задания (не редактируются).
const MSG_BAD_CREDENTIALS = 'Вы ввели неверный логин или пароль. Пожалуйста проверьте ещё раз введенные данные';
const MSG_WELCOME = 'Вы успешно авторизовались';
const MSG_LOCKED = 'Вы заблокированы. Обратитесь к администратору';

const webServer = http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://localhost');
  const route = url.pathname;

  try {
    if (route === '/api/health' && req.method === 'GET') {
      return sendJson(res, 200, { status: 'ok', service: 'auth-app' });
    }

    // --- сверка пазла: верный порядок открывает одноразовый пропуск ко входу ---
    if (route === '/api/captcha' && req.method === 'POST') {
      const body = await readJsonBody(req);
      const login = String(body.login || '').trim();
      const tiles = Array.isArray(body.order) ? body.order.map(Number) : [];
      if (!login) {
        return sendJson(res, 400, { ok: false, message: 'Укажите логин: сервер считает ошибки именно по нему' });
      }
      const account = findByLogin(login);
      if (account && Number(account.locked_flag) === 1) {
        return sendJson(res, 403, { ok: false, blocked: true, message: MSG_LOCKED });
      }
      const assembled = tiles.length === TILE_ORDER_OK.length
        && tiles.every((tile, index) => tile === TILE_ORDER_OK[index]);
      if (!assembled) {
        const outcome = registerWrongTry(account);
        if (outcome.lockedNow) {
          return sendJson(res, 403, { ok: false, blocked: true, message: MSG_LOCKED });
        }
        const left = BLOCK_AFTER - outcome.tries;
        return sendJson(res, 400, { ok: false, message: `Картинка собрана неправильно. Осталось попыток: ${left}` });
      }
      const passToken = crypto.randomUUID();
      puzzlePasses.set(passToken, { login, expiresAt: Date.now() + 5 * 60 * 1000 });
      return sendJson(res, 200, { ok: true, token: passToken, message: 'Расположение фрагментов верное' });
    }

    // --- вход по логину и паролю (пропуск после пазла уже получен и не истёк) ---
    if (route === '/api/login' && req.method === 'POST') {
      const body = await readJsonBody(req);
      const login = String(body.login || '').trim();
      const password = String(body.password || '');
      const passToken = String(body.captchaToken || '');
      if (!login || !password) {
        return sendJson(res, 400, { ok: false, message: 'Логин и пароль нужно заполнить оба' });
      }
      const pass = puzzlePasses.get(passToken);
      if (!pass || pass.login !== login || pass.expiresAt < Date.now()) {
        return sendJson(res, 400, { ok: false, message: 'Проверка картинкой не выполнена или устарела — соберите пазл заново' });
      }
      puzzlePasses.delete(passToken);

      const account = findByLogin(login);
      if (!account) {
        return sendJson(res, 401, { ok: false, message: MSG_BAD_CREDENTIALS });
      }
      if (Number(account.locked_flag) === 1) {
        return sendJson(res, 403, { ok: false, blocked: true, message: MSG_LOCKED });
      }
      if (!secretMatches(password, account.secret_hash)) {
        const outcome = registerWrongTry(account);
        if (outcome.lockedNow) {
          return sendJson(res, 403, { ok: false, blocked: true, message: MSG_LOCKED });
        }
        return sendJson(res, 401, { ok: false, message: MSG_BAD_CREDENTIALS });
      }

      store.prepare('UPDATE accounts SET wrong_tries = 0 WHERE account_id = ?').run(account.account_id);
      const sid = crypto.randomUUID();
      liveSessions.set(sid, { accountId: account.account_id, expiresAt: Date.now() + 8 * 3600_000 });
      return sendJson(res, 200, {
        ok: true,
        message: MSG_WELCOME,
        role: account.account_role,
        redirect: account.account_role === 'admin' ? '/admin.html' : '/user.html',
      }, { 'Set-Cookie': `sid=${sid}; HttpOnly; Path=/; SameSite=Lax` });
    }

    if (route === '/api/logout' && req.method === 'POST') {
      const sid = readCookies(req).sid;
      if (sid) liveSessions.delete(sid);
      return sendJson(res, 200, { ok: true }, { 'Set-Cookie': 'sid=; HttpOnly; Path=/; Max-Age=0' });
    }

    if (route === '/api/me' && req.method === 'GET') {
      const account = requireSession(req, res);
      if (!account) return;
      return sendJson(res, 200, { id: account.account_id, login: account.login_name, role: account.account_role });
    }

    // --- панель администратора: список и создание записей ---
    if (route === '/api/users' && req.method === 'GET') {
      if (!requireAdministrator(req, res)) return;
      const accounts = store.prepare(`SELECT ${PUBLIC_FIELDS} FROM accounts ORDER BY account_id`).all();
      return sendJson(res, 200, accounts);
    }

    if (route === '/api/users' && req.method === 'POST') {
      if (!requireAdministrator(req, res)) return;
      const body = await readJsonBody(req);
      const login = String(body.login || '').trim();
      const password = String(body.password || '');
      const role = body.role === 'admin' ? 'admin' : 'user';
      if (!login || !password) {
        return sendJson(res, 400, { error: 'Для новой записи нужны и логин, и пароль' });
      }
      if (findByLogin(login)) {
        return sendJson(res, 409, { error: 'Логин уже занят: выберите другой' });
      }
      const inserted = store.prepare(
        'INSERT INTO accounts (login_name, secret_hash, account_role) VALUES (?, ?, ?)')
        .run(login, digestSecret(password), role);
      return sendJson(res, 201, { id: Number(inserted.lastInsertRowid), login, role });
    }

    const accountRoute = route.match(/^\/api\/users\/(\d+)(\/unlock)?$/);
    if (accountRoute) {
      if (!requireAdministrator(req, res)) return;
      const targetId = Number(accountRoute[1]);
      const target = store.prepare('SELECT * FROM accounts WHERE account_id = ?').get(targetId);
      if (!target) {
        return sendJson(res, 404, { error: 'Такой учётной записи нет' });
      }

      if (accountRoute[2] === '/unlock' && req.method === 'POST') {
        store.prepare('UPDATE accounts SET locked_flag = 0, wrong_tries = 0 WHERE account_id = ?').run(targetId);
        return sendJson(res, 200, { ok: true, message: 'Блокировка снята' });
      }

      if (req.method === 'PUT') {
        const body = await readJsonBody(req);
        const assignments = [];
        const values = [];

        if (body.login !== undefined) {
          const newLogin = String(body.login).trim();
          if (!newLogin) {
            return sendJson(res, 400, { error: 'Новый логин не может быть пустым' });
          }
          const clash = store.prepare(
            'SELECT account_id FROM accounts WHERE login_name = ? AND account_id <> ?')
            .get(newLogin, targetId);
          if (clash) {
            return sendJson(res, 409, { error: 'Логин уже занят: выберите другой' });
          }
          assignments.push('login_name = ?');
          values.push(newLogin);
        }
        if (body.role !== undefined) {
          assignments.push('account_role = ?');
          values.push(body.role === 'admin' ? 'admin' : 'user');
        }
        if (body.password) {
          assignments.push('secret_hash = ?');
          values.push(digestSecret(String(body.password)));
        }
        if (body.is_blocked !== undefined) {
          const lock = body.is_blocked ? 1 : 0;
          assignments.push('locked_flag = ?');
          values.push(lock);
          if (!lock) assignments.push('wrong_tries = 0');
        }
        if (!assignments.length) {
          return sendJson(res, 400, { error: 'Нечего изменять: данные не переданы' });
        }
        values.push(targetId);
        store.prepare(`UPDATE accounts SET ${assignments.join(', ')} WHERE account_id = ?`).run(...values);
        const updated = store.prepare(`SELECT ${PUBLIC_FIELDS} FROM accounts WHERE account_id = ?`).get(targetId);
        return sendJson(res, 200, updated);
      }
    }

    if (route.startsWith('/api/')) {
      return sendJson(res, 404, { error: 'Такого адреса в API нет' });
    }

    return serveStaticFile(res, route);
  } catch (error) {
    console.error(error);
    return sendJson(res, 500, { error: 'Сервер не смог обработать запрос', details: String(error.message || error) });
  }
});

webServer.listen(LISTEN_PORT, () => {
  console.log(`Приложение запущено: http://localhost:${LISTEN_PORT}`);
  console.log('Администратор: director / Director27; пользователь: petrov / Petrov27');
});
