document.getElementById('joinForm').addEventListener('submit', function (e) {
  e.preventDefault();
  const v = id => document.getElementById(id).value.trim();
  const show = (id, msg) => { document.getElementById(id + 'Err').textContent = msg; return !msg; };
  let ok = true;
  ok = show('name', v('name').length >= 2 ? '' : 'Enter your name (min 2 letters).') && ok;
  ok = show('email', /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v('email')) ? '' : 'Enter a valid email.') && ok;
  ok = show('phone', /^[6-9]\d{9}$/.test(v('phone')) ? '' : 'Enter a valid 10-digit mobile number.') && ok;
  ok = show('pwd', v('pwd').length >= 8 ? '' : 'Password must be at least 8 characters.') && ok;
  document.getElementById('ok').textContent = ok ? 'Welcome to Coffee Club!' : '';
});
