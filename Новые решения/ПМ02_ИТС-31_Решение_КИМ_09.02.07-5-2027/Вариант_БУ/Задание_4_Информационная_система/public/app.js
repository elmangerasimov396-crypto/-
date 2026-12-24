"use strict";

const puzzleEl = document.getElementById("puzzle");
const loginEl = document.getElementById("login");
const passwordEl = document.getElementById("password");
const submitBtn = document.getElementById("submitBtn");
const checkBtn = document.getElementById("checkCaptcha");
const messageEl = document.getElementById("message");
const formEl = document.getElementById("loginForm");

const state = {
  order: [],
  selected: null,
  token: null,
  solved: false,
  blocked: false,
};

function showMessage(text, type) {
  messageEl.textContent = text || "";
  messageEl.className = "message" + (type ? " " + type : "");
}

function shuffle(arr) {
  const a = arr.slice();
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

function resetCaptcha() {
  state.token = null;
  state.solved = false;
  state.selected = null;
  submitBtn.disabled = true;
  do {
    state.order = shuffle([1, 2, 3, 4]);
  } while (state.order.join(",") === "1,2,3,4");
  renderPuzzle();
}

function renderPuzzle() {
  puzzleEl.innerHTML = "";
  state.order.forEach((piece, idx) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "tile" + (state.selected === idx ? " selected" : "");
    btn.setAttribute("aria-label", "Фрагмент пазла " + (idx + 1));
    const img = document.createElement("img");
    img.src = "/puzzle/" + piece + ".png";
    img.alt = "Фрагмент " + piece;
    img.draggable = false;
    btn.appendChild(img);
    btn.addEventListener("click", () => onTileClick(idx));
    puzzleEl.appendChild(btn);
  });
}

function onTileClick(idx) {
  if (state.solved || state.blocked) return;
  if (state.selected === null) {
    state.selected = idx;
    renderPuzzle();
    return;
  }
  if (state.selected === idx) {
    state.selected = null;
    renderPuzzle();
    return;
  }
  const a = state.selected;
  const b = idx;
  [state.order[a], state.order[b]] = [state.order[b], state.order[a]];
  state.selected = null;
  // После перестановки прежняя проверка пазла больше не действительна
  state.token = null;
  state.solved = false;
  submitBtn.disabled = true;
  showMessage("");
  renderPuzzle();
}

async function checkCaptcha() {
  if (state.blocked) return;
  const login = loginEl.value.trim();
  if (!login) {
    showMessage("Введите логин, чтобы пройти проверку пазлом", "error");
    loginEl.focus();
    return;
  }
  checkBtn.disabled = true;
  showMessage("Проверяем пазл…", "warn");
  try {
    const res = await fetch("/api/captcha", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ login, order: state.order }),
    });
    const data = await res.json();
    if (res.ok && data.ok) {
      state.token = data.token;
      state.solved = true;
      submitBtn.disabled = false;
      showMessage(
        "Пазл собран верно. Теперь введите пароль и нажмите «Войти».",
        "ok",
      );
    } else {
      showMessage(data.message || "Пазл собран неверно", "error");
      if (data.blocked) {
        state.blocked = true;
        submitBtn.disabled = true;
        checkBtn.disabled = true;
      } else {
        state.selected = null;
        do {
          state.order = shuffle([1, 2, 3, 4]);
        } while (state.order.join(",") === "1,2,3,4");
        renderPuzzle();
      }
    }
  } catch (e) {
    showMessage(
      "Не удалось связаться с сервером. Проверьте, запущено ли приложение.",
      "error",
    );
  } finally {
    if (!state.blocked) checkBtn.disabled = false;
  }
}

async function submitLogin(ev) {
  ev.preventDefault();
  if (state.blocked || submitBtn.disabled) return;
  const login = loginEl.value.trim();
  const password = passwordEl.value;
  if (!login || !password) {
    showMessage("Поля «Логин» и «Пароль» обязательны для заполнения", "error");
    return;
  }
  if (!state.solved || !state.token) {
    showMessage("Сначала соберите пазл и нажмите «Проверить пазл»", "error");
    return;
  }
  submitBtn.disabled = true;
  showMessage("Выполняется вход…", "warn");
  try {
    const res = await fetch("/api/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ login, password, captchaToken: state.token }),
    });
    const data = await res.json();
    if (res.ok && data.ok) {
      showMessage(data.message, "ok");
      setTimeout(() => {
        window.location.href = data.redirect;
      }, 500);
      return;
    }
    showMessage(data.message || "Ошибка авторизации", "error");
    if (data.blocked) {
      state.blocked = true;
      checkBtn.disabled = true;
      submitBtn.disabled = true;
    } else {
      resetCaptcha();
    }
  } catch (e) {
    showMessage(
      "Не удалось связаться с сервером. Проверьте, запущено ли приложение.",
      "error",
    );
    submitBtn.disabled = false;
  }
}

checkBtn.addEventListener("click", checkCaptcha);
formEl.addEventListener("submit", submitLogin);
loginEl.addEventListener("input", () => {
  if (state.token) resetCaptcha();
});
passwordEl.addEventListener("input", () => {
  if (state.blocked) return;
  submitBtn.disabled = !(state.solved && state.token);
});

resetCaptcha();
