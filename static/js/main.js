// ── UTILS ──────────────────────────────────────────────────────────────────

function toast(msg, dur = 3000) {
  const t = document.getElementById('toast');
  if (!t) return;
  t.textContent = msg;
  t.classList.add('show');
  setTimeout(() => t.classList.remove('show'), dur);
}

async function apiFetch(url, opts = {}) {
  const r = await fetch(url, { headers: { 'Content-Type': 'application/json' }, ...opts });
  return r.json();
}

// ── NAV ────────────────────────────────────────────────────────────────────

function toggleUserMenu() {
  document.getElementById('userDropdown')?.classList.toggle('open');
}
document.addEventListener('click', e => {
  const menu = document.getElementById('userDropdown');
  if (menu && !e.target.closest('.user-menu')) menu.classList.remove('open');
});

// ── SEARCH ─────────────────────────────────────────────────────────────────

let searchTimer;
function openSearch() {
  document.getElementById('searchOverlay').classList.add('open');
  setTimeout(() => document.getElementById('searchInput')?.focus(), 50);
}
function closeSearch() {
  document.getElementById('searchOverlay').classList.remove('open');
}
function doSearch(q) {
  clearTimeout(searchTimer);
  if (!q.trim()) { document.getElementById('searchResults').innerHTML = ''; return; }
  searchTimer = setTimeout(async () => {
    const results = await apiFetch(`/api/search?q=${encodeURIComponent(q)}`);
    const container = document.getElementById('searchResults');
    if (!results.length) { container.innerHTML = '<p style="color:white;text-align:center;font-family:var(--mono);font-size:.8rem;padding:1rem">No results found</p>'; return; }
    container.innerHTML = results.map(w => `
      <a href="/work/${w.id}" class="search-item" onclick="closeSearch()">
        <span class="search-item-cat cat-${w.category}">${w.category}</span>
        <div>
          <div style="font-weight:600;font-size:.95rem">${w.title}</div>
          <div style="font-family:var(--mono);font-size:.7rem;color:var(--mist)">by ${w.author} · ${w.subcategory}</div>
        </div>
      </a>`).join('');
  }, 300);
}
document.addEventListener('keydown', e => { if (e.key === 'Escape') closeSearch(); });

// ── AUTH ────────────────────────────────────────────────────────────────────

function switchTab(tab) {
  document.querySelectorAll('.auth-tab, .auth-panel').forEach(el => el.classList.remove('active'));
  document.querySelectorAll(`[data-tab="${tab}"]`).forEach(el => el.classList.add('active'));
}

async function doLogin(e) {
  e.preventDefault();
  const username = document.getElementById('loginUser').value;
  const password = document.getElementById('loginPass').value;
  const errEl = document.getElementById('loginErr');
  const res = await apiFetch('/login', { method: 'POST', body: JSON.stringify({ username, password }) });
  if (res.error) { errEl.textContent = res.error; return; }
  window.location = '/';
}

async function doRegister(e) {
  e.preventDefault();
  const username = document.getElementById('regUser').value;
  const email = document.getElementById('regEmail').value;
  const password = document.getElementById('regPass').value;
  const errEl = document.getElementById('regErr');
  if (password.length < 6) { errEl.textContent = 'Password must be at least 6 characters'; return; }
  const res = await apiFetch('/register', { method: 'POST', body: JSON.stringify({ username, email, password }) });
  if (res.error) { errEl.textContent = res.error; return; }
  window.location = '/';
}

// ── DASH TABS ──────────────────────────────────────────────────────────────

function switchDashTab(tab) {
  document.querySelectorAll('.dash-tab, .dash-panel').forEach(el => el.classList.remove('active'));
  document.querySelectorAll(`[data-dash="${tab}"]`).forEach(el => el.classList.add('active'));
}

// ── WRITE PAGE ─────────────────────────────────────────────────────────────

// Rich Editor
function execCmd(cmd, val = null) { document.execCommand(cmd, false, val); }
function bold() { execCmd('bold'); }
function italic() { execCmd('italic'); }
function underline() { execCmd('underline'); }
function strikethrough() { execCmd('strikeThrough'); }
function heading(tag) { execCmd('formatBlock', tag); }
function alignText(dir) { execCmd(`justify${dir}`); }
function insertHR() { execCmd('insertHorizontalRule'); }
function insertQuote() { execCmd('formatBlock', 'blockquote'); }
function undo() { execCmd('undo'); }
function redo() { execCmd('redo'); }

function insertImageInEditor() {
  const input = document.createElement('input');
  input.type = 'file'; input.accept = 'image/*';
  input.onchange = async () => {
    const file = input.files[0];
    if (!file) return;
    const fd = new FormData(); fd.append('image', file);
    const res = await fetch('/api/upload-image', { method: 'POST', body: fd }).then(r => r.json());
    if (res.url) {
      const img = `<img src="${res.url}" alt="content image" style="max-width:100%;border-radius:6px;margin:0.5rem 0">`;
      execCmd('insertHTML', img);
    }
  };
  input.click();
}

function setupEditor() {
  const editor = document.getElementById('editor');
  if (!editor) return;
  editor.addEventListener('paste', e => {
    e.preventDefault();
    const text = e.clipboardData.getData('text/plain');
    execCmd('insertText', text);
  });
}

