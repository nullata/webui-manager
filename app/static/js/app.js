// Copyright 2026 nullata/webui-manager
//
// Licensed under the Apache License, Version 2.0 (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
//     http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.

function csrfHeaders() {
  const token = document.querySelector('meta[name="csrf-token"]').getAttribute('content');
  return { 'X-CSRFToken': token };
}

function showModal(id) {
  const m = document.getElementById(id);
  m.classList.remove('hidden');
  m.classList.add('flex');
}

function hideModal(id) {
  const m = document.getElementById(id);
  m.classList.add('hidden');
  m.classList.remove('flex');
}

// The error modal is shared, so every caller sets its heading - otherwise the
// previous caller's wording sticks around.
function showError(title, message) {
  document.getElementById('error-modal-title').textContent = title;
  document.getElementById('error-modal-message').textContent = message;
  showModal('error-modal');
}

// Renders the last-24h check rows into the history modal. Split out of the
// open-modal handler so the Clear button can re-render in place afterwards.
function loadHistory(url) {
  const tbody = document.getElementById('history-tbody');
  const empty = document.getElementById('history-empty');
  tbody.innerHTML = '';
  empty.classList.add('hidden');

  return fetch(url)
    .then(r => r.json())
    .then(logs => {
      if (!logs.length) {
        empty.classList.remove('hidden');
        return;
      }

      // status_text is stored data (it is built from str(exc)[:255], so it
      // can contain markup - e.g. a healthcheck URL echoed back in an
      // exception message). Build the row with createElement/textContent so
      // it is always rendered as text, never parsed as HTML.
      [...logs].reverse().forEach((log, i) => {
        const ts = new Date(log.checked_at).toISOString().replace('T', ' ').slice(0, 19);
        const isOk = log.is_ok;
        const tr = document.createElement('tr');
        tr.className = i % 2 === 0 ? '' : 'history-row-alt';

        const tsCell = document.createElement('td');
        tsCell.className = 'px-3 py-2 font-mono text-xs text-slate-300';
        tsCell.textContent = ts;
        tr.appendChild(tsCell);

        const statusCell = document.createElement('td');
        statusCell.className = 'px-3 py-2';
        const status = document.createElement('span');
        status.className = 'history-status';
        const dot = document.createElement('span');
        dot.className = 'history-dot ' + (isOk ? 'history-dot-ok' : 'history-dot-fail');
        const text = document.createElement('span');
        text.className = isOk ? 'history-text-ok' : 'history-text-fail';
        text.textContent = (isOk ? 'Online' : 'Offline') + ' - ' + log.status_text;
        status.append(dot, text);
        statusCell.appendChild(status);
        tr.appendChild(statusCell);

        tbody.appendChild(tr);
      });
    });
}

function confirmModal(message) {
  return new Promise(resolve => {
    document.getElementById('confirm-modal-message').textContent = message;
    showModal('confirm-modal');
    const ok = document.getElementById('confirm-modal-ok');
    const cancel = document.getElementById('confirm-modal-cancel');
    function cleanup(result) {
      hideModal('confirm-modal');
      ok.removeEventListener('click', onOk);
      cancel.removeEventListener('click', onCancel);
      resolve(result);
    }
    function onOk() { cleanup(true); }
    function onCancel() { cleanup(false); }
    ok.addEventListener('click', onOk);
    cancel.addEventListener('click', onCancel);
  });
}

const HOST_COLLAPSE_PREFIX = 'host-collapsed:';

// Collapse state is applied from two places - the heading click handler and
// live search, which opens groups holding matches - so keep it in one helper.
function setGroupCollapsed(group, collapsed) {
  group.classList.toggle('is-collapsed', collapsed);
  const btn = group.querySelector('.host-toggle');
  if (btn) btn.setAttribute('aria-expanded', collapsed ? 'false' : 'true');
}

function storedGroupCollapsed(group) {
  try {
    return localStorage.getItem(HOST_COLLAPSE_PREFIX + group.dataset.hostKey) === '1';
  } catch (e) {
    return false;
  }
}

function syncToggleState(toggle, input) {
  const checked = !!input.checked;
  toggle.dataset.checked = checked ? 'true' : 'false';
  toggle.setAttribute('aria-checked', checked ? 'true' : 'false');
}

function dismissToast(toast) {
  toast.classList.add('toast-dismissed');
  setTimeout(() => toast.remove(), 300);
}

