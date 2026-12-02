// Mobile navigation toggle
const burger = document.querySelector('.burger');
const menu = document.getElementById('menu');

if (burger && menu) {
  const closeMenu = () => {
    menu.classList.remove('open');
    burger.setAttribute('aria-expanded', 'false');
  };

  burger.addEventListener('click', () => {
    const open = menu.classList.toggle('open');
    burger.setAttribute('aria-expanded', String(open));
  });

  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && menu.classList.contains('open')) {
      closeMenu();
      burger.focus();
    }
  });

  document.addEventListener('click', e => {
    if (menu.classList.contains('open') && !menu.contains(e.target) && !burger.contains(e.target)) {
      closeMenu();
    }
  });
}

// Confirm destructive actions
document.querySelectorAll('form[data-confirm]').forEach(f => {
  f.addEventListener('submit', e => {
    if (!confirm(f.dataset.confirm)) e.preventDefault();
  });
});

// Dismissible flash alerts
document.querySelectorAll('.flash-close').forEach(btn => {
  btn.addEventListener('click', () => {
    const alert = btn.closest('.flash');
    if (alert) alert.remove();
  });
});

// Instant filtering of the cards already on the page while typing
const search = document.getElementById('search');
if (search) {
  const cards = Array.from(document.querySelectorAll('#results .card'));
  const liveEmpty = document.getElementById('live-empty');
  const countEl = document.getElementById('results-count');

  const applyFilter = () => {
    const t = search.value.trim().toLowerCase();
    let visible = 0;
    cards.forEach(c => {
      const hidden = Boolean(t && !c.dataset.search.includes(t));
      c.hidden = hidden;
      if (!hidden) visible += 1;
    });
    if (liveEmpty) liveEmpty.hidden = !(cards.length > 0 && visible === 0);
    if (countEl) countEl.textContent = `${visible} ${visible === 1 ? 'opportunity' : 'opportunities'}`;
  };

  search.addEventListener('input', applyFilter);
  if (search.value.trim()) applyFilter();
}
