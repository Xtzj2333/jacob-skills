// Reference implementation for the decision-forms-html skill.
// Drop once at the end of <body>. Adapt aesthetics freely; behavior must match.
//
// Contract (see decision-forms-html/SKILL.md for full rationale):
// - Radios are clickable-to-uncheck (mousedown + click handlers track _lastChecked)
// - localStorage persists selections + free-text across reloads
// - Sticky toolbar exposes copy-all (Markdown), download-json, clear-all
// - Copy-all and the JSON download name their own page (title, path, loaded + copied
//   times), read from the browser at runtime so a paste is traceable in any chat
// - Per-question Clear button as discoverable fallback
// - Absorbed-content cleanup: when relocating user text out of a fieldset,
//   wipe that decision-id from storage gated by a render-version key
// - Do NOT swap to Alpine.js — Alpine.$persist has a load-order trap where
//   x-model silently fails to bind if alpine-persist.js hasn't loaded yet
//
// Markup pattern (per fieldset):
//   <fieldset class="decision-form" data-decision-id="some-decision">
//     <legend>Question?</legend>
//     <p class="question-prompt">Restatement with my recommendation.</p>
//     <div class="options">
//       <label><input type="radio" name="some-decision" value="a"> A</label>
//       <label><input type="radio" name="some-decision" value="b"> B</label>
//     </div>
//     <button type="button" class="clear-q" data-clears="some-decision">Clear this question</button>
//     <textarea placeholder="Comments..." data-comment="some-decision"></textarea>
//   </fieldset>
//
// Toolbar:
//   <div class="form-toolbar">
//     <button type="button" data-form-action="copy-all">Copy all responses</button>
//     <button type="button" data-form-action="download-json">Download JSON</button>
//     <button type="button" data-form-action="clear-all">Clear all</button>
//   </div>
//
// Archive chip + paired comment box (chat-substitute pages; see chat-substitute-html skill).
// The three elements are one unit — never emit a chip without its comment pair:
//   <button type="button" class="archive-chip" data-archive-target="section-id">Archive this?</button>
//   <button type="button" class="chip-comment-toggle" data-comment-toggle="section-id">💬 Comment</button>
//   <textarea class="chip-comment" data-chip-comment="section-id" placeholder="Comment on this card…" hidden></textarea>
//   One click toggles "marked to archive"; marks persist in the same storage entry,
//   ride the copy-all paste as an "## Archive marks" block, and the next render executes them.
//   The comment toggle expands/collapses the textarea; card comments persist alongside,
//   ride copy-all as a "## Card comments" block (keyed by section id) and the JSON
//   download as card_comments, and follow the same PROCESSED auto-clear lifecycle as
//   fieldset comment boxes (SKILL.md correctness rule 3).