// Cover image preview
function setupCoverUpload() {
  const input = document.getElementById('coverInput');
  if (!input) return;
  input.addEventListener('change', () => {
    const file = input.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = e => {
      const preview = document.getElementById('coverPreview');
      const placeholder = document.getElementById('coverPlaceholder');
      if (preview) { preview.src = e.target.result; preview.style.display = 'block'; }
      if (placeholder) placeholder.style.display = 'none';
    };
    reader.readAsDataURL(file);
  });
}

// Category → subcategory
const SUBS = {
  story: ['Short Story','Novel','Fan Fiction','Mystery','Romance','Sci-Fi','Fantasy','Horror','Adventure','Historical'],
  poem: ['Haiku','Sonnet','Free Verse','Limerick','Ballad','Ode','Elegy','Epic','Nature','Love'],
  song: ['Pop','Rock','Hip-Hop','Country','R&B','Folk','Indie','Blues','Jazz','Classical']
};
function updateSubcategory() {
  const cat = document.getElementById('categorySelect')?.value;
  const subSel = document.getElementById('subcategorySelect');
  if (!cat || !subSel) return;
  subSel.innerHTML = '<option value="">Select type...</option>' +
    (SUBS[cat] || []).map(s => `<option value="${s}">${s}</option>`).join('');
  // toggle song-specific hint
  const songHint = document.getElementById('songHint');
  if (songHint) songHint.style.display = cat === 'song' ? 'block' : 'none';
}

// Series modal
function openSeriesModal() {
  document.getElementById('seriesModal').classList.add('open');
}
function closeSeriesModal() {
  document.getElementById('seriesModal').classList.remove('open');
}
async function createSeries() {
  const title = document.getElementById('seriesTitle').value.trim();
  const desc = document.getElementById('seriesDesc').value.trim();
  const category = document.getElementById('categorySelect')?.value || 'story';
  if (!title) { toast('Please enter a series title'); return; }
  const res = await apiFetch('/api/series', { method: 'POST', body: JSON.stringify({ title, description: desc, category }) });
  if (res.ok) {
    const sel = document.getElementById('seriesSelect');
    const opt = document.createElement('option');
    opt.value = res.series_id; opt.textContent = res.title; opt.selected = true;
    sel.appendChild(opt);
    toast('Series created!');
    closeSeriesModal();
    document.getElementById('partGroup').style.display = 'flex';
  }
}

function toggleSeriesPartGroup() {
  const sel = document.getElementById('seriesSelect');
  const grp = document.getElementById('partGroup');
  if (!sel || !grp) return;
  grp.style.display = sel.value ? 'flex' : 'none';
}

// Save work
async function saveWork(status) {
  const title = document.getElementById('titleInput')?.value?.trim();
  if (!title) { toast('Please add a title'); return; }
  const editor = document.getElementById('editor');
  const content = editor ? editor.innerHTML : '';
  if (!content || content === '<br>') { toast('Please write some content'); return; }

  const fd = new FormData();
  fd.append('title', title);
  fd.append('content', content);
  fd.append('summary', document.getElementById('summaryInput')?.value || '');
  fd.append('category', document.getElementById('categorySelect')?.value || 'story');
  fd.append('subcategory', document.getElementById('subcategorySelect')?.value || '');
  fd.append('tags', document.getElementById('tagsInput')?.value || '');
  fd.append('status', status);
  const sid = document.getElementById('seriesSelect')?.value || '0';
  fd.append('series_id', sid);
  fd.append('part_number', document.getElementById('partNumber')?.value || '1');
  const wid = document.getElementById('workId')?.value;
  if (wid) fd.append('work_id', wid);
  const coverFile = document.getElementById('coverInput')?.files[0];
  if (coverFile) fd.append('cover', coverFile);

  const res = await fetch('/api/work', { method: 'POST', body: fd }).then(r => r.json());
  if (res.ok) {
    toast(status === 'published' ? '✦ Published!' : 'Saved as draft');
    setTimeout(() => window.location = `/work/${res.work_id}`, 800);
  } else {
    toast('Error saving. Please try again.');
  }
}

// ── WORK ACTIONS ────────────────────────────────────────────────────────────

async function toggleFavorite(wid) {
  const res = await apiFetch(`/api/favorite/${wid}`, { method: 'POST' });
  const btn = document.getElementById('favBtn');
  if (btn) {
    btn.classList.toggle('active', res.favorited);
    btn.innerHTML = res.favorited ? '♥ Favorited' : '♡ Favorite';
  }
  toast(res.favorited ? 'Added to favorites' : 'Removed from favorites');
}

async function toggleLibrary(wid) {
  const res = await apiFetch(`/api/library/${wid}`, { method: 'POST' });
  const btn = document.getElementById('libBtn');
  if (btn) {
    btn.classList.toggle('active', res.saved);
    btn.innerHTML = res.saved ? '📚 In Library' : '📖 Add to Library';
  }
  toast(res.saved ? 'Added to library' : 'Removed from library');
}

async function deleteWork(wid) {
  if (!confirm('Delete this work permanently?')) return;
  const res = await apiFetch(`/api/work/${wid}`, { method: 'DELETE' });
  if (res.ok) { toast('Work deleted'); setTimeout(() => window.location = '/dashboard', 500); }
}

// ── INIT ────────────────────────────────────────────────────────────────────

document.addEventListener('DOMContentLoaded', () => {
  setupEditor();
  setupCoverUpload();
  updateSubcategory();
});
