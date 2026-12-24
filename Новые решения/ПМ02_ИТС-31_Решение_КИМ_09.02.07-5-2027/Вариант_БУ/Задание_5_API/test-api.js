// Автоматическая проверка API (аналог тестов коллекции Postman).
// Запуск: node test-api.js
"use strict";

const BASE = process.env.BASE_URL || "http://localhost:3005";
let passed = 0;
let failed = 0;

function check(name, cond, details) {
  if (cond) {
    passed++;
    console.log("  OK  ", name);
  } else {
    failed++;
    console.log("  FAIL", name, details || "");
  }
}

async function run() {
  let res = await fetch(BASE + "/api/notes");
  let data = await res.json();
  check("GET /api/notes — статус 200", res.status === 200, res.status);
  check("GET /api/notes — массив", Array.isArray(data));
  check("GET /api/notes — есть записи", data.length >= 5, data.length);
  const n = data[0] || {};
  check("Поле id", n.id !== undefined);
  check(
    "Поле title_user",
    typeof n.title_user === "string" && /^.+ - .+$/.test(n.title_user),
    n.title_user,
  );
  check("Поле content", typeof n.content === "string");
  check(
    "Формат даты ДД.ММ.ГГГГ",
    /^\d{2}\.\d{2}\.\d{4}$/.test(n.formatted_date || ""),
    n.formatted_date,
  );

  res = await fetch(BASE + "/api/notes?id=2");
  data = await res.json();
  check("GET ?id=2 — статус 200", res.status === 200, res.status);
  check(
    "GET ?id=2 — одна запись id=2",
    Array.isArray(data) && data.length === 1 && data[0].id === 2,
    JSON.stringify(data),
  );

  res = await fetch(BASE + "/api/notes?id=999");
  data = await res.json();
  check("GET ?id=999 — статус 200", res.status === 200, res.status);
  check(
    "GET ?id=999 — пустой массив",
    Array.isArray(data) && data.length === 0,
    JSON.stringify(data),
  );

  res = await fetch(BASE + "/api/notes?id=abc");
  data = await res.json();
  check("GET ?id=abc — статус 400", res.status === 400, res.status);
  check("GET ?id=abc — JSON с error", typeof data.error === "string");

  res = await fetch(BASE + "/api/notes", {
    headers: { "X-Simulate-Error": "1" },
  });
  data = await res.json();
  check("GET с ошибкой — статус 500", res.status === 500, res.status);
  check("GET с ошибкой — JSON с error", typeof data.error === "string");

  console.log("\nПройдено: " + passed + ", провалено: " + failed);
  process.exit(failed ? 1 : 0);
}

run().catch((e) => {
  console.error(e);
  process.exit(1);
});