// navigator.clipboard only exists in a secure context, and these dashboards are
// routinely served over plain HTTP on a LAN address, so fall back to the old
// execCommand path instead of leaving the copy button dead exactly where most
// installs run. Resolves to whether the copy actually happened.
function copyToClipboard(text) {
  if (navigator.clipboard && window.isSecureContext) {
    return navigator.clipboard.writeText(text).then(() => true, () => false);
  }

  const area = document.createElement('textarea');
  area.value = text;
  area.setAttribute('readonly', '');
  area.style.position = 'fixed';
  area.style.top = '-1000px';
  area.style.opacity = '0';
  document.body.appendChild(area);
  area.select();
  area.setSelectionRange(0, text.length); // iOS Safari ignores select() alone
  let ok = false;
  try {
    ok = document.execCommand('copy');
  } catch (e) {
    ok = false;
  }
  area.remove();
  return Promise.resolve(ok);
}

// Swaps a button's icon for a tick or a cross, then puts it back.
function flashButtonResult(btn, originalHtml, originalTitle, ok) {
  clearTimeout(btn._flashTimer);
  btn.innerHTML = ok
    ? '<i class="fa-solid fa-check text-emerald-400"></i>'
    : '<i class="fa-solid fa-xmark text-rose-400"></i>';
  btn.title = ok ? 'Copied' : 'Copy failed';
  btn._flashTimer = setTimeout(() => {
    btn.innerHTML = originalHtml;
    btn.title = originalTitle;
  }, 1500);
}

// Ctrl+K (Cmd+K on a Mac) focuses the dashboard search from anywhere on the
// page. Bound whether or not live search is on - jumping to the box is useful
// either way.
function initSearchHotkey(form) {
  const input = form.querySelector('input[name="q"]');
  if (!input) return;

  const hint = document.getElementById('search-hotkey-hint');
  if (hint && /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent)) {
    hint.textContent = '⌘ K';
  }

  document.addEventListener('keydown', e => {
    if (!e.key || e.key.toLowerCase() !== 'k' || e.altKey) return;
    if (!e.ctrlKey && !e.metaKey) return;
    e.preventDefault();
    input.focus();
    input.select();
  });

  input.addEventListener('keydown', e => {
    if (e.key !== 'Escape') return;
    const selects = form.querySelectorAll('select');
    const anything = input.value || [...selects].some(s => s.value);
    // First Escape clears the whole filter (text + any selects, replacing
    // the old Reset button); a second one gets you out of the field.
    if (anything) {
      input.value = '';
      selects.forEach(s => { s.value = ''; });
      // Live search listens for this; with the setting off it is a no-op.
      input.dispatchEvent(new Event('input', { bubbles: true }));
    } else {
      input.blur();
    }
  });
}

