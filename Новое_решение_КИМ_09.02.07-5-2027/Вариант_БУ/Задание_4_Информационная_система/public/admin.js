'use strict';

const accountsBody = document.getElementById('accountsBody');
const noticeEl = document.getElementById('adminNotice');
const addAccountForm = document.getElementById('addAccountForm');

function showNotice(text, kind) {
  noticeEl.textContent = text || '';
  noticeEl.className = 'message' + (kind ? ' ' + kind : '');
}

async function callApi(url, options) {
  const response = await fetch(url, Object.assign({
    headers: { 'Content-Type': 'application/json' },
  }, options || {}));
  if (response.status === 401) {
    window.location.href = '/';
    throw new Error('Сеанс завершён — нужно войти заново');
  }
  let payload = {};
  try { payload = await response.json(); } catch (_err) { payload = {}; }
  if (!response.ok) {
    const failure = new Error(payload.error || payload.message || 'Запрос не выполнен');
    failure.status = response.status;
    throw failure;
  }
  return payload;
}

function escapeHtml(value) {
  const map = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
  return String(value == null ? '' : value).replace(/[&<>"']/g, (ch) => map[ch]);
}

function roleCaption(role) {
  return role === 'admin' ? 'Администратор' : 'Пользователь';
}

async function refreshWhoAmI() {
  try {
    const me = await callApi('/api/me');
    document.getElementById('whoAmI').textContent =
      `${me.login} (${roleCaption(me.role).toLowerCase()})`;
  } catch (_err) { /* страница входа уже откроется после 401 */ }
}

function smallButton(text, className, handler) {
  const btn = document.createElement('button');
  btn.className = 'btn small ' + className;
  btn.textContent = text;
  btn.addEventListener('click', handler);
  return btn;
}

async function refreshAccounts() {
  const accounts = await callApi('/api/users');
  accountsBody.innerHTML = '';
  for (const account of accounts) {
    const isLocked = Number(account.locked_flag) === 1;
    const row = document.createElement('tr');
    row.innerHTML = `
      <td>${account.account_id}</td>
      <td><b>${escapeHtml(account.login_name)}</b></td>
      <td><span class="badge ${account.account_role}">${roleCaption(account.account_role)}</span></td>
      <td><span class="badge ${isLocked ? 'blocked' : 'ok'}">${isLocked ? 'Заблокирован' : 'Активен'}</span></td>
      <td>${account.wrong_tries}</td>
      <td><div class="actions"></div></td>`;
    const actions = row.querySelector('.actions');

    if (isLocked) {
      actions.appendChild(smallButton('Снять блокировку', 'success', async () => {
        try {
          await callApi(`/api/users/${account.account_id}/unlock`, { method: 'POST' });
          showNotice(`Блокировка для ${account.login_name} снята`, 'ok');
          refreshAccounts();
        } catch (err) { showNotice(err.message, 'error'); }
      }));
    }

    actions.appendChild(smallButton('Сменить логин', 'secondary', async () => {
      const nextLogin = prompt(`Новый логин вместо «${account.login_name}»:`, account.login_name);
      if (!nextLogin || nextLogin.trim() === account.login_name) return;
      try {
        await callApi(`/api/users/${account.account_id}`, {
          method: 'PUT',
          body: JSON.stringify({ login: nextLogin.trim() }),
        });
        showNotice('Логин обновлён', 'ok');
        refreshAccounts();
      } catch (err) { showNotice(err.message, 'error'); }
    }));

    actions.appendChild(smallButton('Задать пароль', 'secondary', async () => {
      const nextPassword = prompt(`Пароль для «${account.login_name}» (пустой ввод — отмена):`, '');
      if (!nextPassword) return;
      try {
        await callApi(`/api/users/${account.account_id}`, {
          method: 'PUT',
          body: JSON.stringify({ password: nextPassword }),
        });
        showNotice('Пароль изменён', 'ok');
      } catch (err) { showNotice(err.message, 'error'); }
    }));

    const promoteTo = account.account_role === 'admin' ? 'user' : 'admin';
    actions.appendChild(smallButton(
      promoteTo === 'admin' ? 'Перевести в Администраторы' : 'Перевести в Пользователи',
      'secondary',
      async () => {
        try {
          await callApi(`/api/users/${account.account_id}`, {
            method: 'PUT',
            body: JSON.stringify({ role: promoteTo }),
          });
          showNotice('Роль изменена', 'ok');
          refreshAccounts();
        } catch (err) { showNotice(err.message, 'error'); }
      }));

    accountsBody.appendChild(row);
  }
}

addAccountForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  const login = document.getElementById('creatorLogin').value.trim();
  const password = document.getElementById('creatorPassword').value;
  const role = document.getElementById('creatorRole').value;
  if (!login || !password) {
    showNotice('Для новой записи нужны логин и пароль', 'error');
    return;
  }
  try {
    await callApi('/api/users', { method: 'POST', body: JSON.stringify({ login, password, role }) });
    showNotice(`Запись для ${login} создана`, 'ok');
    addAccountForm.reset();
    refreshAccounts();
  } catch (err) {
    showNotice(err.message, 'error');
  }
});

document.getElementById('logout').addEventListener('click', async (event) => {
  event.preventDefault();
  try { await callApi('/api/logout', { method: 'POST' }); } catch (_err) { /* уже вышли */ }
  window.location.href = '/';
});

refreshWhoAmI();
refreshAccounts().catch((err) => showNotice(err.message, 'error'));
