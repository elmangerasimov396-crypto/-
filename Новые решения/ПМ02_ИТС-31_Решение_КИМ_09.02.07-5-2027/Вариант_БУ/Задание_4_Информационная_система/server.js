// Задание 4. Информационная система: авторизация, пазл-капча, блокировка, админ-панель.
// Запуск: node server.js  (по умолчанию http://localhost:3100)
"use strict";

const http = require("http");
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");
const { DatabaseSync } = require("node:sqlite");

const PORT = Number(process.env.PORT || 3100);
const ROOT = __dirname;
const PUBLIC = path.join(ROOT, "public");
const DATA_DIR = path.join(ROOT, "data");
const DB_PATH = path.join(DATA_DIR, "app.db");
const MAX_ATTEMPTS = 3;
const CAPTCHA_ORDER = [1, 2, 3, 4];

fs.mkdirSync(DATA_DIR, { recursive: true });
const db = new DatabaseSync(DB_PATH);
db.exec(`
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  login TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  role TEXT NOT NULL DEFAULT 'user' CHECK(role IN ('admin','user')),
  is_blocked INTEGER NOT NULL DEFAULT 0,
  failed_attempts INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
`);

function hashPassword(password, salt) {
  salt = salt || crypto.randomBytes(16).toString("hex");
  const hash = crypto.scryptSync(password, salt, 64).toString("hex");
  return salt + ":" + hash;
}
function verifyPassword(password, stored) {
  const [salt, hash] = String(stored).split(":");
  if (!salt || !hash) return false;
  const calc = crypto.scryptSync(password, salt, 64);
  const orig = Buffer.from(hash, "hex");
  return calc.length === orig.length && crypto.timingSafeEqual(calc, orig);
}
function ensureUser(login, password, role) {
  const row = db.prepare("SELECT id FROM users WHERE login = ?").get(login);
  if (!row) {
    db.prepare(
      "INSERT INTO users (login, password_hash, role) VALUES (?, ?, ?)",
    ).run(login, hashPassword(password), role);
  }
}
ensureUser("admin", "admin123", "admin");
ensureUser("user", "user123", "user");
ensureUser("operator", "operator123", "user");

const sessions = new Map(); // sid -> {userId, expires}
const captchaTokens = new Map(); // token -> {login, expires}

