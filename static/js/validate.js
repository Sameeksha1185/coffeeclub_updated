/* Client-side form validation (Lab: "Implement form validation using JavaScript").
   Django validates everything again on the server. Usage: <form data-validate> */
(function () {
  const rules = {
    username: v => v.length >= 3 || 'Username must be at least 3 characters.',
    email: v => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v) || 'Enter a valid email address.',
    phone: v => /^[6-9]\d{9}$/.test(v) || 'Enter a valid 10-digit mobile number.',
    password1: v => v.length >= 8 || 'Password must be at least 8 characters.',
  };
  function setError(input, msg) {
    const field = input.closest('.field') || input.parentNode;
    field.querySelectorAll('.js-error').forEach(e => e.remove());
    input.classList.toggle('invalid', !!msg);
    if (msg) { const p = document.createElement('p'); p.className = 'js-error'; p.textContent = msg; field.appendChild(p); }
  }
  function check(input, form) {
    const name = input.name.replace(/^[a-z]-/, '');
    const v = input.value.trim();
    if (input.required && !v) return 'This field is required.';
    if (!v) return true;
    if (name === 'password2') { const p = form.querySelector('[name$=password1]'); return v === p.value || 'Passwords do not match.'; }
    if (name === 'customer_name' || name === 'first_name') return v.length >= 2 || 'Please enter your name.';
    return rules[name] ? rules[name](v) : true;
  }
  document.querySelectorAll('form[data-validate]').forEach(form => {
    const inputs = [...form.querySelectorAll('input:not([type=hidden]):not([type=checkbox]):not([type=file]), textarea')];
    inputs.forEach(i => i.addEventListener('blur', () => { const r = check(i, form); setError(i, r === true ? '' : r); }));
    form.addEventListener('submit', e => {
      let ok = true;
      inputs.forEach(i => { const r = check(i, form); setError(i, r === true ? '' : r); if (r !== true) ok = false; });
      if (!ok) { e.preventDefault(); const f = form.querySelector('.invalid'); if (f) f.focus(); }
    });
  });
})();
