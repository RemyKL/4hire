(() => {
  const panel = document.getElementById('job-filters');
  const toggle = document.getElementById('filter-toggle');
  const mobile = window.matchMedia('(max-width: 768px)');
  function setExpanded(expanded) {
    panel.hidden = !expanded;
    toggle.setAttribute('aria-expanded', String(expanded));
  }
  function updateLayout() {
    toggle.hidden = !mobile.matches;
    setExpanded(!mobile.matches || panel.dataset.hasErrors === 'true');
  }
  toggle.addEventListener('click', () => setExpanded(panel.hidden));
  mobile.addEventListener('change', updateLayout);
  updateLayout();
})();

(() => {
  const all = document.getElementById('all-jobs-tab');
  const recommended = document.getElementById('for-you-tab');
  const results = document.querySelector('.jobs-results');
  if (!all || !recommended || !results) return;
  // Preserve the current list/map content when switching back.
  const panel = document.createElement('div');
  panel.id = 'all-jobs-panel';
  const toolbar = results.querySelector('.results-toolbar');
  while (toolbar.nextSibling) panel.append(toolbar.nextSibling);
  results.append(panel);
  const empty = document.createElement('div');
  empty.id = 'for-you-panel';
  empty.hidden = true;
  results.append(empty);
  all.setAttribute('aria-controls', panel.id);
  recommended.setAttribute('aria-controls', empty.id);
  function select(forYou) {
    panel.hidden = forYou;
    empty.hidden = !forYou;
    toolbar.querySelector('.view-switch').hidden = forYou;
    toolbar.querySelector('.result-count').hidden = forYou;
    all.classList.toggle('active', !forYou);
    recommended.classList.toggle('active', forYou);
    all.setAttribute('aria-pressed', String(!forYou));
    recommended.setAttribute('aria-pressed', String(forYou));
  }
  all.addEventListener('click', () => select(false));
  recommended.addEventListener('click', () => select(true));
})();