// Live search filters the dashboard cards already on the page instead of
// round-tripping the search form. The route skips its own filtering while this
// is on and renders every service, so the full set is always here to match
// against - including after a reload of a filtered URL. Matching is a
// case-insensitive substring over data-search, the same five fields and the
// same semantics as the server's ILIKE query, so results are identical whether
// the setting is on or off.
function initLiveSearch(form) {
  const input = form.querySelector('input[name="q"]');
  if (!input) return;

  const cards = [...document.querySelectorAll('.service-card')];
  const groups = [...document.querySelectorAll('.host-group')];
  const emptyState = document.getElementById('live-search-empty');
  const countLabel = document.getElementById('live-search-count');

  // Enter in the text field would otherwise submit and reload the page.
  form.addEventListener('submit', e => e.preventDefault());

  let wasFiltered = false;
  let urlTimer = null;

  // Rewriting the URL keeps a reload or a bookmark on the current filter, but
  // browsers rate-limit replaceState, so it trails the keystrokes.
  const syncUrl = (term, hostId, categoryId) => {
    clearTimeout(urlTimer);
    urlTimer = setTimeout(() => {
      const params = new URLSearchParams();
      if (term) params.set('q', term);
      if (hostId) params.set('host_id', hostId);
      if (categoryId) params.set('category_id', categoryId);
      const query = params.toString();
      history.replaceState(null, '', query ? location.pathname + '?' + query : location.pathname);
    }, 300);
  };

  // The host/category dropdowns are gone from the form; the URL parameters
  // they used to write still seed this state, so old bookmarks like
  // /dashboard?host_id=3 keep filtering (Escape clears them as well).
  const initialParams = new URLSearchParams(location.search);
  let hostId = initialParams.get('host_id') || '';
  let categoryId = initialParams.get('category_id') || '';

  const apply = (updateUrl) => {
    const term = input.value.trim();
    const needle = term.toLowerCase();
    const filtered = !!(needle || hostId || categoryId);
    let visible = 0;

    cards.forEach(card => {
      const match =
        (!needle || card.dataset.search.includes(needle)) &&
        (!hostId || card.dataset.hostId === hostId) &&
        (!categoryId || card.dataset.categoryIds.split(' ').includes(categoryId));
      card.classList.toggle('hidden', !match);
      if (match) visible += 1;
    });

    groups.forEach(group => {
      const wasHidden = group.classList.contains('hidden');
      const shown = group.querySelectorAll('.service-card:not(.hidden)').length;
      group.classList.toggle('hidden', shown === 0);

      const count = group.querySelector('.host-count');
      if (count) count.textContent = filtered ? shown : count.dataset.total;

      if (!filtered) {
        // Filter cleared - hand the group back to whatever the user last chose.
        setGroupCollapsed(group, storedGroupCollapsed(group));
      } else if (shown && (wasHidden || !wasFiltered)) {
        // A collapsed group hides its own matches, so open it as it comes into
        // view. Only on that transition: collapsing a group mid-search is a
        // deliberate act and must survive the next keystroke.
        setGroupCollapsed(group, false);
      }
    });

    if (emptyState) emptyState.classList.toggle('hidden', visible > 0 || cards.length === 0);
    if (countLabel) {
      countLabel.textContent = visible + ' of ' + cards.length + ' services';
      countLabel.classList.toggle('hidden', !filtered);
    }

    wasFiltered = filtered;
    if (updateUrl) syncUrl(term, hostId, categoryId);
  };

  input.addEventListener('input', () => apply(true));

  // Escape in the field (handled generally by initSearchHotkey, which
  // clears the text) must also drop URL-seeded host/category filters;
  // both handlers land in the fully cleared state regardless of order.
  input.addEventListener('keydown', e => {
    if (e.key === 'Escape' && (hostId || categoryId)) {
      hostId = '';
      categoryId = '';
      apply(true);
    }
  });

  // The page may already be filtered server-side via query params; re-running
  // the same filter here is a no-op that just primes the counts and labels.
  apply(false);
}