function json(res, status, obj, headers) {
  const body = JSON.stringify(obj);
  res.writeHead(
    status,
    Object.assign(
      {
        "Content-Type": "application/json; charset=utf-8",
        "Content-Length": Buffer.byteLength(body),
        "Cache-Control": "no-store",
      },
      headers || {},
    ),
  );
  res.end(body);
}
function readBody(req) {
  return new Promise((resolve, reject) => {
    let data = "";
    req.on("data", (c) => {
      data += c;
      if (data.length > 1e6) {
        reject(new Error("Слишком большой запрос"));
        req.destroy();
      }
    });
    req.on("end", () => {
      if (!data) return resolve({});
      try {
        resolve(JSON.parse(data));
      } catch (e) {
        reject(new Error("Некорректный JSON"));
      }
    });
    req.on("error", reject);
  });
}
function parseCookies(req) {
  const out = {};
  const raw = req.headers.cookie || "";
  raw.split(";").forEach((p) => {
    const i = p.indexOf("=");
    if (i > 0)
      out[p.slice(0, i).trim()] = decodeURIComponent(p.slice(i + 1).trim());
  });
  return out;
}
function currentUser(req) {
  const sid = parseCookies(req).sid;
  if (!sid) return null;
  const s = sessions.get(sid);
  if (!s || s.expires < Date.now()) {
    sessions.delete(sid);
    return null;
  }
  const u = db
    .prepare(
      "SELECT id, login, role, is_blocked, failed_attempts, created_at FROM users WHERE id = ?",
    )
    .get(s.userId);
  return u || null;
}
function requireAdmin(req, res) {
  const u = currentUser(req);
  if (!u) {
    json(res, 401, { error: "Требуется авторизация" });
    return null;
  }
  if (u.role !== "admin") {
    json(res, 403, { error: "Доступ разрешён только администратору" });
    return null;
  }
  return u;
}
function registerFailure(user) {
  if (!user) return { blocked: false, attempts: 0 };
  const attempts = Number(user.failed_attempts) + 1;
  const blocked = attempts >= MAX_ATTEMPTS;
  db.prepare(
    "UPDATE users SET failed_attempts = ?, is_blocked = ? WHERE id = ?",
  ).run(attempts, blocked ? 1 : 0, user.id);
  return { blocked, attempts };
}

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".svg": "image/svg+xml",
  ".json": "application/json; charset=utf-8",
  ".ico": "image/x-icon",
};
function serveStatic(req, res, pathname) {
  let rel = pathname === "/" ? "/index.html" : pathname;
  rel = decodeURIComponent(rel);
  const file = path.normalize(path.join(PUBLIC, rel));
  if (!file.startsWith(PUBLIC)) {
    res.writeHead(403);
    return res.end("Forbidden");
  }
  fs.readFile(file, (err, data) => {
    if (err) {
      res.writeHead(404, { "Content-Type": "text/plain; charset=utf-8" });
      return res.end("Не найдено");
    }
    res.writeHead(200, {
      "Content-Type":
        MIME[path.extname(file).toLowerCase()] || "application/octet-stream",
    });
    res.end(data);
  });
}

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, "http://localhost");
  const pathname = url.pathname;
  try {
    if (pathname === "/api/health" && req.method === "GET") {
      return json(res, 200, { status: "ok", service: "auth-app" });
    }

    // --- проверка пазл-капчи ---
    if (pathname === "/api/captcha" && req.method === "POST") {
      const body = await readBody(req);
      const login = String(body.login || "").trim();
      const order = Array.isArray(body.order) ? body.order.map(Number) : [];
      if (!login)
        return json(res, 400, { ok: false, message: "Введите логин" });
      const user = db.prepare("SELECT * FROM users WHERE login = ?").get(login);
      if (user && Number(user.is_blocked)) {
        return json(res, 403, {
          ok: false,
          blocked: true,
          message: "Вы заблокированы. Обратитесь к администратору",
        });
      }
      const correct =
        order.length === CAPTCHA_ORDER.length &&
        order.every((v, i) => v === CAPTCHA_ORDER[i]);
      if (!correct) {
        const r = registerFailure(user);
        if (r.blocked)
          return json(res, 403, {
            ok: false,
            blocked: true,
            message: "Вы заблокированы. Обратитесь к администратору",
          });
        return json(res, 400, {
          ok: false,
          message:
            "Пазл собран неверно. Осталось попыток: " +
            (MAX_ATTEMPTS - r.attempts),
        });
      }
      const token = crypto.randomUUID();
      captchaTokens.set(token, { login, expires: Date.now() + 5 * 60 * 1000 });
      return json(res, 200, { ok: true, token, message: "Пазл собран верно" });
    }

    // --- авторизация ---
    if (pathname === "/api/login" && req.method === "POST") {
      const body = await readBody(req);
      const login = String(body.login || "").trim();
      const password = String(body.password || "");
      const token = String(body.captchaToken || "");
      if (!login || !password)
        return json(res, 400, {
          ok: false,
          message: "Заполните логин и пароль",
        });
      const saved = captchaTokens.get(token);
      if (!saved || saved.login !== login || saved.expires < Date.now()) {
        return json(res, 400, {
          ok: false,
          message: "Соберите пазл заново: проверка устарела или не выполнена",
        });
      }
      captchaTokens.delete(token);
      const user = db.prepare("SELECT * FROM users WHERE login = ?").get(login);
      if (!user) {
        return json(res, 401, {
          ok: false,
          message:
            "Вы ввели неверный логин или пароль. Пожалуйста проверьте ещё раз введенные данные",
        });
      }
      if (Number(user.is_blocked)) {
        return json(res, 403, {
          ok: false,
          blocked: true,
          message: "Вы заблокированы. Обратитесь к администратору",
        });
      }
      if (!verifyPassword(password, user.password_hash)) {
        const r = registerFailure(user);
        if (r.blocked)
          return json(res, 403, {
            ok: false,
            blocked: true,
            message: "Вы заблокированы. Обратитесь к администратору",
          });
        return json(res, 401, {
          ok: false,
          message:
            "Вы ввели неверный логин или пароль. Пожалуйста проверьте ещё раз введенные данные",
        });
      }
      db.prepare("UPDATE users SET failed_attempts = 0 WHERE id = ?").run(
        user.id,
      );
      const sid = crypto.randomUUID();
      sessions.set(sid, {
        userId: user.id,
        expires: Date.now() + 8 * 60 * 60 * 1000,
      });
      return json(
        res,
        200,
        {
          ok: true,
          message: "Вы успешно авторизовались",
          role: user.role,
          redirect: user.role === "admin" ? "/admin.html" : "/user.html",
        },
        { "Set-Cookie": "sid=" + sid + "; HttpOnly; Path=/; SameSite=Lax" },
      );
    }

    if (pathname === "/api/logout" && req.method === "POST") {
      const sid = parseCookies(req).sid;
      if (sid) sessions.delete(sid);
      return json(
        res,
        200,
        { ok: true },
        { "Set-Cookie": "sid=; HttpOnly; Path=/; Max-Age=0" },
      );
    }

    if (pathname === "/api/me" && req.method === "GET") {
      const u = currentUser(req);
      if (!u) return json(res, 401, { error: "Требуется авторизация" });
      return json(res, 200, { id: u.id, login: u.login, role: u.role });
    }

    // --- администратор: пользователи ---
    if (pathname === "/api/users" && req.method === "GET") {
      if (!requireAdmin(req, res)) return;
      const rows = db
        .prepare(
          "SELECT id, login, role, is_blocked, failed_attempts, created_at FROM users ORDER BY id",
        )
        .all();
      return json(res, 200, rows);
    }

    if (pathname === "/api/users" && req.method === "POST") {
      if (!requireAdmin(req, res)) return;
      const body = await readBody(req);
      const login = String(body.login || "").trim();
      const password = String(body.password || "");
      const role = body.role === "admin" ? "admin" : "user";
      if (!login || !password)
        return json(res, 400, { error: "Логин и пароль обязательны" });
      const exists = db
        .prepare("SELECT id FROM users WHERE login = ?")
        .get(login);
      if (exists)
        return json(res, 409, {
          error: "Пользователь с таким логином уже существует",
        });
      const info = db
        .prepare(
          "INSERT INTO users (login, password_hash, role) VALUES (?, ?, ?)",
        )
        .run(login, hashPassword(password), role);
      return json(res, 201, { id: Number(info.lastInsertRowid), login, role });
    }

    const m = pathname.match(/^\/api\/users\/(\d+)(\/unlock)?$/);
    if (m) {
      if (!requireAdmin(req, res)) return;
      const id = Number(m[1]);
      const target = db.prepare("SELECT * FROM users WHERE id = ?").get(id);
      if (!target) return json(res, 404, { error: "Пользователь не найден" });

      if (m[2] === "/unlock" && req.method === "POST") {
        db.prepare(
          "UPDATE users SET is_blocked = 0, failed_attempts = 0 WHERE id = ?",
        ).run(id);
        return json(res, 200, {
          ok: true,
          message: "Пользователь разблокирован",
        });
      }
      if (req.method === "PUT") {
        const body = await readBody(req);
        const sets = [];
        const params = [];
        if (body.login !== undefined) {
          const login = String(body.login).trim();
          if (!login)
            return json(res, 400, { error: "Логин не может быть пустым" });
          const dup = db
            .prepare("SELECT id FROM users WHERE login = ? AND id <> ?")
            .get(login, id);
          if (dup)
            return json(res, 409, {
              error: "Пользователь с таким логином уже существует",
            });
          sets.push("login = ?");
          params.push(login);
        }
        if (body.role !== undefined) {
          sets.push("role = ?");
          params.push(body.role === "admin" ? "admin" : "user");
        }
        if (body.password) {
          sets.push("password_hash = ?");
          params.push(hashPassword(String(body.password)));
        }
        if (body.is_blocked !== undefined) {
          const blocked = body.is_blocked ? 1 : 0;
          sets.push("is_blocked = ?");
          params.push(blocked);
          if (!blocked) sets.push("failed_attempts = 0");
        }
        if (!sets.length)
          return json(res, 400, { error: "Нет данных для изменения" });
        params.push(id);
        db.prepare("UPDATE users SET " + sets.join(", ") + " WHERE id = ?").run(
          ...params,
        );
        const upd = db
          .prepare(
            "SELECT id, login, role, is_blocked, failed_attempts, created_at FROM users WHERE id = ?",
          )
          .get(id);
        return json(res, 200, upd);
      }
    }

    if (pathname.startsWith("/api/"))
      return json(res, 404, { error: "Метод не найден" });

    // --- статика ---
    return serveStatic(req, res, pathname);
  } catch (e) {
    console.error(e);
    return json(res, 500, {
      error: "Внутренняя ошибка сервера",
      details: String(e.message || e),
    });
  }
});

server.listen(PORT, () => {
  console.log("Приложение запущено: http://localhost:" + PORT);
  console.log("Администратор: admin / admin123; пользователь: user / user123");
});
