(() => {
  const picker = document.getElementById('skill-picker');
  if (!picker) return;
  const input = document.getElementById('skill-query');
  const selected = document.getElementById('selected-skills');
  const suggestions = document.getElementById('skill-suggestions');
  const status = document.getElementById('skill-status');
  let timer;
  let controller;
  let generation = 0;

  function cancelSearch() {
    clearTimeout(timer);
    controller?.abort();
    generation += 1;
    suggestions.replaceChildren();
    suggestions.hidden = true;
  }

  function addSkill(skill) {
    if ([...selected.querySelectorAll('input')].some(item => item.value === String(skill.id))) return;
    const chip = document.createElement('span');
    chip.className = 'skill-chip';
    chip.dataset.skillId = skill.id;
    const name = document.createElement('span');
    name.textContent = skill.name;
    const value = document.createElement('input');
    value.type = 'hidden';
    value.name = 'skills';
    value.value = skill.id;
    const remove = document.createElement('button');
    remove.type = 'button';
    remove.setAttribute('aria-label', `Remove ${skill.name}`);
    remove.textContent = '×';
    chip.append(name, value, remove);
    selected.append(chip);
    cancelSearch();
    input.value = '';
    status.textContent = `${skill.name} added. Type to add another skill.`;
    input.focus();
  }

  async function search(query, requestGeneration) {
    controller = new AbortController();
    const params = new URLSearchParams({q: query});
    selected.querySelectorAll('input').forEach(item => params.append('selected', item.value));
    try {
      const response = await fetch(`${picker.dataset.searchUrl}?${params}`, {signal: controller.signal});
      if (!response.ok) throw new Error('Skill search failed');
      const data = await response.json();
      if (requestGeneration !== generation) return;
      data.results.forEach(skill => {
        const item = document.createElement('li');
        const button = document.createElement('button');
        button.type = 'button';
        button.textContent = skill.name;
        button.addEventListener('click', () => addSkill(skill));
        item.append(button);
        suggestions.append(item);
      });
      suggestions.hidden = data.results.length === 0;
      status.textContent = data.results.length
        ? (data.has_more ? 'Showing 10 matches. Keep typing to narrow the list.' : 'Select a skill to add it.')
        : 'No matching skills to add.';
    } catch (error) {
      if (error.name !== 'AbortError' && requestGeneration === generation) {
        status.textContent = 'Could not load skills. Type again to retry.';
      }
    }
  }

  input.addEventListener('input', () => {
    cancelSearch();
    const query = input.value.trim();
    status.textContent = query ? 'Searching…' : 'Type to find and add skills.';
    if (query) {
      const requestGeneration = generation;
      timer = setTimeout(() => search(query, requestGeneration), 200);
    }
  });

  selected.addEventListener('click', event => {
    const button = event.target.closest('button');
    if (!button) return;
    const chip = button.closest('.skill-chip');
    const name = chip.querySelector('span').textContent;
    chip.remove();
    input.value = '';
    cancelSearch();
    status.textContent = `${name} removed. Type to find and add skills.`;
    input.focus();
  });

  input.addEventListener('keydown', event => {
    if (event.key === 'ArrowDown') {
      event.preventDefault();
      suggestions.querySelector('button')?.focus();
    } else if (event.key === 'Enter' && input.value.trim()) {
      // Enter selects a match, never submits an unselected skill as a filter.
      event.preventDefault();
      suggestions.querySelector('button')?.click();
    }
  });

  suggestions.addEventListener('keydown', event => {
    const buttons = [...suggestions.querySelectorAll('button')];
    const index = buttons.indexOf(document.activeElement);
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault();
      const next = index + (event.key === 'ArrowDown' ? 1 : -1);
      if (next < 0) input.focus();
      else buttons[Math.min(next, buttons.length - 1)]?.focus();
    }
  });

  picker.addEventListener('keydown', event => {
    if (event.key === 'Escape') {
      event.preventDefault();
      cancelSearch();
      status.textContent = 'Type to find and add skills.';
      input.focus();
    }
  });
})();
