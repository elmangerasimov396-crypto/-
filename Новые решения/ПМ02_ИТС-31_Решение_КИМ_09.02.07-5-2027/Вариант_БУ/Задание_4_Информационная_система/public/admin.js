"use strict";

const usersBody = document.getElementById("usersBody");
const messageEl = document.getElementById("message");
const addForm = document.getElementById("addForm");

function showMessage(text, type) {
  messageEl.textContent = text || "";
  messageEl.className = "message" + (type ? " " + type : "");
}

async function api(url, options) {
  const res = await fetch(
    url,
    Object.assign(
      {
        headers: { "Content-Type": "application/json" },
      },
      options || {},
    ),
  );
  if (res.status === 401) {
    window.location.href = "/";
    throw new Error("Требуется авторизация");
  }
  let data = null;
  try {
    data = await res.json();
  } catch (e) {
    data = {};
  }
  if (!res.ok) {
    const err = new Error(data.error || data.message || "Ошибка запроса");
    err.status = res.status;
    throw err;
  }
  return data;
}

function esc(s) {
  return String(s == null ? "" : s).replace(
    /[&<>"']/g,
    (c) =>
      ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;",
      })[c],
  );
}

async function loadMe() {
  try {
    const me = await api("/api/me");
    document.getElementById("me").textContent =
      me.login +
      " (" +
      (me.role === "admin" ? "администратор" : "пользователь") +
      ")";
  } catch (e) {
    /* редирект уже выполнен */
  }
}

async function loadUsers() {
  const users = await api("/api/users");
  usersBody.innerHTML = "";
  users.forEach((u) => {
    const tr = document.createElement("tr");
    const blocked = Number(u.is_blocked) === 1;
    tr.innerHTML = `
      <td>${u.id}</td>
      <td><b>${esc(u.login)}</b></td>
      <td><span class="badge ${u.role}">${u.role === "admin" ? "Администратор" : "Пользователь"}</span></td>
      <td><span class="badge ${blocked ? "blocked" : "ok"}">${blocked ? "Заблокирован" : "Активен"}</span></td>
      <td>${u.failed_attempts}</td>
      <td><div class="actions"></div></td>`;
    const actions = tr.querySelector(".actions");

    if (blocked) {
      const b = document.createElement("button");
      b.className = "btn small success";
      b.textContent = "Разблокировать";
      b.onclick = async () => {
        try {
          await api("/api/users/" + u.id + "/unlock", { method: "POST" });
          showMessage("Пользователь разблокирован", "ok");
          loadUsers();
        } catch (e) {
          showMessage(e.message, "error");
        }
      };
      actions.appendChild(b);
    }

    const rename = document.createElement("button");
    rename.className = "btn small secondary";
    rename.textContent = "Переименовать";
    rename.onclick = async () => {
      const login = prompt("Новый логин для «" + u.login + "»:", u.login);
      if (!login || login.trim() === u.login) return;
      try {
        await api("/api/users/" + u.id, {
          method: "PUT",
          body: JSON.stringify({ login: login.trim() }),
        });
        showMessage("Логин изменён", "ok");
        loadUsers();
      } catch (e) {
        showMessage(e.message, "error");
      }
    };
    actions.appendChild(rename);

    const pwd = document.createElement("button");
    pwd.className = "btn small secondary";
    pwd.textContent = "Сменить пароль";
    pwd.onclick = async () => {
      const password = prompt("Новый пароль для «" + u.login + "»:", "");
      if (!password) return;
      try {
        await api("/api/users/" + u.id, {
          method: "PUT",
          body: JSON.stringify({ password }),
        });
        showMessage("Пароль изменён", "ok");
      } catch (e) {
        showMessage(e.message, "error");
      }
    };
    actions.appendChild(pwd);

    const role = document.createElement("button");
    role.className = "btn small secondary";
    role.textContent =
      u.role === "admin" ? "Сделать пользователем" : "Сделать администратором";
    role.onclick = async () => {
      try {
        await api("/api/users/" + u.id, {
          method: "PUT",
          body: JSON.stringify({ role: u.role === "admin" ? "user" : "admin" }),
        });
        showMessage("Роль изменена", "ok");
        loadUsers();
      } catch (e) {
        showMessage(e.message, "error");
      }
    };
    actions.appendChild(role);

    usersBody.appendChild(tr);
  });
}

addForm.addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const login = document.getElementById("newLogin").value.trim();
  const password = document.getElementById("newPassword").value;
  const role = document.getElementById("newRole").value;
  if (!login || !password) {
    showMessage("Введите логин и пароль нового пользователя", "error");
    return;
  }
  try {
    await api("/api/users", {
      method: "POST",
      body: JSON.stringify({ login, password, role }),
    });
    showMessage("Пользователь «" + login + "» добавлен", "ok");
    addForm.reset();
    loadUsers();
  } catch (e) {
    showMessage(e.message, "error");
  }
});

document.getElementById("logout").addEventListener("click", async (ev) => {
  ev.preventDefault();
  try {
    await api("/api/logout", { method: "POST" });
  } catch (e) {
    /* игнорируем */
  }
  window.location.href = "/";
});

loadMe();
loadUsers().catch((e) => showMessage(e.message, "error"));
