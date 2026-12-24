'use strict';

const boardEl = document.getElementById('tileBoard');
const loginField = document.getElementById('loginField');
const passwordField = document.getElementById('passwordField');
const enterButton = document.getElementById('enterBtn');
const verifyButton = document.getElementById('verifyBtn');
const noticeEl = document.getElementById('notice');
const authForm = document.getElementById('authForm');

// Состояние проверки картинкой на этой странице.
const picture = {
  layout: [],      // текущий порядок плиток на доске
  picked: null,    // индекс первой выбранной плитки
  passToken: null, // одноразовый пропуск от сервера после верной сборки
  passed: false,   // картинка уже сверена успешно
  lockedOut: false // сервер сообщил о блокировке записи
};

function showNotice(text, kind) {
  noticeEl.textContent = text || '';
  noticeEl.className = 'message' + (kind ? ' ' + kind : '');
}

function shuffledTiles() {
  const tiles = [1, 2, 3, 4];
  for (let i = tiles.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [tiles[i], tiles[j]] = [tiles[j], tiles[i]];
  }
  return tiles;
}

function drawBoard() {
  boardEl.innerHTML = '';
  picture.layout.forEach((tileNo, position) => {
    const tile = document.createElement('button');
    tile.type = 'button';
    tile.className = 'tile' + (picture.picked === position ? ' selected' : '');
    tile.setAttribute('aria-label', `Плитка ${position + 1} (фрагмент ${tileNo})`);
    const image = document.createElement('img');
    image.src = '/puzzle/' + tileNo + '.png';
    image.alt = 'Фрагмент ' + tileNo;
    image.draggable = false;
    tile.appendChild(image);
    tile.addEventListener('click', () => handleTileTap(position));
    boardEl.appendChild(tile);
  });
}

function reshufflePicture() {
  picture.passToken = null;
  picture.passed = false;
  picture.picked = null;
  enterButton.disabled = true;
  do {
    picture.layout = shuffledTiles();
  } while (picture.layout.join(',') === '1,2,3,4');
  drawBoard();
}

// Пара кликов меняет две плитки местами; любая перестановка гасит старую сверку.
function handleTileTap(position) {
  if (picture.passed || picture.lockedOut) return;
  if (picture.picked === null) {
    picture.picked = position;
    drawBoard();
    return;
  }
  if (picture.picked === position) {
    picture.picked = null;
    drawBoard();
    return;
  }
  const first = picture.picked;
  [picture.layout[first], picture.layout[position]] = [picture.layout[position], picture.layout[first]];
  picture.picked = null;
  picture.passToken = null;
  picture.passed = false;
  enterButton.disabled = true;
  showNotice('');
  drawBoard();
}

async function verifyPicture() {
  if (picture.lockedOut) return;
  const login = loginField.value.trim();
  if (!login) {
    showNotice('Сначала укажите логин: без него сверить картинку нельзя', 'error');
    loginField.focus();
    return;
  }
  verifyButton.disabled = true;
  showNotice('Сверяем расположение фрагментов…', 'warn');
  try {
    const response = await fetch('/api/captcha', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ login, order: picture.layout }),
    });
    const answer = await response.json();
    if (response.ok && answer.ok) {
      picture.passToken = answer.token;
      picture.passed = true;
      enterButton.disabled = false;
      showNotice('Картинка на месте. Теперь введите пароль и нажмите «Войти».', 'ok');
    } else {
      showNotice(answer.message || 'Картинка собрана неправильно', 'error');
      if (answer.blocked) {
        picture.lockedOut = true;
        enterButton.disabled = true;
        verifyButton.disabled = true;
      } else {
        verifyButton.disabled = false;
      }
    }
  } catch (_err) {
    showNotice('Сервер проверки не отвечает. Попробуйте ещё раз чуть позже', 'error');
    verifyButton.disabled = false;
  }
}

async function attemptLogin(event) {
  event.preventDefault();
  if (picture.lockedOut || enterButton.disabled) return;
  const login = loginField.value.trim();
  const password = passwordField.value;
  if (!login || !password) {
    showNotice('Поля «Логин» и «Пароль» обязательны для заполнения', 'error');
    return;
  }
  if (!picture.passed || !picture.passToken) {
    showNotice('Сначала соберите картинку и нажмите «Сверить картинку»', 'error');
    return;
  }
  enterButton.disabled = true;
  showNotice('Выполняется вход…', 'warn');
  try {
    const response = await fetch('/api/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ login, password, captchaToken: picture.passToken }),
    });
    const answer = await response.json();
    if (response.ok && answer.ok) {
      showNotice(answer.message, 'ok');
      setTimeout(() => { window.location.href = answer.redirect; }, 500);
      return;
    }
    showNotice(answer.message || 'Вход не выполнен', 'error');
    if (answer.blocked) {
      picture.lockedOut = true;
      verifyButton.disabled = true;
      enterButton.disabled = true;
    } else {
      reshufflePicture();
    }
  } catch (_err) {
    showNotice('Не получается связаться с сервером — проверьте, что приложение запущено', 'error');
    enterButton.disabled = false;
  }
}

verifyButton.addEventListener('click', verifyPicture);
authForm.addEventListener('submit', attemptLogin);
loginField.addEventListener('input', () => {
  if (picture.passToken) reshufflePicture();
});
passwordField.addEventListener('input', () => {
  if (picture.lockedOut) return;
  enterButton.disabled = !(picture.passed && picture.passToken);
});

reshufflePicture();