document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.toast').forEach(toast => {
    const timer = setTimeout(() => dismissToast(toast), 4500);
    toast.querySelector('.toast-close').addEventListener('click', () => {
      clearTimeout(timer);
      dismissToast(toast);
    });
  });

  document.getElementById('error-modal-dismiss').addEventListener('click', () => hideModal('error-modal'));

  // Release notes modal. It renders only when there are notes for the
  // running version and someone is logged in (base.html). Auto-opens once
  // per version: data-release-notes-unseen is set server-side until
  // /release-notes/seen records the version, and we only report seen when
  // this page load actually auto-opened it — closing the footer's
  // "What's new" reopen must not re-mark anything.
  const releaseNotesModal = document.getElementById('release-notes-modal');
  if (releaseNotesModal) {
    let autoShown = releaseNotesModal.dataset.releaseNotesUnseen === '1';

    const closeReleaseNotes = () => {
      hideModal('release-notes-modal');
      if (autoShown) {
        autoShown = false;
        fetch(releaseNotesModal.dataset.seenUrl, { method: 'POST', headers: csrfHeaders() });
      }
    };

    if (autoShown) showModal('release-notes-modal');

    document.getElementById('release-notes-modal-close')
      .addEventListener('click', closeReleaseNotes);
    releaseNotesModal.addEventListener('click', e => {
      if (e.target === releaseNotesModal) closeReleaseNotes();
    });

    const whatsNewBtn = document.getElementById('whats-new-btn');
    if (whatsNewBtn) {
      whatsNewBtn.addEventListener('click', () => showModal('release-notes-modal'));
    }
  }

  const scrollTopBtn = document.getElementById('scroll-top-btn');
  if (scrollTopBtn) {
    // 120px, not 300: pages like Environments barely scroll more than
    // that, and the button would never appear on them.
    const toggleScrollTop = () => scrollTopBtn.classList.toggle('is-visible', window.scrollY > 120);
    toggleScrollTop();
    window.addEventListener('scroll', toggleScrollTop, { passive: true });
    scrollTopBtn.addEventListener('click', () => window.scrollTo({ top: 0, behavior: 'smooth' }));
  }

  document.querySelectorAll('.host-toggle').forEach(btn => {
    const group = btn.closest('.host-group');

    if (storedGroupCollapsed(group)) setGroupCollapsed(group, true);

    btn.addEventListener('click', () => {
      const collapsed = !group.classList.contains('is-collapsed');
      setGroupCollapsed(group, collapsed);
      try {
        localStorage.setItem(HOST_COLLAPSE_PREFIX + group.dataset.hostKey, collapsed ? '1' : '0');
      } catch (e) { /* ignore */ }
    });
  });

  // Sticky pin offset: the search panels park directly under the header,
  // but the header wraps to two rows on narrow screens, so its height is
  // measured, not hardcoded, and published as --pin-top (see app.css).
  const header = document.querySelector('header');
  if (header) {
    const publishPinTop = () => {
      document.documentElement.style.setProperty('--pin-top', `${Math.ceil(header.getBoundingClientRect().height) + 4}px`);
    };
    publishPinTop();
    window.addEventListener('resize', publishPinTop);
    new ResizeObserver(publishPinTop).observe(header);
  }

  const searchForm = document.getElementById('search-form');
  if (searchForm) {
    initSearchHotkey(searchForm);
    if (searchForm.dataset.liveSearch) initLiveSearch(searchForm);
  }

  const logoutBtn = document.getElementById('logout-btn');
  if (logoutBtn) {
    logoutBtn.addEventListener('click', () => {
      fetch(logoutBtn.dataset.url, { method: 'POST', headers: csrfHeaders() })
        .then(() => { location.href = logoutBtn.dataset.redirect; });
    });
  }

  // Login/setup forms: a page left open long enough can outlive the session
  // its embedded CSRF token was bound to (browser restart drops the session
  // cookie, another tab rotates it). Swap in a token for the current session
  // right before submitting, so the first attempt succeeds instead of bouncing
  // through "Your session expired. Please try again."
  document.querySelectorAll('form[data-refresh-csrf]').forEach(form => {
    form.addEventListener('submit', e => {
      e.preventDefault();
      if (form.dataset.submitting) return;
      form.dataset.submitting = '1';
      fetch(form.dataset.refreshCsrf, { cache: 'no-store' })
        .then(r => r.json())
        .then(data => {
          const field = form.querySelector('input[name="csrf_token"]');
          if (field && data.csrf_token) field.value = data.csrf_token;
        })
        .catch(() => {}) // offline etc. - submit with the existing token
        .finally(() => form.submit());
    });
  });

  document.querySelectorAll('img[data-fallback]').forEach(img => {
    img.addEventListener('error', () => {
      const icon = document.createElement('i');
      icon.className = 'fa-solid fa-globe text-cyan-300';
      img.replaceWith(icon);
    });
  });

  document.querySelectorAll('[data-toggle-control]').forEach(toggle => {
    const input = document.getElementById(toggle.dataset.toggleInput);
    if (!input) return;

    syncToggleState(toggle, input);

    toggle.addEventListener('click', () => {
      input.checked = !input.checked;
      input.dispatchEvent(new Event('change', { bubbles: true }));
      syncToggleState(toggle, input);
    });

    input.addEventListener('change', () => {
      syncToggleState(toggle, input);
    });
  });

  document.querySelectorAll('button.delete-btn').forEach(btn => {
    btn.addEventListener('click', async () => {
      if (!await confirmModal(btn.dataset.confirm)) return;
      fetch(btn.dataset.url, { method: 'POST', headers: csrfHeaders() }).then(r => {
        if (r.ok) {
          location.reload();
        } else {
          r.json().then(data => showError('Cannot Delete', data.error));
        }
      });
    });
  });

  const testEmailBtn = document.getElementById('test-email-btn');
  if (testEmailBtn) {
    testEmailBtn.addEventListener('click', () => {
      const status = document.getElementById('test-email-status');
      testEmailBtn.disabled = true;
      status.textContent = 'Sending...';
      status.style.color = '';
      fetch(testEmailBtn.dataset.url, { method: 'POST', headers: csrfHeaders() })
        .then(r => r.json())
        .then(data => {
          status.textContent = data.ok ? 'Sent successfully!' : (data.error || 'Failed to send.');
          status.className = data.ok ? 'status-ok' : 'status-fail';
        })
        .catch(() => {
          status.textContent = 'Request failed.';
          status.className = 'status-fail';
        })
        .finally(() => { testEmailBtn.disabled = false; });
    });
  }

  const historyClearBtn = document.getElementById('history-clear-btn');

  document.querySelectorAll('button.history-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      document.getElementById('history-modal-title').textContent = btn.dataset.name + ' -Last 24h';
      // The modal is shared by every card, so point the Clear button at the
      // service being opened right now.
      historyClearBtn.dataset.url = btn.dataset.clearUrl;
      historyClearBtn.dataset.reloadUrl = btn.dataset.url;
      historyClearBtn.dataset.name = btn.dataset.name;
      showModal('history-modal');
      loadHistory(btn.dataset.url);
    });
  });

  if (historyClearBtn) {
    historyClearBtn.addEventListener('click', async () => {
      const message = `Clear all health check history for "${historyClearBtn.dataset.name}"? This cannot be undone.`;
      if (!await confirmModal(message)) return;
      historyClearBtn.disabled = true;
      fetch(historyClearBtn.dataset.url, { method: 'POST', headers: csrfHeaders() })
        .then(r => {
          if (!r.ok) {
            showError('Cannot Clear History', 'The history could not be cleared. Please try again.');
            return;
          }
          return loadHistory(historyClearBtn.dataset.reloadUrl);
        })
        .finally(() => { historyClearBtn.disabled = false; });
    });
  }

  const historyClose = document.getElementById('history-modal-close');
  if (historyClose) {
    historyClose.addEventListener('click', () => hideModal('history-modal'));
  }

  document.querySelectorAll('button.edit-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const card = btn.closest('.edit-card');
      const display = card.querySelector('.host-display, .category-display');
      const form = card.querySelector('.edit-form');
      display.classList.add('hidden');
      form.classList.remove('hidden');
    });
  });

  document.querySelectorAll('button.edit-cancel').forEach(btn => {
    btn.addEventListener('click', () => {
      const card = btn.closest('.edit-card');
      const display = card.querySelector('.host-display, .category-display');
      const form = card.querySelector('.edit-form');
      form.classList.add('hidden');
      display.classList.remove('hidden');
    });
  });

  document.querySelectorAll('button.credentials-btn').forEach(btn => {
    const article = btn.closest('article');
    const panel = article.querySelector('.credentials-panel');
    const usernameEl = panel.querySelector('.credentials-username');
    const passwordEl = panel.querySelector('.credentials-password');
    const errorEl = panel.querySelector('.credentials-error');
    const toggleBtn = panel.querySelector('.toggle-password-btn');
    const copyBtn = panel.querySelector('.copy-password-btn');
    const copyBtnHtml = copyBtn.innerHTML;
    let request = null;
    let plainPassword = '';
    let revealed = false;

    // Cached, so the copy button awaits the fetch the reveal button already
    // started rather than racing it or issuing a second request.
    const loadCredentials = () => {
      if (!request) {
        request = fetch(btn.dataset.url, { method: 'POST', headers: csrfHeaders() })
          .then(r => r.json())
          .then(data => {
            plainPassword = data.password || '';
            usernameEl.textContent = data.username || '-';
            passwordEl.textContent = plainPassword ? '••••••••' : '-';

            if (data.decrypt_failed) {
              errorEl.textContent = 'Stored password could not be decrypted. This usually means '
                + 'SECRET_KEY changed since it was saved (set APP_CREDENTIALS_KEY to keep the two '
                + 'independent). Re-enter the password on the service to fix it.';
              errorEl.classList.remove('hidden');
            }
            // Nothing to reveal or copy if the password is missing or unreadable.
            if (!plainPassword) {
              toggleBtn.classList.add('hidden');
              copyBtn.classList.add('hidden');
            }
            return data;
          });
      }
      return request;
    };

    btn.addEventListener('click', () => {
      if (panel.classList.contains('hidden')) {
        loadCredentials();
        panel.classList.remove('hidden');
        btn.innerHTML = '<i class="fa-solid fa-key mr-1"></i>Hide credentials';
      } else {
        panel.classList.add('hidden');
        btn.innerHTML = '<i class="fa-solid fa-key mr-1"></i>Show credentials';
      }
    });

    copyBtn.addEventListener('click', () => {
      loadCredentials().then(() => {
        if (!plainPassword) return;
        copyToClipboard(plainPassword).then(
          ok => flashButtonResult(copyBtn, copyBtnHtml, 'Copy password', ok));
      });
    });

    toggleBtn.addEventListener('click', () => {
      revealed = !revealed;
      passwordEl.textContent = revealed ? plainPassword : '••••••••';
      toggleBtn.title = revealed ? 'Hide password' : 'Show password';
      toggleBtn.setAttribute('aria-label', toggleBtn.title);
      toggleBtn.innerHTML = revealed
        ? '<i class="fa-solid fa-eye-slash"></i>'
        : '<i class="fa-solid fa-eye"></i>';
    });
  });

  // Environments page: sidebar tabs switch the visible list and keep the
  // URL hash in sync. Create/edit/delete POSTs redirect to
  // /environments#hosts or #categories, so the initial tab follows the
  // hash and a save lands back on the list you were working on.
  const envTabs = document.querySelectorAll('button.env-tab');
  if (envTabs.length) {
    const showEnvSection = (name) => {
      envTabs.forEach(tab => {
        const active = tab.dataset.envTab === name;
        tab.classList.toggle('env-tab-active', active);
        tab.setAttribute('aria-selected', String(active));
      });
      ['hosts', 'categories'].forEach(section => {
        const panel = document.getElementById(`panel-${section}`);
        if (panel) panel.classList.toggle('hidden', section !== name);
      });
    };

    envTabs.forEach(tab => {
      tab.addEventListener('click', () => {
        showEnvSection(tab.dataset.envTab);
        history.replaceState(null, '', `#${tab.dataset.envTab}`);
      });
    });

    const initial = location.hash.replace('#', '');
    showEnvSection(initial === 'categories' ? 'categories' : 'hosts');
  }

  // Environments page: the search bar filters rows whose data-search
  // (name + description) does not contain the query, in both panels.
  // Same substring semantics as the dashboard's live search, and the same
  // Ctrl+K focus shortcut (the input is named q like the dashboard's).
  const envSearch = document.getElementById('env-search');
  if (envSearch) {
    initSearchHotkey(document.getElementById('env-search-panel'));
    const envRows = [...document.querySelectorAll('.env-row')];
    const noMatchMsgs = [...document.querySelectorAll('.env-no-match')];

    const applyEnvFilter = () => {
      const q = envSearch.value.trim().toLowerCase();
      envRows.forEach(row => {
        row.classList.toggle('hidden', !(!q || (row.dataset.search || '').includes(q)));
      });
      // Panels that emptied while filtering get their own note.
      ['hosts', 'categories'].forEach(section => {
        const panel = document.getElementById(`panel-${section}`);
        if (!panel) return;
        const msg = panel.querySelector('.env-no-match');
        if (msg) msg.classList.toggle('hidden', !(q && !panel.querySelector('.env-row:not(.hidden)')));
      });
      noMatchMsgs.forEach(m => { if (!q) m.classList.add('hidden'); });
    };

    envSearch.addEventListener('input', applyEnvFilter);
  }

  // Environments page: the Add button in the search bar opens the add-item
  // modal. Backdrop click and the X close it; an open form is discarded,
  // which matches the modal being a scratch pad, not a saved draft.
  // Environments page: keep the sticky sidebar parked directly under the
  // sticky search bar. The bar's height varies (wrapping on narrow
  // screens), so its measured height + gap becomes the nav's sticky top.
  const envNav = document.querySelector('.env-nav');
  if (envNav && envSearch) {
    const bar = document.getElementById('env-search-panel');
    const pinEnvNav = () => {
      // The bar itself is pinned below the header by shared search-panel
      // CSS; park the nav under that pinned position, not the page top.
      const pinnedTop = parseFloat(getComputedStyle(bar).top) || 0;
      envNav.style.top = `${pinnedTop + bar.getBoundingClientRect().height + 12}px`;
    };
    pinEnvNav();
    window.addEventListener('resize', pinEnvNav);
    new ResizeObserver(pinEnvNav).observe(bar);
  }

  const envAddBtn = document.getElementById('env-add-btn');
  if (envAddBtn) {
    envAddBtn.addEventListener('click', () => showModal('env-add-modal'));
    document.getElementById('env-add-modal-close')
      .addEventListener('click', () => hideModal('env-add-modal'));
    document.getElementById('env-add-modal')
      .addEventListener('click', e => {
        if (e.target === e.currentTarget) hideModal('env-add-modal');
      });
  }

  // Single "Add" form (in the modal) posts to whichever endpoint the type
  // dropdown picks. The form's default action is already the hosts
  // endpoint, so it keeps working even without JavaScript.
  const envAddForm = document.getElementById('env-add-form');
  if (envAddForm) {
    const typeSelect = envAddForm.querySelector('select[name="record_type"]');
    if (typeSelect) {
      typeSelect.addEventListener('change', () => {
        const url = typeSelect.value === 'category'
          ? envAddForm.dataset.categoryAction
          : envAddForm.dataset.hostAction;
        envAddForm.action = url;
      });
    }
  }
});
