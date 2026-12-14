/* The sea district has its own index: it is deliberately outside the 21-province catalogue. */
'use strict';

(() => {
  const section = document.querySelector('#strait');
  if (!section) return;
  const controls = [...section.querySelectorAll('[data-strait-filter]')];
  const cards = [...section.querySelectorAll('.strait-card')];
  const count = section.querySelector('#strait-count');

  function filter(area) {
    let visible = 0;
    for (const card of cards) {
      const show = area === 'all' || card.dataset.straitArea === area;
      card.hidden = !show;
      if (show) visible += 1;
    }
    for (const button of controls) {
      button.setAttribute('aria-pressed', String(button.dataset.straitFilter === area));
    }
    count.textContent = `Показано ${visible} из ${cards.length}`;
  }

  for (const button of controls) button.addEventListener('click', () => filter(button.dataset.straitFilter));
  filter('all');
})();
