const searchInput = document.getElementById('skill-search');
const resultsArea = document.getElementById('skill-results');
const selectedArea = document.querySelector('#selected-skills')

function isSelected(skillId) {
    return selectedArea.querySelector(`[data-skill-id="${skillId}"]`) !== null;
}

function addSkill(skill) {
    if (isSelected(skill.id)) {
        return;
    }

    const selectedSkill = document.createElement("span");
    selectedSkill.dataset.skillId = skill.id;

    const name = document.createTextNode(skill.name + " ");
    selectedSkill.appendChild(name);

    const removeButton = document.createElement("button");
    removeButton.type = "button";
    removeButton.textContent = "x";
    removeButton.addEventListener("click", () => {
        selectedSkill.remove();
    });

    const hiddenInput = document.createElement("input");
    hiddenInput.type = "hidden";
    hiddenInput.name = "skills";
    hiddenInput.value = skill.id;

    selectedSkill.appendChild(removeButton);
    selectedSkill.appendChild(hiddenInput);
    selectedArea.appendChild(selectedSkill);
}

searchInput.addEventListener("input", async (event) => {
    const query = searchInput.value.trim();

    resultsArea.replaceChildren();

    if (!query) {
        return;
    }

    const url = searchInput.dataset.searchUrl + "?q=" + encodeURIComponent(query);
    const response = await fetch(url);
    const data = await response.json();

    for (const skill of data.skills) {
        if (isSelected(skill.id)) {
            continue;
        }

        const button = document.createElement("button");
        button.type = "button";
        button.textContent = skill.name;

        button.addEventListener("click", () => {
            addSkill(skill);
            resultsArea.replaceChildren();
            searchInput.value = "";
        })

        resultsArea.appendChild(button);
    }

})

document.querySelectorAll(".remove-skill").forEach(button => {
    button.addEventListener("click", (event) => {
        button.closest("[data-skill-id]").remove();
    });
});