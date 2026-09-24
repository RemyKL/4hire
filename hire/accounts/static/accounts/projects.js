(() => {
  const button = document.getElementById('add-project');
  if (!button) return;
  const count = document.getElementById('id_projects-TOTAL_FORMS');
  button.hidden = false;
  button.disabled = Number(count.value) >= 20;
  button.addEventListener('click', () => {
    const index = Number(count.value);
    if (index >= 20) return;
    const template = document.getElementById('empty-project');
    const container = document.createElement('div');
    container.innerHTML = template.innerHTML.replaceAll('__prefix__', String(index));
    container.querySelector('legend').textContent = `Project ${index + 1}`;
    document.getElementById('project-forms').append(...container.childNodes);
    count.value = index + 1;
    button.disabled = index + 1 >= 20;
    document.getElementById(`id_projects-${index}-title`).focus();
  });
})();
