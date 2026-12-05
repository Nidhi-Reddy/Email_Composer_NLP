// Context-Scoped Email Composer - Gmail side panel.
// Human-in-the-loop: this script only fills Gmail's compose fields. It never presses Send.
(function () {
  'use strict';

  const DEFAULTS = { apiBase: 'http://127.0.0.1:8000/api', token: '' };
  const state = { cfg: { ...DEFAULTS }, contexts: [], result: null, variant: 'Professional', requestId: 0 };

  // ---- Gmail DOM access: ordered selector fallbacks (Gmail's markup changes without notice) -------------
  const SEL = {
    compose: ['div[role="dialog"][aria-label*="ompose"]', 'div[role="dialog"]', 'div.AD', 'div[aria-label*="ompose"]'],
    body: ['div[aria-label="Message Body"]', 'div[role="textbox"][aria-multiline="true"]', 'div.Am.Al.editable', 'div[g_editable="true"]', 'div[contenteditable="true"]'],
    subject: ['input[name="subjectbox"]', 'input[aria-label="Subject"]', 'input[placeholder="Subject"]', 'input[name="subject"]'],
    to: ['div[aria-label="To"] span[email]', 'span[email]', 'input[aria-label="To recipients"]', 'textarea[name="to"]', 'div[name="to"] span[email]'],
  };
  const firstMatch = (root, list) => {
    for (const s of list) {
      try { const n = root.querySelector(s); if (n) return n; } catch (_) { /* invalid selector in this browser: try next */ }
    }
    return null;
  };
  const findCompose = () => firstMatch(document, SEL.compose);

  // ---- tiny safe DOM builder (never uses innerHTML for data) ---------------------------------------------
  function el(tag, props, ...kids) {
    const n = document.createElement(tag);
    for (const [k, v] of Object.entries(props || {})) {
      if (k === 'class') n.className = v; else if (k === 'text') n.textContent = v;
      else if (k.startsWith('on')) n.addEventListener(k.slice(2), v); else n.setAttribute(k, v);
    }
    kids.flat().forEach((c) => c != null && n.append(c.nodeType ? c : document.createTextNode(String(c))));
    return n;
  }
  const $ = (id) => document.getElementById(id);

  // ---- storage / API ---------------------------------------------------------------------------------------
  function loadConfig() {
    return new Promise((resolve) => {
      if (!(chrome && chrome.storage && chrome.storage.local)) return resolve();
      chrome.storage.local.get(['apiBase', 'token'], (v) => {
        state.cfg = { apiBase: (v.apiBase || DEFAULTS.apiBase).replace(/\/$/, ''), token: v.token || '' };
        resolve();
      });
    });
  }

  async function api(path, options = {}) {
    const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) };
    if (state.cfg.token) headers.Authorization = `Bearer ${state.cfg.token}`;
    let res;
    try {
      res = await fetch(state.cfg.apiBase + path, { ...options, headers });
    } catch (_) {
      const e = new Error(`Cannot reach the backend at ${state.cfg.apiBase}. Is it running?`); e.code = 'network'; throw e;
    }
    if (!res.ok) {
      let detail = null;
      try { detail = (await res.json()).detail; } catch (_) { /* non-JSON error body */ }
      const e = new Error(res.status === 401 ? 'The API requires a token: set it in the extension popup.'
        : (detail && detail.message) || (typeof detail === 'string' ? detail : `Request failed (HTTP ${res.status}).`));
      e.status = res.status; e.code = detail && detail.code; e.candidates = (detail && detail.candidates) || [];
      throw e;
    }
    return res.json();
  }

  function ctxColor(id) {
    let h = 0; for (let i = 0; i < id.length; i++) h = (h * 31 + id.charCodeAt(i)) >>> 0;
    return `hsl(${h % 360} 65% 45%)`;
  }

  // ---- UI --------------------------------------------------------------------------------------------------
  function buildUI() {
    if ($('sec-launcher-btn')) return;
    document.body.append(el('button', { id: 'sec-launcher-btn', title: 'Open Smart Composer', 'aria-label': 'Open Smart Composer', onclick: togglePanel, text: 'Smart Composer' }));

    const panel = el('div', { id: 'sec-side-panel', role: 'complementary', 'aria-label': 'Smart Composer' },
      el('div', { class: 'sec-header' },
        el('div', {}, el('div', { class: 'sec-title', text: 'Smart Composer' }), el('div', { class: 'sec-subtitle', text: 'CONTEXT-SCOPED DRAFTS' })),
        el('button', { class: 'sec-close-btn', id: 'sec-close-btn', 'aria-label': 'Close panel', onclick: togglePanel, text: '×' })),
      el('div', { class: 'sec-body' },
        el('div', { id: 'sec-scope-banner', class: 'sec-scope', role: 'status', text: 'Loading contexts…' }),
        el('label', { class: 'sec-label', for: 'sec-context-select', text: 'Context' }),
        el('select', { id: 'sec-context-select', class: 'sec-input' }),
        el('label', { class: 'sec-label', for: 'sec-recipient-input', text: 'Recipient (optional)' }),
        el('input', { id: 'sec-recipient-input', class: 'sec-input', type: 'text', placeholder: 'Filled from the To field when possible' }),
        el('label', { class: 'sec-label', for: 'sec-command-input', text: 'What do you want to say?' }),
        el('textarea', { id: 'sec-command-input', class: 'sec-input sec-textarea', placeholder: 'e.g. Ask Priya for the sprint status by Friday' }),
        el('label', { class: 'sec-label', for: 'sec-tone-select', text: 'Preferred tone' }),
        el('select', { id: 'sec-tone-select', class: 'sec-input' }, ['Auto', 'Professional', 'Friendly', 'Firm'].map((t) => el('option', { value: t, text: t }))),
        el('button', { id: 'sec-generate-btn', class: 'sec-btn-primary', onclick: () => generate(), text: 'Generate' }),
        el('div', { id: 'sec-message', class: 'sec-message', role: 'alert' }),
        el('div', { id: 'sec-results-area', style: 'display:none' },
          el('div', { class: 'sec-tabs', role: 'tablist' }, ['Professional', 'Friendly', 'Firm'].map((v) =>
            el('button', { class: 'sec-tab-btn' + (v === state.variant ? ' active' : ''), role: 'tab', 'data-var': v, text: v, onclick: () => { state.variant = v; render(); } }))),
          el('div', { id: 'sec-gen-note', class: 'sec-note' }),
          el('div', { class: 'sec-result-card' },
            el('div', { id: 'sec-res-subject', class: 'sec-subject-line' }),
            el('div', { id: 'sec-res-body', class: 'sec-body-text' }),
            el('div', { id: 'sec-res-verify', class: 'sec-verify' })),
          el('div', { id: 'sec-res-flags' }),
          el('details', { class: 'sec-details' }, el('summary', { text: 'Evidence used' }), el('div', { id: 'sec-res-evidence' })),
          el('div', { class: 'sec-actions' },
            el('button', { id: 'sec-insert-btn', class: 'sec-btn-success', onclick: insertIntoGmail, text: 'Insert into compose window' }),
            el('button', { id: 'sec-copy-btn', class: 'sec-btn-secondary', onclick: copyDraft, text: 'Copy' })),
          el('p', { class: 'sec-note', text: 'Review every draft before sending. This extension never sends email.' }))));
    document.body.append(panel, el('div', { id: 'sec-toast', class: 'sec-toast', role: 'status' }));
    $('sec-context-select').addEventListener('change', () => { state.result = null; $('sec-results-area').style.display = 'none'; updateScope(); });
    $('sec-command-input').addEventListener('keydown', (e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) generate(); });
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && $('sec-side-panel').classList.contains('sec-open')) togglePanel(); });
  }

  function togglePanel() {
    const p = $('sec-side-panel');
    p.classList.toggle('sec-open');
    if (p.classList.contains('sec-open')) { prefillRecipient(); loadContexts(); $('sec-command-input').focus(); }
  }

  function toast(msg) {
    const t = $('sec-toast'); if (!t) return;
    t.textContent = msg; t.style.display = 'block';
    clearTimeout(toast._t); toast._t = setTimeout(() => { t.style.display = 'none'; }, 4500);
  }
  function message(text, kind) { const m = $('sec-message'); m.textContent = text || ''; m.className = 'sec-message' + (text ? ' sec-message-' + (kind || 'error') : ''); }

  async function loadContexts() {
    try {
      state.contexts = await api('/contexts');
      const sel = $('sec-context-select'); const prev = sel.value;
      sel.replaceChildren(...state.contexts.map((c) => el('option', { value: c.id, text: `${c.name} (${c.type})` })));
      if (prev && state.contexts.some((c) => c.id === prev)) sel.value = prev;
      updateScope(); message('');
    } catch (e) { $('sec-scope-banner').textContent = 'Not connected.'; message(e.message); }
  }

  function updateScope() {
    const id = $('sec-context-select').value; const c = state.contexts.find((x) => x.id === id);
    const b = $('sec-scope-banner');
    b.textContent = c ? `Retrieval is restricted to “${c.name}”. Other contexts are not read.` : 'No context selected.';
    b.style.borderLeftColor = id ? ctxColor(id) : '';
  }

  function prefillRecipient() {
    const compose = findCompose() || document;
    const node = firstMatch(compose, SEL.to);
    const input = $('sec-recipient-input');
    if (!node || input.value.trim()) return;
    let name = node.getAttribute('email') || node.value || node.textContent || '';
    if (name.includes('@')) name = name.split('@')[0].replace(/[._-]+/g, ' ');
    input.value = name.trim();
  }

  async function generate(recipientEmail) {
    const command = $('sec-command-input').value.trim();
    const contextId = $('sec-context-select').value;
    if (!command) return toast('Enter an instruction first.');
    if (!contextId) return toast('No context available.');
    const btn = $('sec-generate-btn'); btn.disabled = true; btn.textContent = 'Working…'; message('');
    const id = ++state.requestId;
    try {
      const tone = $('sec-tone-select').value;
      const data = await api('/compose', { method: 'POST', body: JSON.stringify({
        command, active_context_id: contextId,
        recipient_override: $('sec-recipient-input').value.trim() || undefined, recipient_email: recipientEmail,
        tone_override: tone !== 'Auto' ? tone : undefined }) });
      if (id !== state.requestId) return;
      state.result = data; render();
    } catch (e) {
      if (id !== state.requestId) return;
      state.result = null; $('sec-results-area').style.display = 'none';
      message(e.message);
      if (e.code === 'ambiguous_recipient') {
        const m = $('sec-message');
        e.candidates.forEach((c) => m.append(el('button', { class: 'sec-btn-secondary', onclick: () => generate(c.email), text: `${c.name}${c.email ? ' <' + c.email + '>' : ''}` })));
      }
    } finally { if (id === state.requestId) { btn.disabled = false; btn.textContent = 'Generate'; } }
  }

  const current = () => state.result && (state.result.draft_variants.find((d) => d.variant === state.variant) || state.result.draft_variants[0]);

  function render() {
    const r = state.result, d = current(); if (!r || !d) return;
    $('sec-results-area').style.display = 'block';
    document.querySelectorAll('#sec-side-panel .sec-tab-btn').forEach((b) => {
      const on = b.getAttribute('data-var') === d.variant; b.classList.toggle('active', on); b.setAttribute('aria-selected', String(on));
    });
    const g = r.generation_meta;
    $('sec-gen-note').textContent = g.is_mock ? 'Template baseline, not an AI model (no LLM configured).' : `${g.source}${g.temperature != null ? ' · temperature ' + g.temperature : ''}`;
    $('sec-gen-note').className = 'sec-note' + (g.is_mock ? ' sec-note-warn' : '');
    $('sec-res-subject').textContent = 'Subject: ' + d.subject;

    // body with flagged sentences highlighted (text nodes only)
    const body = $('sec-res-body'); body.replaceChildren();
    const flagged = d.verification.claims.filter((c) => c.where === 'body' && (c.label === 'unsupported' || c.label === 'contradicted'))
      .map((c) => ({ c, at: d.body.indexOf(c.text) })).filter((x) => x.at >= 0).sort((a, b) => a.at - b.at);
    let pos = 0;
    for (const { c, at } of flagged) {
      if (at < pos) continue;
      if (at > pos) body.append(d.body.slice(pos, at));
      body.append(el('mark', { class: 'sec-flag sec-flag-' + c.label, title: c.reasons.join('; '), text: c.text }));
      pos = at + c.text.length;
    }
    if (pos < d.body.length) body.append(d.body.slice(pos));

    const v = d.verification;
    const rate = v.overall_verification_score === null ? 'n/a (no checkable claims)' : v.overall_verification_score + '%';
    $('sec-res-verify').textContent = `${v.badge} · support rate ${rate} · ${v.metrics.contradictions_count} contradicted, ${v.metrics.unsupported_claims_count} unsupported`;
    $('sec-res-verify').className = 'sec-verify sec-verify-' + (v.verification_status === 'VERIFIED_FACTUAL' ? 'ok' : v.verification_status === 'CONTRADICTION_DETECTED' ? 'bad' : 'warn');

    $('sec-res-flags').replaceChildren(...v.claims.filter((c) => c.label === 'unsupported' || c.label === 'contradicted').map((c) =>
      el('div', { class: 'sec-flag-item' }, el('strong', { text: c.label === 'contradicted' ? 'Contradicts sources: ' : 'No source: ' }), `“${c.text}” — `, (c.findings.map((f) => f.reason).join('; ') || c.reasons.join('; ')))));

    const ev = r.context_info.retrieved_evidence;
    $('sec-res-evidence').replaceChildren(...(ev.length ? ev.map((e, i) => el('div', { class: 'sec-ev' }, el('strong', { text: `E${i + 1} ${e.subject}` }), el('div', { class: 'sec-note', text: `${e.sender} → ${e.recipient} · ${String(e.timestamp).slice(0, 10)} · score ${e.overall_score.toFixed(2)}` })))
      : [el('div', { class: 'sec-note', text: 'No earlier email in this context matched.' })]));
  }

  function copyDraft() {
    const d = current(); if (!d) return;
    navigator.clipboard.writeText(`Subject: ${d.subject}\n\n${d.body}`).then(() => toast('Copied.'), () => toast('Copy failed: select the text manually.'));
  }

  // Insert as DOM nodes (one <div> per line); generated text is never parsed as HTML.
  function insertIntoGmail() {
    const d = current(); if (!d) return;
    const compose = findCompose();
    if (!compose) return toast('Open a Gmail compose window first.');
    const subject = firstMatch(compose, SEL.subject);
    const body = firstMatch(compose, SEL.body);
    if (!subject && !body) { copyDraft(); return toast('Gmail’s layout was not recognised. The draft was copied instead; paste it manually.'); }
    if (subject) { subject.value = d.subject; subject.dispatchEvent(new Event('input', { bubbles: true })); subject.dispatchEvent(new Event('change', { bubbles: true })); }
    if (body) {
      body.replaceChildren(...d.body.split('\n').map((line) => { const div = document.createElement('div'); if (line) div.textContent = line; else div.append(document.createElement('br')); return div; }));
      body.dispatchEvent(new Event('input', { bubbles: true }));
    }
    toast(subject && body ? 'Draft inserted. Review it before sending.' : 'Inserted what could be found; check the compose window.');
  }

  async function init() {
    await loadConfig();
    buildUI();
    if (chrome && chrome.storage) chrome.storage.onChanged.addListener(async () => { await loadConfig(); if ($('sec-side-panel').classList.contains('sec-open')) loadContexts(); });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
