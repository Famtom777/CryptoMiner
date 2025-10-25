function getParam(name) {
  const url = new URL(window.location.href);
  return url.searchParams.get(name);
}

const uid = getParam('uid');
const nameParam = getParam('name') || 'player';
const sig = getParam('sig');

const nameEl = document.getElementById('name');
const coinsEl = document.getElementById('coins');
const powerEl = document.getElementById('power');
const mineBtn = document.getElementById('mine');
const buyBtns = document.querySelectorAll('.buy');

nameEl.textContent = nameParam;

async function api(path, body = {}) {
  const res = await fetch(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ uid, name: nameParam, sig, ...body })
  });
  if (!res.ok) throw new Error('API error');
  return await res.json();
}

async function refresh() {
  const state = await api('/api/state');
  coinsEl.textContent = `Коины: ${state.coins}`;
  powerEl.textContent = `Сила клика: ${state.click_power}`;
}

mineBtn.addEventListener('click', async () => {
  const r = await api('/api/mine');
  coinsEl.textContent = `Коины: ${r.coins}`;
});

buyBtns.forEach(btn => btn.addEventListener('click', async () => {
  const item = btn.dataset.item;
  const r = await api('/api/buy', { item });
  if (r.ok) {
    coinsEl.textContent = `Коины: ${r.coins}`;
    powerEl.textContent = `Сила клика: ${r.click_power}`;
  } else {
    alert(r.error || 'Не удалось купить');
  }
}));

refresh().catch(console.error);