(function() {
  const STORAGE_KEY = 'html_form_responses_v1';  // namespace per report if needed

  // --- Optional: absorbed-content cleanup ---
  // When this render relocates user-supplied text out of a form fieldset
  // (into a callout, demoted-q block, etc.), list those decision-ids here
  // and bump CURRENT_RENDER. Cleanup runs once per render-version, then dormant.
  const RENDER_VERSION_KEY = STORAGE_KEY + '_render_version';
  const CURRENT_RENDER = null;       // e.g. '2026-05-12-v2-absorb-q3' — set when absorbing
  const ABSORBED_IDS = [];           // e.g. ['decision-id-1', 'decision-id-2']
  if (CURRENT_RENDER && localStorage.getItem(RENDER_VERSION_KEY) !== CURRENT_RENDER) {
    try {
      const state = JSON.parse(localStorage.getItem(STORAGE_KEY) || '{}');
      ABSORBED_IDS.forEach(id => delete state[id]);
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
      localStorage.setItem(RENDER_VERSION_KEY, CURRENT_RENDER);
    } catch (e) { console.warn('absorb-cleanup failed:', e); }
  }

  // --- Page identity: which file, and which version of it, these answers belong to ---
  // A reply page can be overwritten while its tab stays open, so record when this tab
  // loaded it: a file saved later than that is not the version that was answered.
  // (Not document.lastModified: WebKit returns the current time for local files.)
  const LOADED_AT = new Date();
  function stamp(d) {
    const p = n => String(n).padStart(2, '0');
    return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`;
  }
  function pageIdentity() {
    let path = location.origin + location.pathname;  // hosted page: no query or hash, they can carry tokens
    if (location.protocol === 'file:') {
      try { path = decodeURIComponent(location.pathname); } catch { path = location.pathname; }
    }
    const file = path.split('/').pop() || 'page';
    return { title: document.title.trim() || file, path, file, loaded: stamp(LOADED_AT) };
  }

  function load() {
    try { return JSON.parse(localStorage.getItem(STORAGE_KEY) || '{}'); }
    catch { return {}; }
  }
  function save(state) {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(state)); }
    catch (e) { console.warn('localStorage save failed:', e); }
  }
  function readForm() {
    const state = {};
    document.querySelectorAll('.decision-form').forEach(form => {
      const id = form.dataset.decisionId;
      const radio = form.querySelector('input[type="radio"]:checked');
      const ta = form.querySelector('textarea');
      state[id] = {
        question: form.querySelector('legend')?.textContent?.trim() || id,
        choice: radio?.value || null,
        choiceLabel: radio ? (radio.closest('label')?.textContent?.trim() || radio.value) : null,
        comment: ta?.value?.trim() || ''
      };
    });
    return state;
  }
  function restoreForm() {
    const state = load();
    Object.entries(state).forEach(([id, v]) => {
      const form = document.querySelector(`.decision-form[data-decision-id="${id}"]`);
      if (!form) return;
      if (v.choice) {
        const r = form.querySelector(`input[type="radio"][value="${v.choice}"]`);
        if (r) r.checked = true;
      }
      if (v.comment) {
        const ta = form.querySelector('textarea');
        if (ta) ta.value = v.comment;
      }
    });
  }
  // --- Archive chips: mark sections "archive this" (chat-substitute-html) ---
  function setChip(btn, marked) {
    btn.classList.toggle('marked', marked);
    btn.textContent = marked ? '✓ marked to archive' : (btn.dataset.label || 'Archive this?');
  }
  function getMarks() {
    return Array.from(document.querySelectorAll('.archive-chip.marked'))
      .map(b => b.dataset.archiveTarget);
  }
  function restoreMarks() {
    (load()._archiveMarks || []).forEach(id => {
      const b = document.querySelector(`.archive-chip[data-archive-target="${id}"]`);
      if (b) setChip(b, true);
    });
  }
  // --- Chip comments: click-to-expand comment box paired with each archive chip ---
  function setCommentToggle(btn, hasText) {
    btn.classList.toggle('has-comment', hasText);
    btn.textContent = hasText ? '💬 ✓ comment saved' : (btn.dataset.label || '💬 Comment');
  }
  function getChipComments() {
    const out = {};
    document.querySelectorAll('textarea[data-chip-comment]').forEach(ta => {
      const text = ta.value.trim();
      if (text) out[ta.dataset.chipComment] = text;
    });
    return out;
  }
  function restoreChipComments() {
    Object.entries(load()._chipComments || {}).forEach(([id, text]) => {
      const ta = document.querySelector(`textarea[data-chip-comment="${id}"]`);
      if (!ta) return;
      ta.value = text;
      ta.hidden = false;  // a saved comment must never be invisible
      const btn = document.querySelector(`.chip-comment-toggle[data-comment-toggle="${id}"]`);
      if (btn) setCommentToggle(btn, true);
    });
  }

  function persist() {
    const state = readForm();
    state._archiveMarks = getMarks();
    state._chipComments = getChipComments();
    save(state);
  }

  function showToast(msg, color) {
    document.querySelectorAll('.form-toast').forEach(t => t.remove());
    const t = document.createElement('div');
    t.className = 'form-toast';
    t.textContent = msg;
    t.style.cssText = `position:fixed; bottom:80px; right:24px; padding:10px 18px;
      background:${color || '#0a5'}; color:white; border-radius:6px; z-index:99999;
      font-family:-apple-system, sans-serif; font-size:14px;
      box-shadow:0 4px 12px rgba(0,0,0,0.2);`;
    document.body.appendChild(t);
    setTimeout(() => t.remove(), 2200);
  }
  function copyAll() {
    const state = readForm();
    const page = pageIdentity();
    let md = `# My responses: ${page.title}\n- **Page:** ${page.path}\n`
           + `- **Page loaded:** ${page.loaded}\n- **Copied:** ${stamp(new Date())}\n\n`;
    let answered = 0;
    Object.entries(state).forEach(([id, v]) => {
      if (!v.choice && !v.comment) return;
      answered++;
      md += `## ${v.question}\n`;
      if (v.choiceLabel) md += `- **Choice:** ${v.choiceLabel}\n`;
      if (v.comment) md += `- **Comment:** ${v.comment}\n`;
      md += '\n';
    });
    const marks = getMarks();
    if (marks.length) {
      md += `## Archive marks\n${marks.map(m => '- #' + m).join('\n')}\n\n`;
      answered += marks.length;
    }
    const comments = getChipComments();
    const commentIds = Object.keys(comments);
    if (commentIds.length) {
      md += `## Card comments\n${commentIds.map(id => `- **#${id}:** ${comments[id]}`).join('\n')}\n\n`;
      answered += commentIds.length;
    }
    if (answered === 0) { showToast('No answers to copy yet', '#a60'); return; }
    navigator.clipboard.writeText(md)
      .then(() => showToast(`Copied ${answered} response${answered === 1 ? '' : 's'}`))
      .catch(err => showToast('Copy failed: ' + err.message, '#b33'));
  }
  function downloadJSON() {
    const page = pageIdentity();
    const payload = { page, generated_at: new Date().toISOString(), responses: readForm(),
                      archive_marks: getMarks(), card_comments: getChipComments() };
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `responses_${page.file.replace(/\.html?$/i, '')}_${new Date().toISOString().split('T')[0]}.json`;
    document.body.appendChild(a); a.click(); document.body.removeChild(a);
    setTimeout(() => URL.revokeObjectURL(url), 500);
    showToast('Downloaded JSON');
  }
  function clearAll() {
    if (!confirm('Clear all responses on this page?')) return;
    document.querySelectorAll('.decision-form input[type="radio"]').forEach(r => { r.checked = false; r._lastChecked = false; });
    document.querySelectorAll('.decision-form textarea').forEach(t => t.value = '');
    document.querySelectorAll('.archive-chip.marked').forEach(b => setChip(b, false));
    document.querySelectorAll('textarea[data-chip-comment]').forEach(ta => { ta.value = ''; ta.hidden = true; });
    document.querySelectorAll('.chip-comment-toggle').forEach(b => setCommentToggle(b, false));
    save({});
    showToast('Cleared all responses');
  }
  function clearQuestion(id) {
    const form = document.querySelector(`.decision-form[data-decision-id="${id}"]`);
    if (!form) return;
    form.querySelectorAll('input[type="radio"]').forEach(r => { r.checked = false; r._lastChecked = false; });
    const ta = form.querySelector('textarea');
    if (ta) ta.value = '';
    persist();
  }

  function wire() {
    // Radios: click-to-uncheck + persist on change
    document.querySelectorAll('.decision-form input[type="radio"]').forEach(radio => {
      radio.addEventListener('mousedown', function() { this._lastChecked = this.checked; });
      radio.addEventListener('click', function() {
        if (this._lastChecked && this.checked) {
          this.checked = false;
          persist();
        }
        document.querySelectorAll(`input[type="radio"][name="${this.name}"]`)
          .forEach(r => r._lastChecked = r.checked);
      });
      radio.addEventListener('change', persist);
    });
    // Textareas
    document.querySelectorAll('.decision-form textarea').forEach(ta => {
      ta.addEventListener('input', persist);
    });
    // Toolbar buttons
    document.querySelectorAll('[data-form-action]').forEach(btn => {
      const a = btn.dataset.formAction;
      btn.addEventListener('click', () => {
        if (a === 'copy-all') copyAll();
        else if (a === 'download-json') downloadJSON();
        else if (a === 'clear-all') clearAll();
      });
    });
    // Per-question Clear buttons
    document.querySelectorAll('.clear-q').forEach(btn => {
      btn.addEventListener('click', () => clearQuestion(btn.dataset.clears));
    });
    // Archive chips
    document.querySelectorAll('.archive-chip').forEach(btn => {
      btn.addEventListener('click', () => {
        setChip(btn, !btn.classList.contains('marked'));
        persist();
      });
    });
    // Chip comment toggles + boxes
    document.querySelectorAll('.chip-comment-toggle').forEach(btn => {
      btn.addEventListener('click', () => {
        const ta = document.querySelector(`textarea[data-chip-comment="${btn.dataset.commentToggle}"]`);
        if (!ta) return;
        ta.hidden = !ta.hidden;
        if (!ta.hidden) ta.focus();
      });
    });
    document.querySelectorAll('textarea[data-chip-comment]').forEach(ta => {
      ta.addEventListener('input', () => {
        const btn = document.querySelector(`.chip-comment-toggle[data-comment-toggle="${ta.dataset.chipComment}"]`);
        if (btn) setCommentToggle(btn, !!ta.value.trim());
        persist();
      });
    });
  }
  function init() {
    restoreForm();
    restoreMarks();
    restoreChipComments();
    wire();
    document.querySelectorAll('.decision-form input[type="radio"]:checked')
      .forEach(r => r._lastChecked = true);
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
