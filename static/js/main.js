(function () {
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const csrf = ($('meta[name=csrf]') || {}).content || '';
  const fmt = v => '₹' + v;

  window.toast = function (msg, type = 'success') {
    const t = document.createElement('div');
    t.className = 'toast ' + type; t.setAttribute('role', 'status'); t.textContent = msg;
    $('#toasts').appendChild(t);
    setTimeout(() => { t.classList.add('out'); setTimeout(() => t.remove(), 350); }, 3200);
  };
  $$('#toasts .toast').forEach(t => setTimeout(() => { t.classList.add('out'); setTimeout(() => t.remove(), 350); }, 4200));

  async function post(url, data) {
    const body = new URLSearchParams();
    Object.entries(data).forEach(([k, v]) => (Array.isArray(v) ? v : [v]).forEach(x => body.append(k, x)));
    try {
      const res = await fetch(url, { method: 'POST', headers: { 'X-CSRFToken': csrf, 'X-Requested-With': 'XMLHttpRequest' }, body });
      const json = await res.json().catch(() => ({}));
      return { ok: res.ok, ...json };
    } catch (e) { return { ok: false, message: 'Network error. Please try again.' }; }
  }

  function setCount(n) {
    $$('[data-cart-count]').forEach(el => {
      el.textContent = n; el.style.display = n > 0 ? '' : 'none';
      el.classList.remove('bump'); void el.offsetWidth; el.classList.add('bump');
    });
  }

  document.addEventListener('click', async e => {
    const btn = e.target.closest('[data-add]');
    if (!btn) return;
    btn.disabled = true; const old = btn.textContent; btn.textContent = 'Adding...';
    const r = await post(CART_URLS.add, { product_id: btn.dataset.add, quantity: 1 });
    btn.disabled = false; btn.textContent = old;
    if (r.ok) { setCount(r.count); toast(r.message); } else toast(r.message || 'Could not add item', 'error');
  });

  document.addEventListener('click', async e => {
    const q = e.target.closest('[data-qty]'), rm = e.target.closest('[data-remove]');
    if (!q && !rm) return;
    const row = e.target.closest('.cart-item'), pid = row.dataset.id;
    let r;
    if (rm) {
      row.classList.add('removing');
      r = await post(CART_URLS.remove, { product_id: pid });
    } else {
      const next = parseInt($('.qty span', row).textContent, 10) + parseInt(q.dataset.qty, 10);
      if (next < 1) return;
      r = await post(CART_URLS.update, { product_id: pid, quantity: next });
      if (r.ok) { $('.qty span', row).textContent = r.quantity; $('.line-total', row).textContent = fmt(r.line_total); }
    }
    if (!r.ok) { row.classList.remove('removing'); return toast(r.message || 'Update failed', 'error'); }
    setCount(r.count);
    $$('[data-subtotal]').forEach(el => el.textContent = fmt(r.subtotal));
    if (rm) setTimeout(() => { row.remove(); if (r.count === 0) location.reload(); }, 300);
  });

  const toggle = $('.nav-toggle'), links = $('.nav-links');
  if (toggle) toggle.addEventListener('click', () => { links.classList.toggle('open'); toggle.setAttribute('aria-expanded', links.classList.contains('open')); });
  $$('.has-dropdown > button').forEach(b => b.addEventListener('click', () => b.parentElement.classList.toggle('open')));
  const sb = $('.search-bar'), st = $('[data-search-toggle]');
  if (st) st.addEventListener('click', () => { sb.classList.toggle('open'); if (sb.classList.contains('open')) $('input', sb).focus(); });

  const io = 'IntersectionObserver' in window ? new IntersectionObserver(es => es.forEach(en => { if (en.isIntersecting) { en.target.classList.add('in'); io.unobserve(en.target); } }), { threshold: .12 }) : null;
  const reveal = () => $$('[data-reveal]:not(.in)').forEach(el => io ? io.observe(el) : el.classList.add('in'));
  reveal();

  $$('input[type=password]').forEach(inp => {
    const wrap = document.createElement('div'); wrap.className = 'pw-wrap';
    inp.parentNode.insertBefore(wrap, inp); wrap.appendChild(inp);
    const b = document.createElement('button'); b.type = 'button'; b.className = 'pw-toggle'; b.textContent = 'Show';
    b.addEventListener('click', () => { const show = inp.type === 'password'; inp.type = show ? 'text' : 'password'; b.textContent = show ? 'Hide' : 'Show'; });
    wrap.appendChild(b);
  });

  const moodBox = $('#mood-results');
  $$('[data-mood]').forEach(btn => btn.addEventListener('click', async () => {
    $$('[data-mood]').forEach(b => b.classList.remove('active')); btn.classList.add('active');
    moodBox.innerHTML = '<div class="loading"><div class="spinner"></div>Finding your perfect pick...</div>';
    try {
      const j = await (await fetch(btn.dataset.url)).json();
      moodBox.innerHTML = j.html;
      $$('[data-reveal]', moodBox).forEach(el => el.classList.add('in'));
    } catch (e) { moodBox.innerHTML = '<p class="empty">Could not load suggestions. Please try again.</p>'; }
  }));

  const dataEl = $('#builder-data');
  if (dataEl) {
    const data = JSON.parse(dataEl.textContent), groups = ['beverage', 'snack', 'dessert'];
    const label = { beverage: 'Beverage', snack: 'Snack', dessert: 'Dessert' };
    const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
    groups.forEach(g => {
      const sel = $('#pick-' + g);
      data[g].forEach(p => { const o = document.createElement('option'); o.value = p.id; o.textContent = `${p.name} - ₹${Number(p.price)}`; sel.appendChild(o); });
      sel.addEventListener('change', render);
    });
    function render() {
      let total = 0, html = '', ids = [];
      groups.forEach(g => {
        const p = data[g].find(x => String(x.id) === $('#pick-' + g).value);
        if (p) { total += Number(p.price); ids.push(p.id); html += `<div class="summary-line"><img src="${esc(p.image)}" alt=""><div><small>${label[g]}</small><br><strong>${esc(p.name)}</strong></div><span class="p">₹${Number(p.price)}</span></div>`; }
      });
      $('#combo-lines').innerHTML = html || '<p class="muted">Pick one item from each list to build your combo.</p>';
      $('#combo-total').textContent = fmt(total);
      const add = $('#combo-add'); add.disabled = ids.length !== 3; add.dataset.ids = ids.join(',');
    }
    $('#combo-add').addEventListener('click', async e => {
      const r = await post(CART_URLS.add, { product_id: e.currentTarget.dataset.ids.split(','), quantity: 1 });
      if (r.ok) { setCount(r.count); toast('Your combo was added to the cart'); } else toast(r.message || 'Could not add combo', 'error');
    });
    render();
  }

  // Page transition: fade the current page out, then the next one jumps in (see theme2.css)
  const reduceMotion = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  window.addEventListener('pageshow', e => { if (e.persisted) document.body.classList.remove('page-leaving'); });
  document.addEventListener('click', e => {
    if (reduceMotion || e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    const a = e.target.closest('a[href]');
    if (!a || a.target === '_blank' || a.hasAttribute('download') || a.hasAttribute('data-no-transition')) return;
    const url = new URL(a.href, location.href);
    if (url.origin !== location.origin || url.pathname.startsWith('/admin/')) return;
    if (url.pathname === location.pathname && url.search === location.search) return; // same page / #anchor: let the browser scroll smoothly
    e.preventDefault();
    document.body.classList.add('page-leaving');
    setTimeout(() => { location.href = url.href; }, 200);
  });
})();
