const DEFAULT_BASE = 'http://127.0.0.1:8000/api';

async function check(base, token) {
  const dot = document.getElementById('backend-dot');
  const text = document.getElementById('backend-status-text');
  try {
    // /contexts needs the token when auth is on, so a 200 proves both reachability and credentials
    const res = await fetch(base.replace(/\/$/, '') + '/contexts', { headers: token ? { Authorization: `Bearer ${token}` } : {} });
    if (res.ok) { dot.style.background = '#10b981'; text.textContent = 'Backend reachable'; }
    else if (res.status === 401) { dot.style.background = '#f59e0b'; text.textContent = 'Backend reachable, but the token is missing or wrong'; }
    else { dot.style.background = '#f43f5e'; text.textContent = `Backend error (HTTP ${res.status})`; }
  } catch (_) {
    dot.style.background = '#f43f5e'; text.textContent = 'Backend offline or the URL is wrong';
  }
}

document.addEventListener('DOMContentLoaded', () => {
  const baseEl = document.getElementById('api-base');
  const tokenEl = document.getElementById('api-token');
  chrome.storage.local.get(['apiBase', 'token'], (v) => {
    baseEl.value = v.apiBase || DEFAULT_BASE;
    tokenEl.value = v.token || '';
    check(baseEl.value, tokenEl.value);
  });
  document.getElementById('settings').addEventListener('submit', (e) => {
    e.preventDefault();
    chrome.storage.local.set({ apiBase: baseEl.value.trim(), token: tokenEl.value.trim() }, () => {
      document.getElementById('save-msg').textContent = 'Saved.';
      check(baseEl.value, tokenEl.value);
    });
  });
});
