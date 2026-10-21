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
    removeButton.className = "remove-skill";
    removeButton.textContent = "×";
    removeButton.setAttribute("aria-label", "Remove " + skill.name);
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

    const exactMatch = data.skills.some(skill => skill.name.toLowerCase() === query.toLowerCase());
    const someMatch = data.skills.some(skill => skill.name.toLowerCase().includes(query.toLowerCase()));

    if (searchInput.dataset.createUrl && !exactMatch && !someMatch) {
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = "Add " + query;
        button.addEventListener("click", async () => {
            const createUrl = searchInput.dataset.createUrl;
            const csrfToken = document.querySelector(
                "[name=csrfmiddlewaretoken]"
            ).value;

            const response = await fetch(createUrl, {
                method: "POST",
                headers: {
                    "X-CSRFToken": csrfToken,
                    "Content-Type": "application/x-www-form-urlencoded",
                },
                body: new URLSearchParams({
                    name: query,
                }),
            });

            const data = await response.json();

            if (response.ok) {
                addSkill(data.skill);
                resultsArea.replaceChildren();
                searchInput.value = "";
            }
        });

        resultsArea.appendChild(button);
        
    } else {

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
    }

})

document.querySelectorAll(".remove-skill").forEach(button => {
    button.addEventListener("click", (event) => {
        button.closest("[data-skill-id]").remove();
    });
});
