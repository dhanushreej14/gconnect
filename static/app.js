// Mobile menu
const burger = document.querySelector('.burger'), menu = document.getElementById('menu');
burger.addEventListener('click', () => {
  const open = menu.classList.toggle('open');
  burger.setAttribute('aria-expanded', open);
});
// Confirm destructive actions
document.querySelectorAll('form[data-confirm]').forEach(f =>
  f.addEventListener('submit', e => { if (!confirm(f.dataset.confirm)) e.preventDefault(); }));
// Instant filtering of the cards already on the page while typing
const search = document.getElementById('search');
if (search) search.addEventListener('input', () => {
  const t = search.value.trim().toLowerCase();
  document.querySelectorAll('#results .card').forEach(c => { c.hidden = t && !c.dataset.search.includes(t); });
});
