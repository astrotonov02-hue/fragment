(function () {
  'use strict';

  var THEME_PALETTES = {
    fragment: { name: 'Сумерки', bg: '#151c2d', card: '#242e43', header: '#1b2437', accent: '#a4baff', light: '#475e91', glow: '#574971', legacy: ['#248bda', '#0a84ff'] },
    midnight: { name: 'Графит', bg: '#17191e', card: '#292c34', header: '#1e2128', accent: '#c4ccd8', light: '#4b5360', glow: '#353c50', legacy: ['#0a84ff'] },
    ocean: { name: 'Прилив', bg: '#102129', card: '#213943', header: '#192f39', accent: '#9adddc', light: '#305f75', glow: '#31645f', legacy: ['#00c2ff'] },
    emerald: { name: 'Хвоя', bg: '#16231e', card: '#263a31', header: '#1c2e26', accent: '#b3d8ae', light: '#416450', glow: '#536041', legacy: ['#10b981'] },
    crimson: { name: 'Слива', bg: '#231b2b', card: '#3a2a42', header: '#2d2337', accent: '#deade4', light: '#654972', glow: '#754d60', legacy: ['#f43f5e'] },
    gold: { name: 'Янтарь', bg: '#231e1a', card: '#392f27', header: '#2c251f', accent: '#e9c497', light: '#73583e', glow: '#674842', legacy: ['#f59e0b'] }
  };

  function esc(value) {
    return String(value == null ? '' : value).replace(/[&<>"']/g, function (c) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c];
    });
  }

  window.LocalFormatPhone = function (phone) {
    return String(phone || '')
      .replace(/^(\+7)(\d{3})(\d{3})(\d{2})(\d{2})$/, '$1 $2 $3-$4-$5')
      .replace(/^(\+888)(\d{4})(\d{4})$/, '$1 $2 $3');
  };

  function themePalette(settings) {
    return Object.hasOwn(THEME_PALETTES, settings.theme) ? THEME_PALETTES[settings.theme] : THEME_PALETTES.fragment;
  }

  function themeAccent(settings) {
    var pal = themePalette(settings);
    var hex = String(settings.accent || '').toLowerCase();
    return /^#[0-9a-f]{6}$/.test(hex) && !pal.legacy.includes(hex) ? hex : pal.accent;
  }

  function accentInk(hex) {
    var channels = [1, 3, 5].map(function (offset) {
      var value = parseInt(hex.slice(offset, offset + 2), 16) / 255;
      return value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
    });
    return channels[0] * 0.2126 + channels[1] * 0.7152 + channels[2] * 0.0722 >= 0.18 ? '#141823' : '#fff';
  }

  function applyTheme(settings, options) {
    if (!settings) return;
    var pal = themePalette(settings);
    var accent = themeAccent(settings);
    var root = options?.element || document.documentElement;
    root.style.setProperty('--local-bg', pal.bg);
    root.style.setProperty('--local-card', pal.card);
    root.style.setProperty('--local-accent', accent);
    root.style.setProperty('--local-accent-ink', accentInk(accent));
    root.style.setProperty('--local-theme-light', pal.light);
    root.style.setProperty('--local-theme-glow', pal.glow);
    root.style.setProperty('--local-theme-header', pal.header);
    root.style.setProperty('--bg-color', pal.bg);
    if (options?.element) return;
    document.body.style.backgroundColor = pal.bg;
    var hdr = document.querySelector('.tm-header');
    if (hdr) hdr.style.backgroundColor = pal.header;
    if (!options?.preview) {
      try {
        localStorage.setItem('fragment_local_theme', JSON.stringify(settings));
        localStorage.setItem('fragment_local_theme_vars', JSON.stringify({ bg: pal.bg, card: pal.card, accent: accent, ink: accentInk(accent), light: pal.light, glow: pal.glow, header: pal.header }));
      } catch (e) {}
    }
  }
  window.LocalApplyTheme = applyTheme;
  window.LocalThemePalettes = THEME_PALETTES;
  window.LocalThemeAccent = themeAccent;

  try {
    var cached = localStorage.getItem('fragment_local_theme');
    if (cached) applyTheme(JSON.parse(cached));
  } catch (e) {}

  var style = document.createElement('style');
  style.textContent = [
    ':root { --local-bg: #151a21; --local-card: #1e252d; --local-accent: #248bda; }',
    '.btn-primary { background-color: var(--local-accent) !important; border-color: var(--local-accent) !important; color: var(--local-accent-ink, #fff) !important; }',
    '.accent-color, .tm-header-tab.tab-active { color: var(--local-accent) !important; border-color: var(--local-accent) !important; }',
    'dialog.local-fragment-dialog {',
    '  background: var(--local-card, #1a2026); color: #fff; border: 1px solid rgba(255,255,255,0.08);',
    '  border-radius: 14px; padding: 24px; max-width: 440px; width: calc(100% - 32px);',
    '  box-shadow: 0 20px 50px rgba(0,0,0,0.55); margin: auto;',
    '}',
    'dialog.local-fragment-dialog:modal { overscroll-behavior: contain; }',
    'dialog.local-fragment-dialog::backdrop {',
    '  background: rgba(11,14,18,0.72); backdrop-filter: blur(4px); overflow: hidden; overscroll-behavior: contain;',
    '}',
    '.local-dialog-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 14px; }',
    '.local-dialog-title { margin: 0; font-size: 20px; font-weight: 700; line-height: 1.25; }',
    '.local-dialog-close { background: rgba(255,255,255,0.08); border: 0; color: #aeb8c4; width: 32px; height: 32px; border-radius: 8px; font-size: 18px; line-height: 1; cursor: pointer; }',
    '.local-dialog-close:hover { background: rgba(255,255,255,0.15); color: #fff; }',
    '.local-dialog-meta { background: rgba(255,255,255,0.04); border-radius: 10px; padding: 14px 16px; margin-bottom: 16px; display: grid; gap: 8px; font-size: 14px; }',
    '.local-dialog-row { display: flex; justify-content: space-between; gap: 12px; align-items: center; }',
    '.local-dialog-label { color: #8c9aa9; }',
    '.local-dialog-val { font-weight: 600; text-align: right; }',
    '.local-dialog-actions { display: flex; gap: 10px; margin-top: 14px; flex-wrap: wrap; }',
    '.local-dialog-actions .btn { flex: 1; }',
    '.tm-catalog-grid.local-catalog-list { display: grid; grid-template-columns: 1fr; }',
    '.local-catalog-list .tm-grid-item { display: flex; align-items: center; }',
    '.local-catalog-list .tm-grid-item-thumb { width: 110px; flex: 0 0 110px; }',
    '.tm-main-filters-wrap.local-collections-open { display: block; }',
    '.local-header-bar { display: flex; align-items: center; gap: 10px; position: relative; }',
    '.local-nav-link { color: #8c9aa9 !important; font-size: 14px; font-weight: 600; text-decoration: none !important; padding: 6px 8px; border-radius: 8px; transition: color 0.15s, background 0.15s; white-space: nowrap; }',
    '.local-nav-link:hover, .local-nav-link.active { color: #fff !important; background: rgba(255,255,255,0.06); }',
    '.local-menu-wrap { position: relative; }',
    '.local-menu-btn { display: inline-flex; align-items: center; gap: 6px; background: rgba(255,255,255,0.07); color: #fff; border: 0; border-radius: 9px; padding: 7px 12px; font-size: 13px; font-weight: 600; cursor: pointer; }',
    '.local-menu-btn:hover { background: rgba(255,255,255,0.13); }',
    '.local-menu-drop { position: absolute; right: 0; top: calc(100% + 8px); min-width: 190px; background: #1e252d; border: 1px solid rgba(255,255,255,0.1); border-radius: 12px; padding: 6px; box-shadow: 0 14px 36px rgba(0,0,0,0.55); display: none; z-index: 9999; }',
    '.local-menu-drop.open { display: block; }',
    '.local-menu-drop a { display: block; padding: 8px 12px; border-radius: 8px; color: #e5ebf1 !important; font-size: 13px; font-weight: 600; text-decoration: none !important; }',
    '.local-menu-drop a:hover { background: rgba(255,255,255,0.08); color: #fff !important; }',
    '.local-toast-stack { position: fixed; right: 20px; bottom: 20px; z-index: 99999; display: flex; flex-direction: column; gap: 8px; pointer-events: none; }',
    '.local-toast-item { pointer-events: auto; background: rgba(26, 33, 42, 0.96); backdrop-filter: blur(12px); color: #fff; border: 1px solid rgba(255,255,255,0.12); border-radius: 12px; padding: 12px 16px; min-width: 240px; max-width: 360px; font-size: 13px; font-weight: 600; box-shadow: 0 14px 36px rgba(0,0,0,0.55); cursor: pointer; display: flex; align-items: center; gap: 10px; }',
    '.local-toast-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--local-accent, #248bda); flex-shrink: 0; }',
    '.tm-header-actions:not(.tm-header-actions-thin) { display: flex !important; align-items: center; gap: 6px; margin-left: auto; flex-shrink: 0; }',
    '.tm-header-actions-thin, .ton-auth-link, .login-link { display: none !important; }',
    '@media (max-width: 720px) {',
    '  .tm-header { padding: 0 10px !important; gap: 6px; flex-wrap: wrap; height: auto !important; min-height: 54px; }',
    '  .tm-header-tabs-wrap { order: 3; width: 100%; overflow-x: auto; }',
    '  .tm-header-actions { display: flex !important; margin-left: auto; }',
    '  .local-header-bar { gap: 6px; }',
    '  .local-nav-link { font-size: 12px; padding: 5px 7px; }',
    '  .local-menu-btn { font-size: 12px; padding: 6px 9px; max-width: 125px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }',
    '}',
    'html.frag-force-mobile body { max-width: 430px; margin: 0 auto !important; box-shadow: 0 0 0 1px rgba(255,255,255,0.08); min-height: 100vh; }',
    'html.frag-force-mobile .tm-header { padding: 0 10px !important; gap: 6px; flex-wrap: wrap; height: auto !important; }',
    'html.frag-force-mobile .tm-header-tabs-wrap { order: 3; width: 100%; overflow-x: auto; }',
    'html.frag-force-mobile .tk-wrap, html.frag-force-mobile .ios-shell, html.frag-force-mobile .tg-app { grid-template-columns: 1fr !important; flex-direction: column !important; }'
  ].join('\n');
  document.head.appendChild(style);

  var authStatus = null;
  var authRevision = 0;
  function renderHeaderBar(state) {
    if (state && typeof state.authenticated === 'boolean') authStatus = state.authenticated;
    var container = document.querySelector('.tm-header-actions');
    if (!container) return;
    var ton = state && state.user ? Number(state.user.ton_balance || 0).toLocaleString() : '0';
    var uname = state && state.user ? state.user.username : '...';
    var curP = location.pathname;
    function act(href) { return curP.indexOf(href) === 0 ? ' active' : ''; }

    container.innerHTML = [
      '<div class="local-header-bar">',
      '  <a href="/wallet" class="local-nav-link' + act('/wallet') + '">Tonkeeper</a>',
      '  <a href="/messages" id="local-chats-link" class="local-nav-link' + act('/messages') + '">Чаты</a>',
      (authStatus === false ? '  <button type="button" class="local-menu-btn" id="local-open-auth" style="background:var(--local-accent,#248bda) !important;color:var(--local-accent-ink,#fff) !important;">Войти / Рег.</button>' : ''),
      '  <div class="local-menu-wrap">',
      '    <button type="button" class="local-menu-btn" id="local-acc-btn">' + esc(uname) + ' <span style="opacity:.6;font-size:10px;">▾</span></button>',
      '    <div class="local-menu-drop" id="local-acc-drop">',
      '      <a href="/my/assets">Профиль</a>',
      '      <a href="/wallet">Tonkeeper Wallet</a>',
      '      <a href="/farm">TON Miner (Farm)</a>',
      '      <a href="/upgrade">NFT Upgrader</a>',
      '      <a href="/crash">Crash</a>',
      '      <a href="/mines">Mines</a>',
      '      <a href="/cow">Cow Road</a>',
      '      <a href="/market">P2P Market</a>',
      '      <a href="/cases">Cases</a>',
      '      <a href="/settings">Themes &amp; Settings</a>',
      '      <a href="#" id="local-view-toggle">' + (localStorage.getItem('frag_view_mode') === 'mobile' ? 'ПК вид' : 'Мобильный вид') + '</a>',
      (authStatus === true && ['@clouder', '@owner'].indexOf(uname.toLowerCase()) !== -1 ? '      <a href="/admin" style="color:#ffce75 !important;">Админ-панель</a>' : ''),
      (authStatus === true ? '      <a href="#" id="local-logout-btn" style="color:#ff6b6b !important;">Выйти</a>' : ''),
      (authStatus === false ? '      <a href="#" id="local-login-drop-btn" style="color:#6ab2f2 !important;">Войти / Регистрация</a>' : ''),
      '    </div>',
      '  </div>',
      '</div>'
    ].join('');
    var mainTabs = document.querySelector('.tm-header-tabs');
    var adsTab = mainTabs?.querySelector('a[href="/ads"]');
    if (mainTabs && !adsTab) {
      adsTab = document.createElement('a');
      adsTab.href = '/ads';
      adsTab.className = 'tm-header-tab';
      adsTab.textContent = 'Ads';
      mainTabs.append(adsTab);
    }
    // local-chats-link is always rendered in .local-header-bar

    var mBtn = document.getElementById('local-acc-btn');
    var mDrop = document.getElementById('local-acc-drop');
    if (mBtn && mDrop) {
      mBtn.addEventListener('click', function (e) { e.stopPropagation(); mDrop.classList.toggle('open'); });
      document.addEventListener('click', function () { mDrop.classList.remove('open'); });
    }
    var authBtn = document.getElementById('local-open-auth');
    if (authBtn) authBtn.addEventListener('click', function () { window.LocalFragmentAuthModal && window.LocalFragmentAuthModal('login'); });
    var dropLogin = document.getElementById('local-login-drop-btn');
    if (dropLogin) dropLogin.addEventListener('click', function (e) { e.preventDefault(); window.LocalFragmentAuthModal && window.LocalFragmentAuthModal('login'); });
    var viewToggle = document.getElementById('local-view-toggle');
    if (viewToggle) viewToggle.addEventListener('click', function (e) {
      e.preventDefault();
      var cur = localStorage.getItem('frag_view_mode') || 'auto';
      var next = cur === 'mobile' ? 'desktop' : 'mobile';
      localStorage.setItem('frag_view_mode', next);
      applyViewMode(next);
      viewToggle.textContent = next === 'mobile' ? 'ПК вид' : 'Мобильный вид';
      if (mDrop) mDrop.classList.remove('open');
    });
    var logoutBtn = document.getElementById('local-logout-btn');
    if (logoutBtn) logoutBtn.addEventListener('click', function (e) {
      e.preventDefault();
      fetch('/api/auth/logout', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' }).then(function () {
        sessionStorage.removeItem('frag_auth_skip');
        location.reload();
      });
    });
  }
  function applyViewMode(mode) {
    var vp = document.querySelector('meta[name="viewport"]');
    if (!vp) { vp = document.createElement('meta'); vp.name = 'viewport'; document.head.appendChild(vp); }
    if (mode === 'mobile') {
      document.documentElement.classList.add('frag-force-mobile');
      vp.setAttribute('content', 'width=device-width, initial-scale=1.0');
    } else if (mode === 'desktop') {
      document.documentElement.classList.remove('frag-force-mobile');
      vp.setAttribute('content', 'width=1180');
    } else {
      document.documentElement.classList.remove('frag-force-mobile');
      vp.setAttribute('content', 'width=device-width, initial-scale=1.0');
    }
  }
  try { var _vm = localStorage.getItem('frag_view_mode'); if (_vm) applyViewMode(_vm); } catch (e) {}
  window.LocalFragmentRefreshHeader = renderHeaderBar;
  try {
    var _hc = JSON.parse(localStorage.getItem('frag_profile_cache') || 'null');
    if (_hc && _hc.user) renderHeaderBar(_hc);
  } catch (e) {}

  if (location.pathname.indexOf('/messages') !== 0) {
    setInterval(function () {
      if (authStatus !== true) return;
      fetch('/api/messenger').then(function (r) { return r.json(); }).then(function (res) {
        if (!res || !res.ok || !res.chats) return;
        var seen = {};
        try { seen = JSON.parse(localStorage.getItem('tg_seen_msgs') || '{}'); } catch (e) {}
        var meLow = (res.me || '').toLowerCase();
        var unread = 0;
        var newest = null;
        res.chats.forEach(function (c) {
          var ms = c.messages || [];
          if (!ms.length) return;
          var lastSeenId = seen[c.id];
          var idx = lastSeenId ? ms.findIndex(function (m) { return m.id === lastSeenId; }) : (ms.length - 1);
          if (idx === -1) idx = -1;
          for (var i = idx + 1; i < ms.length; i++) {
            if ((ms[i].from || '').toLowerCase() !== meLow) {
              unread++;
              newest = ms[i];
            }
          }
          if (!lastSeenId && ms.length) {
            seen[c.id] = ms[ms.length - 1].id;
          }
        });
        try { localStorage.setItem('tg_seen_msgs', JSON.stringify(seen)); } catch (e) {}
        var lnk = document.getElementById('local-chats-link');
        if (lnk) {
          lnk.innerHTML = unread > 0
            ? 'Чаты <span style="background:#ff4d6d;color:#fff;font-size:10px;font-weight:700;padding:1px 6px;border-radius:99px;margin-left:4px;">' + unread + '</span>'
            : 'Чаты';
        }
        if (newest && window._lastNotifiedMsgId !== newest.id) {
          window._lastNotifiedMsgId = newest.id;
          if (typeof window.LocalFragmentToast === 'function') {
            window.LocalFragmentToast('💬 ' + (newest.from_name || newest.from) + ': ' + (newest.text || '').slice(0, 45));
          }
        }
      }).catch(function () {});
    }, 5000);
  }

  function injectUserListings(state) {
    var path = location.pathname;
    var targetKind = path.indexOf('/numbers') === 0 ? 'number'
      : (path.indexOf('/gifts') === 0 ? 'gift'
      : ((path === '/' || path === '/index.html') ? 'username' : null));
    if (!targetKind) return;
    var collection = path.indexOf('/gifts/') === 0 ? path.split('/')[2] : null;
    var container = targetKind === 'gift'
      ? document.querySelector('.tm-catalog-grid, .tm-catalog-grid-wrap, .local-gift-grid')
      : document.querySelector('table.tm-table tbody');
    if (!container) return;
    var myName = (state && state.user && state.user.username || '').toLowerCase();
    var items = (state.market_listings || state.listings || []).filter(function (listing) {
      if (listing.kind !== targetKind) return false;
      if (targetKind === 'gift' && collection && listing.item && listing.item.slug !== collection) return false;
      return true;
    });
    if (items.length) {
      container.querySelectorAll('tr:not(.tm-row-selectable), div[style*="grid-column:1/-1"]').forEach(function (el) { el.remove(); });
      if (targetKind === 'gift' && container.classList.contains('tm-catalog-grid-wrap')) {
        container.style.display = 'grid';
        container.style.gridTemplateColumns = 'repeat(auto-fill, minmax(190px, 1fr))';
        container.style.gap = '14px';
      }
    }
    items.forEach(function (l) {
      var href;
      if (targetKind === 'gift') {
        var slug = l.item.slug;
        var number = l.title.match(/#([0-9]+)$/)?.[1];
        if (!number) return;
        href = '/gift/' + encodeURIComponent(slug) + '-' + number;
      } else if (targetKind === 'username') {
        href = '/username/' + encodeURIComponent(l.title.replace(/^@/, ''));
      } else {
        href = '/number/' + l.title.replace(/\D/g, '');
      }

      var existing = Array.from(container.querySelectorAll('a[href]')).find(function (link) {
        return new URL(link.href).pathname === href;
      });
      if (existing) {
        var wrap = existing.closest('.tm-row-selectable, .tm-grid-item');
        if (wrap) wrap.remove();
      }
      var isMine = (l.seller || '').toLowerCase() === myName;

      if (targetKind === 'gift') {
        var card = document.createElement('a');
        card.href = href;
        card.className = 'tm-grid-item';
        card.style.cssText = 'display:block;background:var(--local-card,#1e252d);border:1px solid rgba(255,255,255,0.08);border-radius:12px;padding:14px;text-decoration:none;color:inherit;';
        if (isMine) card.dataset.listing = 'true';
        if (l.id) card.dataset.listingId = l.id;
        card.dataset.giftTitle = l.title;
        card.dataset.giftPrice = l.price;
        card.dataset.giftThumb = (l.item && l.item.thumb) || '/img/fragment_icon.svg';
        card.innerHTML = '<div class="tm-grid-item-thumb" style="background:' + esc((l.item && l.item.backdrop_bg) || 'rgba(255,255,255,0.04)') + ';border-radius:10px;padding:10px;text-align:center;"><img class="tm-grid-thumb" loading="lazy" style="width:110px;height:110px;object-fit:contain;" src="' +
          esc((l.item && l.item.thumb) || '/img/fragment_icon.svg') + '" alt="' + esc(l.title) + '"></div>' +
          '<div class="tm-grid-item-content" style="margin-top:8px;"><div class="tm-grid-item-name" style="font-weight:700;font-size:14px;">' + esc(l.title) + '</div>' +
          '<div style="display:flex;justify-content:space-between;align-items:center;margin-top:6px;"><span class="tm-grid-item-value tm-value icon-before icon-ton" style="font-weight:700;">' + l.price + '</span>' +
          '<span class="tm-grid-item-status" style="font-size:12px;color:#4cd964;font-weight:600;">' + (isMine ? 'Your Listing' : 'For sale') + '</span></div></div>';
        container.prepend(card);
        return;
      }

      var tr = document.createElement('tr');
      tr.className = 'tm-row-selectable';
      if (isMine) tr.dataset.listing = 'true';
      if (l.id) tr.dataset.listingId = l.id;
      var sub = targetKind === 'username' ? l.title.replace(/^@/, '') + '.t.me' : (isMine ? 'Your Listing' : (l.seller || 'P2P'));
      tr.innerHTML = [
        '<td><a href="' + href + '" class="table-cell"><div class="table-cell-value-row"><div class="table-cell-value tm-value">' + esc(l.title) + '</div></div><div class="table-cell-desc tm-nowrap"><span class="accent-color">' + esc(sub) + '</span></div></a></td>',
        '<td class="thin-last-col"><a href="' + href + '" class="table-cell"><div class="table-cell-value tm-value icon-before icon-ton">' + l.price + '</div><div class="table-cell-desc wide-only">&nbsp;· ' + esc(isMine ? 'Your Listing' : (l.seller || 'P2P')) + '</div></a></td>',
        '<td class="wide-last-col wide-only"><a href="' + href + '" class="table-cell"><div class="table-cell-value" style="color:#4cd964;font-weight:600;">For sale</div><div class="table-cell-desc">' + esc(l.seller || '@user') + '</div></a></td>'
      ].join('');
      container.prepend(tr);
    });
  }

  var currentState = null;
  function isItemOwned(type, title) {
    if (!currentState || !title) return false;
    var t = String(title).trim().toLowerCase();
    if (type === 'username') {
      var u = t.charAt(0) === '@' ? t : '@' + t;
      return (currentState.owned_usernames || []).some(function (x) { return (x.name || '').toLowerCase() === u; });
    }
    if (type === 'number') {
      var d = t.replace(/\D/g, '');
      return (currentState.owned_numbers || []).some(function (x) { return (x.number || '').replace(/\D/g, '') === d; });
    }
    if (type === 'gift') {
      return (currentState.owned_gifts || []).some(function (x) { return (x.title || '').toLowerCase() === t; });
    }
    return false;
  }

  var stateRequestRevision = authRevision;
  fetch('/api/state')
    .then(function (r) {
      if (!r.ok) throw new Error('State unavailable');
      return r.json();
    })
    .then(function (s) {
      if (stateRequestRevision !== authRevision) return;
      currentState = s;
      applyTheme(s.settings);
      try { if (s && s.authenticated && s.user) localStorage.setItem('frag_profile_cache', JSON.stringify(s)); } catch (e) {}
      renderHeaderBar(s);
      injectUserListings(s);
      applyCatalogFilters();
      bindGiftThumbnails(s.available_gifts || []);
      if (s && s.authenticated && s.user && s.user.username) {
        localStorage.setItem('tg_messenger_me', s.user.username);
      } else if (s && s.authenticated === false) {
        window.LocalFragmentAuthModal && window.LocalFragmentAuthModal('login', true);
      }
    })
    .catch(function () {
      if (stateRequestRevision === authRevision) renderHeaderBar(null);
    });

  var toastStack = document.createElement('div');
  toastStack.className = 'local-toast-stack';
  document.body.appendChild(toastStack);

  window.LocalToast = function (msg) {
    var item = document.createElement('div');
    item.className = 'local-toast-item';
    var isErr = /\u043e\u0448\u0438\u0431|\u043d\u0435\u0434\u043e\u0441\u0442\u0430\u0442|\u0437\u0430\u043d\u044f\u0442|\u043d\u0435\u043b\u044c\u0437|\u043d\u0443\u0436\u043d\u043e|\u043d\u0435\u0432\u0435\u0440\u043d|error/i.test(String(msg));
    
    item.innerHTML = '<span class="local-toast-dot" style="background:' + (isErr ? '#ff5e5e' : 'var(--local-accent, #248bda)') + ';"></span><span>' + String(msg).replace(/</g, '&lt;') + '</span>';
    item.addEventListener('click', function () { item.remove(); });
    toastStack.appendChild(item);
    setTimeout(function () { item.remove(); }, 3400);
  };
  window.alert = function (msg) { window.LocalToast(msg); };

  var dialog = document.createElement('dialog');
  dialog.className = 'local-fragment-dialog';
  dialog.setAttribute('closedby', 'any');
  dialog.setAttribute('aria-labelledby', 'local-dialog-title');
  dialog.innerHTML = [
    '<div class="local-dialog-head">',
    '  <h1 id="local-dialog-title" class="local-dialog-title">Fragment</h1>',
    '  <button type="button" class="local-dialog-close" aria-label="Close">&times;</button>',
    '</div>',
    '<div class="local-dialog-body"></div>'
  ].join('');
  document.body.appendChild(dialog);

  var titleEl = dialog.querySelector('#local-dialog-title');
  var bodyEl = dialog.querySelector('.local-dialog-body');
  dialog.querySelector('.local-dialog-close').addEventListener('click', function () { dialog.close(); });

  if (!('closedBy' in HTMLDialogElement.prototype)) {
    var outside = function (e) {
      var r = dialog.getBoundingClientRect();
      return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
    };
    var pressedOutside = false;
    dialog.addEventListener('pointerdown', function (e) { pressedOutside = outside(e); });
    dialog.addEventListener('pointerup', function (e) { if (pressedOutside && outside(e)) dialog.close(); });
  }

  function openModal(title, html) {
    titleEl.textContent = title;
    bodyEl.innerHTML = html;
    dialog.showModal();
  }

  var headerMenu = document.querySelector('.js-header-menu');
  var menuTriggers = {
    '.js-header-menu-button': '.js-header-menu',
    '.js-pay-for-ads': '.js-pay-for-ads-popup',
    '.js-howtopay-ton': '.js-how-to-pay-ton-popup',
    '.js-get-ad-rewards': '.js-how-to-get-rewards-popup'
  };
  var activePopup;
  Object.keys(menuTriggers).forEach(function (selector) {
    var popup = document.querySelector(menuTriggers[selector]);
    document.querySelectorAll(selector).forEach(function (trigger) {
      if (!popup) return;
      trigger.addEventListener('click', function () {
        if (activePopup) activePopup.classList.add('hide');
        activePopup = popup;
        popup.classList.remove('hide');
      });
    });
  });
  function closePopup() {
    if (!activePopup) return;
    activePopup.classList.add('hide');
    activePopup = null;
  }
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') closePopup();
  });
  document.addEventListener('click', function (e) {
    if (!activePopup) return;
    if (e.target === activePopup || e.target.closest('.popup-cancel-btn, .js-header-menu-close-button')) closePopup();
  });
  var mobileWallet = headerMenu?.querySelector('.ton-auth-link');
  if (mobileWallet) mobileWallet.addEventListener('click', function () { location.href = '/wallet'; });
  document.querySelector('.tm-header-actions-thin .ton-auth-link')?.addEventListener('click', function () {
    location.href = '/wallet';
  });

  var searchForm = document.querySelector('.js-main-search-form');
  var searchInput = searchForm && searchForm.querySelector('.tm-search-input');
  var clearBtn = document.querySelector('.js-form-clear');

  var searchParams = new URLSearchParams(location.search);
  var collectionSearch = document.querySelector('.js-main-filter-search-field');
  var collectionButton = document.querySelector('.js-choose-collection-btn');

  function applyCatalogFilters() {
    var query = searchInput ? searchInput.value.toLowerCase().trim().replace(/^@/, '') : '';
    var filter = searchParams.get('filter');
    var sort = searchParams.get('sort');
    var results = Array.from(document.querySelectorAll('tr.tm-row-selectable, .tm-grid-item'));
    results.forEach(function (item) {
      var statusText = item.querySelector('.tm-grid-item-status');
      var timer = item.querySelector('.tm-timer time');
      var status = item.dataset.listing ? 'sale' : timer ? 'auction' : '';
      if (statusText) {
        var statuses = { 'sold': 'sold', 'on auction': 'auction', 'auction': 'auction', 'for sale': 'sale' };
        status = statuses[statusText.textContent.trim().toLowerCase()] || status;
      }
      var match = item.textContent.toLowerCase().includes(query);
      if (query && /^\+?[\d -]+$/.test(query) && item.querySelector('a[href^="/number/"]')) {
        match = item.querySelector('.tm-value').textContent.replace(/\D/g, '').includes(query.replace(/\D/g, ''));
      }
      item.style.display = match && (!filter || filter === status) ? '' : 'none';
    });

    var sortValue = function (item) {
      if (sort === 'price_asc' || sort === 'price_desc') {
        return parseTonNumber(item.querySelector('.icon-ton')?.textContent || '');
      }
      var date = item.querySelector('time');
      return Date.parse(date?.dateTime) || (sort === 'ending' ? Infinity : 0);
    };
    if (['price_asc', 'price_desc', 'ending', 'listed'].includes(sort)) {
      var direction = sort === 'price_desc' || sort === 'listed' ? -1 : 1;
      var parents = new Set(results.map(function (item) { return item.parentNode; }));
      parents.forEach(function (parent) {
        results.filter(function (item) { return item.parentNode === parent; })
          .sort(function (a, b) { return direction * (sortValue(a) - sortValue(b)); })
          .forEach(function (item) { parent.appendChild(item); });
      });
    }
    var grid = document.querySelector('.tm-catalog-grid');
    if (grid) grid.classList.toggle('local-catalog-list', searchParams.get('view') === 'list');
    document.querySelectorAll('.js-main-search-dd-item[data-field]').forEach(function (link) {
      var field = link.dataset.field;
      if (!searchParams.has(field)) return;
      var active = link.dataset.value === searchParams.get(field);
      (link.closest('li') || link).classList.toggle('selected', active);
      var toggle = link.closest('.tm-dropdown')?.querySelector('.dropdown-toggle');
      if (active && toggle) toggle.textContent = link.textContent;
    });
  }

  if (searchInput) {
    searchInput.value = searchParams.get('query') || searchInput.value;
    searchInput.addEventListener('input', applyCatalogFilters);
  }
  if (clearBtn && searchInput) clearBtn.addEventListener('click', function () {
    searchInput.value = '';
    applyCatalogFilters();
  });
  if (searchForm) searchForm.addEventListener('submit', function (e) {
    e.preventDefault();
    applyCatalogFilters();
  });
  document.querySelectorAll('.js-main-search-dd-item[data-field]').forEach(function (link) {
    link.addEventListener('click', function (e) {
      e.preventDefault();
      searchParams.set(link.dataset.field, link.dataset.value);
      if (searchInput && searchInput.value) searchParams.set('query', searchInput.value);
      else searchParams.delete('query');
      history.replaceState(null, '', location.pathname + '?' + searchParams);
      applyCatalogFilters();
    });
  });
  if (collectionSearch) {
    var filterCollections = function () {
      var query = collectionSearch.value.trim().toLowerCase();
      document.querySelectorAll('.js-choose-collection-item').forEach(function (item) {
        item.style.display = item.textContent.toLowerCase().includes(query) ? '' : 'none';
      });
    };
    collectionSearch.addEventListener('input', filterCollections);
    document.querySelector('.js-main-filter-search-clear')?.addEventListener('click', function () {
      collectionSearch.value = '';
      filterCollections();
    });
  }
  if (collectionButton) collectionButton.addEventListener('click', function () {
    document.querySelector('.tm-main-filters-wrap')?.classList.toggle('local-collections-open');
  });
  applyCatalogFilters();

  function bindGiftThumbnails(available) {
    document.querySelectorAll('.tm-grid-item img[src^="https://nft.fragment.com/"]').forEach(function (img) {
      var slug = img.closest('a').pathname.match(/^\/gift\/([a-z0-9_-]+)-[0-9]+$/i)?.[1];
      if (!slug) return;
      img.addEventListener('error', function () {
        img.addEventListener('error', function () { img.src = '/img/fragment_icon.svg'; }, { once: true });
        img.src = available.includes(slug) ? '/file/gifts/' + slug + '/thumb.webp' : '/img/fragment_icon.svg';
      }, { once: true });
      if (img.complete && !img.naturalWidth) img.dispatchEvent(new Event('error'));
    });
  }

  function parseTonNumber(str) {
    var n = parseFloat(String(str || '0').replace(/[^0-9.]/g, ''));
    return isNaN(n) ? 100 : n;
  }

  document.addEventListener('click', function (e) {
    var link = e.target.closest('a[href^="/username/"], a[href^="/number/"], a[href^="/gift/"]');
    if (!link || dialog.contains(link) || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;

    e.preventDefault();
    var href = link.getAttribute('href') || '';
    var itemType = href.indexOf('/number/') === 0 ? 'number' : (href.indexOf('/gift/') === 0 ? 'gift' : 'username');

    var title, tonRaw, usd, timeStr, unavailable, thumb;
    if (itemType === 'gift') {
      var cleanHref = href.split('?')[0];
      var nameEl = link.querySelector('.item-name');
      var numEl = link.querySelector('.item-num');
      var domTitle = nameEl ? (nameEl.textContent.trim() + (numEl ? ' ' + numEl.textContent.trim() : '')) : '';
      title = link.getAttribute('data-gift-title') || domTitle || cleanHref.replace('/gift/', '');
      var priceEl = link.querySelector('.tm-grid-item-value.icon-ton, .icon-ton');
      tonRaw = link.getAttribute('data-gift-price') || (priceEl ? priceEl.textContent.trim() : '50');
      var imgEl = link.querySelector('img');
      thumb = link.getAttribute('data-gift-thumb') || (imgEl ? imgEl.getAttribute('src') : '/img/fragment_icon.svg');
      usd = '';
      var statusEl = link.querySelector('.tm-grid-item-status');
      timeStr = statusEl ? statusEl.textContent.trim() : 'Instant Buy';
      if (statusEl && statusEl.classList.contains('tm-status-unavail')) unavailable = 'Продано';
    } else {
      var row = link.closest('tr') || link;
      var valEl = row.querySelector('.tm-value');
      var tonEl = row.querySelector('.icon-ton');
      var usdEl = row.querySelector('.wide-only.table-cell-desc');
      var timerEl = row.querySelector('time');
      title = valEl ? valEl.textContent.trim() : href;
      tonRaw = tonEl ? tonEl.textContent.trim() : '100';
      usd = usdEl ? usdEl.textContent.trim() : '';
      timeStr = timerEl ? timerEl.textContent.trim() + ' left' : 'Auction';
      if (row.dataset.listing) unavailable = 'Ваше объявление';
    }

    var priceNum = parseTonNumber(tonRaw);
    if (link.dataset.listing) unavailable = 'Ваше объявление';
    if (isItemOwned(itemType, title)) unavailable = 'Уже куплено ✓';

    openModal(title, [
      '<div class="local-dialog-meta">',
      (thumb ? '<div style="text-align:center;margin-bottom:6px;"><img src="' + esc(thumb) + '" style="width:72px;height:72px;object-fit:contain;"></div>' : ''),
      '  <div class="local-dialog-row"><span class="local-dialog-label">Item</span><span class="local-dialog-val">' + esc(title) + '</span></div>',
      '  <div class="local-dialog-row"><span class="local-dialog-label">Price / Bid</span><span class="local-dialog-val icon-before icon-ton">' + esc(tonRaw) + (usd ? ' (' + esc(usd) + ')' : '') + '</span></div>',
      '  <div class="local-dialog-row"><span class="local-dialog-label">Status</span><span class="local-dialog-val">' + esc(unavailable || timeStr) + '</span></div>',
      '</div>',
      '<div id="local-buy-msg" style="font-size:13px;margin-bottom:8px;"></div>',
      '<div class="local-dialog-actions">',
      (unavailable
        ? '  <button type="button" id="local-buy-btn" class="btn btn-default" disabled>' + esc(unavailable) + '</button>'
        : '  <button type="button" id="local-buy-btn" class="btn btn-primary">Buy (' + priceNum + ' TON)</button>'),
      '  <a href="' + esc(href.split('?')[0]) + '" class="btn btn-default">Страница лота</a>',
      '</div>'
    ].join(''));

    var buyBtn = document.getElementById('local-buy-btn');
    var msgEl = document.getElementById('local-buy-msg');
    if (!unavailable) buyBtn.addEventListener('click', function () {
      buyBtn.disabled = true;
      buyBtn.textContent = 'Processing...';
      var lidEl = link.closest('[data-listing-id]');
      var listingId = lidEl ? lidEl.dataset.listingId : '';
      fetch(listingId ? '/api/market/buy' : '/api/buy', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(listingId ? { id: listingId } : {
          lot: new URL(link.href).pathname, price: priceNum
        })
      })
      .then(function (r) { return r.json(); })
      .then(function (res) {
        if (res.ok) {
          currentState = res.state;
          renderHeaderBar(res.state);
          msgEl.innerHTML = '<span style="color:#4cd964;">Куплено! Добавлено в <a href="/my/assets" style="color:var(--local-accent);text-decoration:underline;">My Assets</a>.</span>';
          buyBtn.textContent = 'Куплено ✓';
        } else {
          msgEl.innerHTML = '<span style="color:#ff5e5e;">' + esc(res.error || 'Ошибка') + '</span>';
          buyBtn.disabled = false;
          buyBtn.textContent = 'Buy (' + priceNum + ' TON)';
        }
      })
      .catch(function () {
        msgEl.textContent = 'Сервер недоступен';
        buyBtn.textContent = 'Buy (' + priceNum + ' TON)';
        buyBtn.disabled = false;
      });
    });
  }, true);
  function injectStarsAndPremiumWidget() {
    var path = location.pathname;
    var main = document.querySelector('main.tm-main, .tm-main');
    if (!main || document.getElementById('local-sp-widget')) return;

    if (path.indexOf('/stars') === 0) {
      var card = document.createElement('div');
      card.id = 'local-sp-widget';
      card.style.cssText = 'max-width:560px;margin:20px auto;background:var(--local-card,#1e252d);border:1px solid rgba(255,255,255,0.08);border-radius:16px;padding:22px;';
      card.innerHTML = [
        '<h2 style="margin:0 0 12px;font-size:20px;font-weight:700;">Купить Telegram Stars</h2>',
        '<div style="display:flex;gap:10px;margin-bottom:12px;flex-wrap:wrap;">',
        '  <button type="button" class="btn btn-default js-st-preset" data-qty="100">★ 100</button>',
        '  <button type="button" class="btn btn-default js-st-preset" data-qty="500">★ 500</button>',
        '  <button type="button" class="btn btn-default js-st-preset" data-qty="1000">★ 1,000</button>',
        '  <button type="button" class="btn btn-default js-st-preset" data-qty="5000">★ 5,000</button>',
        '</div>',
        '<div style="display:flex;gap:10px;align-items:center;">',
        '  <input type="number" id="local-st-qty" class="form-control tm-input" value="500" min="50" max="1000000" step="1" required style="flex:1;">',
        '  <button type="button" id="local-st-go" class="btn btn-primary" style="font-weight:700;">Купить Stars</button>',
        '</div>',
        '<div id="local-st-msg" style="margin-top:10px;font-size:13px;"></div>'
      ].join('');
      main.insertBefore(card, main.firstChild);

      card.querySelectorAll('.js-st-preset').forEach(function (b) {
        b.addEventListener('click', function () {
          document.getElementById('local-st-qty').value = b.getAttribute('data-qty');
        });
      });
      document.getElementById('local-st-go').addEventListener('click', function () {
        var input = document.getElementById('local-st-qty');
        if (!input.reportValidity()) return;
        var qty = input.valueAsNumber;
        var cost = Math.floor((qty * 3 + 1) / 2) / 100;
        var button = this;
        var msg = document.getElementById('local-st-msg');
        button.disabled = true;
        fetch('/api/buy', {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ type: 'stars', title: qty + ' Telegram Stars', stars: qty, price: cost })
        }).then(function (r) { return r.json(); }).then(function (res) {
          if (res.ok) {
            currentState = res.state; renderHeaderBar(res.state);
            msg.innerHTML = '<span style="color:#4cd964;">Куплено ★ ' + qty + ' за ' + cost + ' TON! Баланс обновлён в <a href="/my/assets" style="color:var(--local-accent);text-decoration:underline;">профиле</a>.</span>';
          } else {
            msg.innerHTML = '<span style="color:#ff5e5e;">' + esc(res.error || 'Ошибка') + '</span>';
          }
        }).catch(function () {
          msg.textContent = 'Сервер недоступен';
        }).finally(function () {
          button.disabled = false;
        });
      });
    } else if (path.indexOf('/premium') === 0) {
      var pcard = document.createElement('div');
      pcard.id = 'local-sp-widget';
      pcard.style.cssText = 'max-width:560px;margin:20px auto;background:var(--local-card,#1e252d);border:1px solid rgba(255,255,255,0.08);border-radius:16px;padding:22px;';
      pcard.innerHTML = [
        '<h2 style="margin:0 0 12px;font-size:20px;font-weight:700;">Telegram Premium</h2>',
        '<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-bottom:14px;">',
        '  <button type="button" class="btn btn-default js-pr-buy" data-mo="3" data-cost="16">3 мес.<br><strong>16 TON</strong></button>',
        '  <button type="button" class="btn btn-default js-pr-buy" data-mo="6" data-cost="22">6 мес.<br><strong>22 TON</strong></button>',
        '  <button type="button" class="btn btn-primary js-pr-buy" data-mo="12" data-cost="38">12 мес.<br><strong>38 TON</strong></button>',
        '</div>',
        '<div id="local-pr-msg" style="font-size:13px;"></div>'
      ].join('');
      main.insertBefore(pcard, main.firstChild);

      pcard.querySelectorAll('.js-pr-buy').forEach(function (b) {
        b.addEventListener('click', function () {
          var mo = parseInt(b.getAttribute('data-mo'), 10);
          var cost = parseFloat(b.getAttribute('data-cost'));
          var msg = document.getElementById('local-pr-msg');
          var buttons = pcard.querySelectorAll('.js-pr-buy');
          buttons.forEach(function (button) { button.disabled = true; });
          fetch('/api/buy', {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ type: 'premium', title: 'Telegram Premium (' + mo + ' мес.)', months: mo, price: cost })
          }).then(function (r) { return r.json(); }).then(function (res) {
            if (res.ok) {
              currentState = res.state; renderHeaderBar(res.state);
              msg.innerHTML = '<span style="color:#4cd964;">Telegram Premium +' + mo + ' мес. активирован! Смотри в <a href="/my/assets" style="color:var(--local-accent);text-decoration:underline;">профиле</a>.</span>';
            } else {
              msg.innerHTML = '<span style="color:#ff5e5e;">' + esc(res.error || 'Ошибка') + '</span>';
            }
          }).catch(function () {
            msg.textContent = 'Сервер недоступен';
          }).finally(function () {
            buttons.forEach(function (button) { button.disabled = false; });
          });
        });
      });
    }
  }

  window.LocalFragmentAuthModal = function (startTab, required) {
    ensureModalCss();
    if (document.getElementById('lf-auth-bg')) return;

    var tab = startTab === 'register' ? 'register' : 'login';
    var dialog = document.createElement('dialog');
    dialog.id = 'lf-auth-bg';
    dialog.className = 'lf-auth';
    dialog.setAttribute('aria-labelledby', 'lf-auth-title');
    dialog.innerHTML = [
      '<header class="lf-auth-head">',
      '  <span class="lf-auth-brand"><img src="/img/fragment_icon.svg" alt="">Fragment ID</span>',
      '  <button type="button" class="lf-auth-close" id="lf-auth-close" aria-label="Закрыть">×</button>',
      '</header>',
      '<h1 id="lf-auth-title"></h1>',
      '<div class="lf-auth-tabs" role="group" aria-label="Режим авторизации">',
      '  <button type="button" id="lf-tab-login">Вход</button>',
      '  <button type="button" id="lf-tab-reg">Регистрация</button>',
      '</div>',
      '<form class="lf-auth-form">',
      '  <div class="lf-auth-field">',
      '    <label for="lf-auth-phone" id="lf-auth-phone-label">Номер телефона</label>',
      '    <input type="tel" id="lf-auth-phone" name="phone" autocomplete="username" maxlength="24" required>',
      '  </div>',
      '  <div class="lf-auth-field" id="lf-auth-user-wrap" hidden>',
      '    <label for="lf-auth-user" id="lf-auth-user-label">Юзернейм профиля</label>',
      '    <input id="lf-auth-user" name="username" placeholder="@username" autocapitalize="off" spellcheck="false">',
      '  </div>',
      '  <div class="lf-auth-field" id="lf-auth-name-wrap" hidden>',
      '    <label for="lf-auth-name">Имя профиля</label>',
      '    <input id="lf-auth-name" name="name" placeholder="Как к вам обращаться" autocomplete="nickname">',
      '  </div>',
      '  <div class="lf-auth-field">',
      '    <label for="lf-auth-pass">Пароль</label>',
      '    <div class="lf-auth-password">',
      '      <input type="password" id="lf-auth-pass" name="password" required>',
      '      <button type="button" id="lf-auth-reveal" aria-label="Показать пароль" aria-pressed="false">Показать</button>',
      '    </div>',
      '  </div>',
      '  <div class="lf-auth-field" id="lf-auth-captcha-wrap" hidden>',
      '    <label for="lf-auth-captcha">Введите 6 цифр с картинки</label>',
      '    <div class="lf-auth-captcha-row">',
      '      <img id="lf-auth-captcha-img" alt="Изображение проверочного кода" width="166" height="48" hidden>',
      '      <button type="button" id="lf-auth-captcha-ref" aria-label="Обновить проверочный код" title="Обновить проверочный код">↻</button>',
      '      <input id="lf-auth-captcha" name="captcha_answer" inputmode="numeric" pattern="[0-9]{6}" maxlength="6" placeholder="6 цифр" autocomplete="off" disabled>',
      '    </div>',
      '    <small id="lf-auth-captcha-status" role="status"></small>',
      '  </div>',
      '  <div class="lf-auth-bonus" id="lf-auth-bonus" hidden><span>Стартовый баланс</span><strong>+1 TON</strong></div>',
      '  <p class="lf-auth-error" id="lf-auth-err" role="alert"></p>',
      '  <button type="submit" class="lf-auth-submit" id="lf-auth-go"></button>',
      '</form>',
      '<button type="button" class="lf-auth-legacy" id="lf-auth-legacy">Привязать номер старого аккаунта</button>'
    ].join('');
    document.body.appendChild(dialog);

    var form = dialog.querySelector('form');
    var title = dialog.querySelector('#lf-auth-title');
    var closeButton = dialog.querySelector('#lf-auth-close');
    var loginTab = dialog.querySelector('#lf-tab-login');
    var registerTab = dialog.querySelector('#lf-tab-reg');
    var legacyButton = dialog.querySelector('#lf-auth-legacy');
    var nameWrap = dialog.querySelector('#lf-auth-name-wrap');
    var bonus = dialog.querySelector('#lf-auth-bonus');
    var phone = form.elements.phone;
    var username = form.elements.username;
    var userWrap = dialog.querySelector('#lf-auth-user-wrap');
    var password = form.elements.password;
    var reveal = dialog.querySelector('#lf-auth-reveal');
    var submit = dialog.querySelector('#lf-auth-go');
    var error = dialog.querySelector('#lf-auth-err');
    var capWrap = dialog.querySelector('#lf-auth-captcha-wrap');
    var capImg = dialog.querySelector('#lf-auth-captcha-img');
    var capRef = dialog.querySelector('#lf-auth-captcha-ref');
    var capInput = dialog.querySelector('#lf-auth-captcha');
    var capStatus = dialog.querySelector('#lf-auth-captcha-status');
    var capId = '';
    var capLoading = false;
    var captchaTabs = new Set(['register']);

    function clearCaptcha() {
      capId = '';
      capImg.hidden = true;
      capInput.value = '';
      capInput.disabled = true;
    }

    async function loadCaptcha() {
      if (capLoading) return;
      clearCaptcha();
      capLoading = capRef.disabled = true;
      capStatus.textContent = 'Загружаем код…';
      try {
        var response = await fetch('/api/auth/captcha');
        var result = await response.json();
        if (!result.ok) throw new Error(result.error || 'Не удалось загрузить код.');
        capImg.src = result.image;
        capImg.hidden = false;
        capId = result.captcha_id;
        capInput.disabled = capWrap.hidden;
        capStatus.textContent = '';
      } catch (e) {
        capStatus.textContent = e instanceof TypeError || e instanceof SyntaxError
          ? 'Не удалось загрузить код. Нажмите «Обновить» ещё раз.' : e.message;
      } finally {
        capLoading = capRef.disabled = false;
      }
    }
    capRef.onclick = loadCaptcha;

    function syncCaptcha() {
      var needed = captchaTabs.has(tab);
      capWrap.hidden = !needed;
      capInput.required = needed;
      capInput.disabled = !needed || !capId;
      if (needed && !capId) loadCaptcha();
    }

    function showPassword(visible) {
      password.type = visible ? 'text' : 'password';
      reveal.textContent = visible ? 'Скрыть' : 'Показать';
      reveal.setAttribute('aria-label', visible ? 'Скрыть пароль' : 'Показать пароль');
      reveal.setAttribute('aria-pressed', visible);
    }

    function syncTab() {
      var registering = tab === 'register';
      var migrating = tab === 'migrate';
      title.textContent = registering ? 'Создать аккаунт' : migrating ? 'Привязать номер' : 'Войти в аккаунт';
      loginTab.setAttribute('aria-pressed', tab === 'login');
      registerTab.setAttribute('aria-pressed', registering);
      nameWrap.hidden = !registering;
      syncCaptcha();
      bonus.hidden = !registering;
      userWrap.hidden = !(registering || migrating);
      username.required = !userWrap.hidden;
      username.autocomplete = migrating ? 'username' : 'off';
      dialog.querySelector('#lf-auth-user-label').textContent = migrating ? 'Прежний юзернейм' : 'Юзернейм профиля';
      dialog.querySelector('#lf-auth-phone-label').textContent = migrating ? 'Базовый номер +7' : 'Номер телефона';
      phone.autocomplete = migrating ? 'tel' : 'username';
      phone.placeholder = tab === 'login' ? '+7 или +888' : '+7 999 123-45-67';
      password.autocomplete = registering ? 'new-password' : 'current-password';
      password.placeholder = registering ? 'Минимум 4 символа' : 'Введите пароль';
      submit.textContent = registering ? 'Зарегистрироваться' : migrating ? 'Привязать и войти' : 'Войти';
      legacyButton.hidden = tab !== 'login';
      showPassword(false);
      error.textContent = '';
    }

    loginTab.onclick = function () { tab = 'login'; syncTab(); };
    registerTab.onclick = function () { tab = 'register'; syncTab(); };
    legacyButton.onclick = function () { tab = 'migrate'; syncTab(); };
    reveal.onclick = function () { showPassword(password.type !== 'text'); };

    function closeAuth() {
      if (required || submit.disabled) return;
      sessionStorage.setItem('frag_auth_skip', '1');
      dialog.close();
    }

    closeButton.hidden = !!required;
    closeButton.onclick = closeAuth;
    dialog.addEventListener('cancel', function (event) {
      event.preventDefault();
      closeAuth();
    });
    dialog.addEventListener('click', function (event) {
      if (event.target !== dialog) return;
      var bounds = dialog.getBoundingClientRect();
      if (event.clientX < bounds.left || event.clientX > bounds.right ||
          event.clientY < bounds.top || event.clientY > bounds.bottom) closeAuth();
    });
    dialog.addEventListener('close', function () { dialog.remove(); });

    form.addEventListener('submit', function (event) {
      event.preventDefault();
      if (submit.disabled) return;
      var payload = { phone: phone.value.trim(), password: password.value };
      if (tab !== 'login') payload.username = username.value.trim();
      if (tab === 'register') payload.name = form.elements.name.value.trim();
      if (captchaTabs.has(tab)) {
        if (!capId) {
          error.textContent = 'Загрузите новый проверочный код.';
          return;
        }
        payload.captcha_id = capId;
        payload.captcha_answer = capInput.value.trim();
      }
      error.textContent = '';
      if (tab === 'register' && payload.password.length < 4) {
        error.textContent = 'Пароль должен содержать минимум 4 символа.';
        password.focus();
        return;
      }
      submit.disabled = loginTab.disabled = registerTab.disabled = legacyButton.disabled = true;
      if (captchaTabs.has(tab)) capRef.disabled = true;
      submit.textContent = tab === 'register' ? 'Создаём аккаунт…' : tab === 'migrate' ? 'Привязываем номер…' : 'Входим…';
      var entered = false;

      fetch('/api/auth/' + (tab === 'migrate' ? 'migrate-phone' : tab), {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      }).then(async function (response) {
        return { result: await response.json(), status: response.status };
      }).then(function ({ result, status }) {
        if (!result.ok) {
          error.textContent = result.error || 'Ошибка авторизации';
          if (result.captcha_required) captchaTabs.add(tab);
          if (captchaTabs.has(tab)) {
            clearCaptcha();
            if (status !== 429) syncCaptcha();
          }
          return;
        }
        entered = true;
        authRevision++;
        renderHeaderBar({ ...result.state, authenticated: true });
        dialog.close();
        sessionStorage.removeItem('frag_auth_skip');
        if (result.user?.username) localStorage.setItem('tg_messenger_me', result.user.username);
        location.reload();
      }).catch(function () {
        error.textContent = 'Проверьте подключение и попробуйте ещё раз.';
        if (captchaTabs.has(tab)) clearCaptcha();
      }).finally(function () {
        if (entered) return;
        submit.disabled = loginTab.disabled = registerTab.disabled = legacyButton.disabled = false;
        capRef.disabled = capLoading;
        submit.textContent = tab === 'register' ? 'Зарегистрироваться' : tab === 'migrate' ? 'Привязать и войти' : 'Войти';
      });
    });

    syncTab();
    dialog.showModal();
    phone.focus({ preventScroll: true });
  };

  injectStarsAndPremiumWidget();

  function ensureModalCss() {
    if (document.getElementById('lf-modal-css')) return;
    var st = document.createElement('style');
    st.id = 'lf-modal-css';
    st.textContent = [
      '.lf-mb{position:fixed;inset:0;background:rgba(8,11,15,0.72);backdrop-filter:blur(6px);z-index:10050;display:flex;align-items:center;justify-content:center;padding:16px;}',
      '.lf-md{width:390px;max-width:100%;background:var(--local-card,#1a2026);border:1px solid rgba(255,255,255,0.1);border-radius:16px;padding:20px 22px;box-shadow:0 24px 60px rgba(0,0,0,0.65);color:#fff;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;}',
      '.lf-md-title{font-size:17px;font-weight:700;margin:0 0 6px;color:#fff;}',
      '.lf-md-sub{font-size:13px;color:#8c9aa9;margin:0 0 14px;line-height:1.4;}',
      '.lf-md-lbl{display:block;font-size:12px;font-weight:600;color:#8c9aa9;margin:10px 0 5px;}',
      '.lf-md-inp-wrap{position:relative;display:flex;align-items:center;}',
      '.lf-md-inp{width:100%;background:#12161b;border:1.5px solid rgba(255,255,255,0.1);border-radius:10px;color:#fff;padding:10px 12px;font-size:14px;outline:none;box-sizing:border-box;transition:border-color .15s;}',
      '.lf-md-inp:focus{border-color:var(--local-accent,#54b2ff);}',
      '.lf-md-suf{position:absolute;right:12px;font-size:12px;font-weight:700;color:#8c9aa9;pointer-events:none;}',
      '.lf-md-btns{display:flex;justify-content:flex-end;gap:8px;margin-top:18px;}',
      '.lf-md-btn{border:0;border-radius:10px;padding:9px 16px;font-size:13px;font-weight:600;cursor:pointer;transition:opacity .15s,background .15s;}',
      '.lf-md-btn.sec{background:rgba(255,255,255,0.08);color:#d5e2ee;}',
      '.lf-md-btn.sec:hover{background:rgba(255,255,255,0.14);}',
      '.lf-md-btn.pri{background:var(--local-accent,#54b2ff);color:#fff;}',
      '.lf-md-btn.pri.danger{background:#e5484d;}',
      '.lf-md-btn.pri:hover{opacity:0.9;}',
      `
      dialog.lf-auth {
        --auth-line: #daebff31;
        width: min(440px, calc(100% - 24px));
        max-height: calc(100dvh - 24px);
        margin: auto;
        padding: clamp(16px, 5vw, 29px);
        border: 1px solid var(--auth-line);
        border-radius: 25px;
        color: #eef4ff;
        background:
          radial-gradient(ellipse at 2% 0%, color-mix(in srgb, var(--local-theme-light, #475e91) 76%, transparent), transparent 58%),
          linear-gradient(155deg, #90afe71a, #111b3029),
          color-mix(in srgb, var(--local-card, #242e43) 88%, #111726);
        box-shadow: inset 0 1px #eff7ff35, 0 28px 80px #080f24b3;
        font: 400 14px/1.35 Roboto, "Segoe UI", sans-serif;
        color-scheme: dark;
      }
      .lf-auth::backdrop { background: #10182cb5; backdrop-filter: blur(10px); }
      .lf-auth [hidden] { display: none; }
      .lf-auth :focus-visible { outline: 2px solid var(--local-accent, #a4baff); outline-offset: 3px; }
      .lf-auth-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px; }
      .lf-auth-brand { display: inline-flex; gap: 8px; align-items: center; color: #e0ebfe; font-weight: 600; }
      .lf-auth-brand img { width: 23px; height: 23px; filter: invert(1); opacity: .9; }
      .lf-auth-close {
        width: 32px; height: 32px; border: 1px solid var(--auth-line);
        border-radius: 50%; background: #e6edff12; color: #eef4ff; font-size: 19px; line-height: 1;
      }
      #lf-auth-title {
        margin: 0 0 16px; color: inherit;
        font: 700 clamp(24px, 6vw, 32px)/1.1 ProductSans, Roboto, sans-serif;
      }
      .lf-auth-tabs {
        display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 4px; padding: 4px;
        margin: 0 0 14px; border: 1px solid var(--auth-line); border-radius: 14px; background: #0e162a75;
      }
      .lf-auth-tabs button {
        padding: 7px 4px; border: 1px solid transparent; border-radius: 10px;
        background: transparent; color: #b9c9df; font-weight: 600;
      }
      .lf-auth-tabs button[aria-pressed="true"] { border-color: var(--auth-line); background: #d3e2ff24; color: #f2f7ff; }
      .lf-auth-close:hover, .lf-auth-tabs button:not(:disabled):hover { background-color: #e6edff2c; }
      .lf-auth-form { display: grid; gap: 11px; }
      .lf-auth-field { display: grid; gap: 5px; }
      .lf-auth-captcha-row { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
      .lf-auth-captcha-row img { max-width: 100%; height: auto; border-radius: 8px; border: 1px solid #ffffff24; }
      .lf-auth-captcha-row button { width: 40px; height: 44px; border: 1px solid #ffffff24; border-radius: 8px; background: #ffffff10; color: #d7e4f2; font-size: 19px; }
      .lf-auth-captcha-row input { flex: 1 1 80px; min-width: 0; }
      #lf-auth-captcha-status { color: #bdcce1; }
      #lf-auth-captcha-status:empty { display: none; }
      .lf-auth-field label { margin: 0; color: #d9e3f6; font-size: 13px; font-weight: 500; }
      .lf-auth-field input {
        width: 100%; min-width: 0; padding: 10px 11px; border: 1px solid var(--auth-line);
        border-radius: 11px; background: #111a2d9c; color: #fff; font: inherit;
      }
      .lf-auth-field input::placeholder { color: #9daec6; }
      .lf-auth-password { position: relative; }
      .lf-auth-password input { padding-right: 86px; }
      #lf-auth-reveal {
        position: absolute; inset: 3px 4px 3px auto; padding: 0 8px;
        border: 0; background: transparent; border-radius: 8px;
        color: var(--local-accent, #a4baff); font-size: 12px;
      }
      #lf-auth-reveal:hover { background: #dae9ff12; }
      .lf-auth-bonus {
        display: flex; align-items: center; justify-content: space-between; gap: 6px;
        padding: 8px 10px; border: 1px solid var(--auth-line); border-radius: 10px;
        background: #daeaff12; color: #c1d0e7; font-size: 12px;
      }
      .lf-auth-bonus strong { color: var(--local-accent, #a4baff); }
      .lf-auth-error { margin: 0; color: #ffaaa9; font-size: 13px; }
      .lf-auth-error:empty { display: none; }
      .lf-auth-submit {
        margin-top: 2px; padding: 11px; border-radius: 11px; border: 0; font-weight: 700;
        background: var(--local-accent, #a4baff); color: var(--local-accent-ink, #141823);
      }
      .lf-auth-submit:hover:not(:disabled) { filter: brightness(1.09); }
      .lf-auth-submit:disabled { opacity: .6; cursor: wait; }
      .lf-auth-legacy:not([hidden]) {
        display: block; margin: 12px auto 0; padding: 3px 4px; background: none; border: 0;
        color: #b6c8e8; font: inherit; font-size: 13px;
      }
      .lf-auth-legacy:hover { text-decoration: underline; }
      `
    ].join('');
    document.head.appendChild(st);
  }

  window.LocalFragmentForm = function (opts) {
    ensureModalCss();
    opts = opts || {};
    return new Promise(function (resolve) {
      var bg = document.createElement('div');
      bg.className = 'lf-mb';
      var fields = opts.fields || [];
      var fieldsHtml = fields.map(function (f, i) {
        if (f.options) {
          return '<label class="lf-md-lbl">' + esc(f.label) + '<select class="lf-md-inp" data-fid="' + esc(f.id) + '">' +
            f.options.map(function (option) {
              return '<option value="' + esc(option.value) + '"' + (option.value === f.value ? ' selected' : '') + '>' +
                esc(option.label) + '</option>';
            }).join('') + '</select></label>';
        }
        return (f.label ? '<label class="lf-md-lbl">' + esc(f.label) + '</label>' : '') +
          '<div class="lf-md-inp-wrap">' +
            '<input class="lf-md-inp" data-fid="' + esc(f.id || ('f' + i)) + '" type="' + esc(f.type || 'text') + '" ' +
              (f.step ? 'step="' + esc(f.step) + '" ' : '') +
              'value="' + esc(f.value != null ? f.value : '') + '" placeholder="' + esc(f.placeholder || '') + '" style="' + (f.suffix ? 'padding-right:52px;' : '') + '">' +
            (f.suffix ? '<span class="lf-md-suf">' + esc(f.suffix) + '</span>' : '') +
          '</div>';
      }).join('');
      bg.innerHTML =
        '<div class="lf-md">' +
          '<div class="lf-md-title">' + esc(opts.title || 'Подтвердите действие') + '</div>' +
          (opts.subtitle ? '<div class="lf-md-sub">' + esc(opts.subtitle) + '</div>' : '') +
          fieldsHtml +
          '<div class="lf-md-btns">' +
            (opts.hideCancel ? '' : '<button type="button" class="lf-md-btn sec" id="lf-m-cancel">' + esc(opts.cancelText || 'Отмена') + '</button>') +
            '<button type="button" class="lf-md-btn pri' + (opts.danger ? ' danger' : '') + '" id="lf-m-ok">' + esc(opts.okText || 'Подтвердить') + '</button>' +
          '</div>' +
        '</div>';
      document.body.appendChild(bg);

      var firstInp = bg.querySelector('.lf-md-inp');
      if (firstInp) { firstInp.focus(); firstInp.select?.(); }

      function done(val) {
        document.removeEventListener('keydown', onKey);
        if (bg.parentNode) bg.parentNode.removeChild(bg);
        resolve(val);
      }
      function submit() {
        if (!fields.length) return done(true);
        var res = {};
        bg.querySelectorAll('.lf-md-inp').forEach(function (inp) {
          res[inp.getAttribute('data-fid')] = inp.value;
        });
        done(res);
      }
      function onKey(e) {
        if (e.key === 'Escape') done(fields.length ? null : false);
        if (e.key === 'Enter' && e.target.tagName !== 'SELECT') { e.preventDefault(); submit(); }
      }
      document.addEventListener('keydown', onKey);
      bg.addEventListener('click', function (e) { if (e.target === bg) done(fields.length ? null : false); });
      var cBtn = bg.querySelector('#lf-m-cancel');
      if (cBtn) cBtn.onclick = function () { done(fields.length ? null : false); };
      bg.querySelector('#lf-m-ok').onclick = submit;
    });
  };

  window.LocalFragmentPrompt = function (titleOrOpts, defVal, extra) {
    var opts = typeof titleOrOpts === 'string'
      ? Object.assign({ title: titleOrOpts, value: defVal }, extra || {})
      : Object.assign({}, titleOrOpts || {});
    return window.LocalFragmentForm({
      title: opts.title,
      subtitle: opts.subtitle,
      okText: opts.okText || 'OK',
      cancelText: opts.cancelText || 'Отмена',
      fields: [{
        id: 'val',
        label: opts.label || '',
        value: opts.value != null ? opts.value : '',
        placeholder: opts.placeholder || '',
        type: opts.type || 'text',
        step: opts.step || '',
        suffix: opts.suffix || ''
      }]
    }).then(function (res) {
      return res ? res.val : null;
    });
  };

  window.LocalFragmentConfirm = function (titleOrOpts, sub) {
    var opts = typeof titleOrOpts === 'string'
      ? { title: titleOrOpts, subtitle: sub }
      : (titleOrOpts || {});
    return window.LocalFragmentForm({
      title: opts.title,
      subtitle: opts.subtitle,
      okText: opts.okText || 'Подтвердить',
      cancelText: opts.cancelText || 'Отмена',
      danger: !!opts.danger,
      fields: []
    });
  };

})();
