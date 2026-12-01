(() => {
  'use strict';
  const navToggle = document.querySelector('.pz-nav-toggle');
  const nav = document.getElementById('pz-primary-nav');
  const searchToggle = document.querySelector('.pz-search-toggle');
  const searchPanel = document.getElementById('pz-search-panel');
  const closeNav = () => {
    nav?.classList.remove('is-open');
    navToggle?.setAttribute('aria-expanded', 'false');
  };
  navToggle?.addEventListener('click', () => {
    const opening = !nav.classList.contains('is-open');
    nav.classList.toggle('is-open', opening);
    navToggle.setAttribute('aria-expanded', String(opening));
    if (opening && searchPanel) { searchPanel.hidden = true; searchToggle?.setAttribute('aria-expanded', 'false'); }
  });
  searchToggle?.addEventListener('click', () => {
    if (!searchPanel) return;
    const opening = searchPanel.hidden;
    searchPanel.hidden = !opening;
    searchToggle.setAttribute('aria-expanded', String(opening));
    if (opening) { closeNav(); searchPanel.querySelector('input[type="search"]')?.focus(); }
  });
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape') { closeNav(); if (searchPanel) searchPanel.hidden = true; searchToggle?.setAttribute('aria-expanded', 'false'); }
  });
  // An unobtrusive in-page index, never shown for articles without subheadings.
  const toc = document.getElementById('pz-article-toc');
  const body = document.getElementById('pz-article-body');
  if (toc && body) {
    const headings = [...body.querySelectorAll('h2, h3')].filter(h => h.textContent.trim());
    if (headings.length >= 2) {
      const ul = document.createElement('ul');
      let n = 1;
      headings.forEach(h => {
        if (!h.id) { let next; do { next = `gz-paragrafo-${n++}`; } while (document.getElementById(next)); h.id = next; }
        const li = document.createElement('li');
        if (h.tagName === 'H3') li.className = 'pz-toc-sub';
        const a = document.createElement('a'); a.href = `#${h.id}`; a.textContent = h.textContent.trim();
        li.appendChild(a); ul.appendChild(li);
      });
      toc.querySelector('.pz-toc-links')?.appendChild(ul);
      toc.hidden = false;
    }
  }

  document.querySelectorAll('.pz-primary-nav .menu-item-has-children').forEach(el => {
    const a = el.querySelector(':scope > a');
    const ul = el.querySelector(':scope > .sub-menu');
    if (!a || !ul) return;
    const button = document.createElement('button');
    button.type = 'button'; button.className = 'pz-submenu-toggle';
    button.setAttribute('aria-label', `Apri sottocategorie di ${a.textContent.trim()}`);
    button.setAttribute('aria-expanded','false'); button.textContent = '⌄';
    a.insertAdjacentElement('afterend',button);
    button.addEventListener('click', () => {
      const open = button.getAttribute('aria-expanded') !== 'true';
      button.setAttribute('aria-expanded', String(open)); el.classList.toggle('submenu-open', open);
    });
  });
})();
