(() => {
  const addressInput = document.getElementById("id_address");
  const endpoint = document.currentScript.dataset.autocompleteUrl;
  const choices = document.createElement("span");
  choices.id = "address-suggestions";
  choices.className = "address-suggestions";
  choices.setAttribute("role", "group");
  choices.setAttribute("aria-label", "Address suggestions");
  addressInput.insertAdjacentElement("afterend", choices);
  const status = document.createElement("small");
  status.id = "address-suggestions-status";
  status.setAttribute("role", "status");
  status.textContent = "Type a full address, including city, to see suggestions.";
  choices.insertAdjacentElement("afterend", status);
  addressInput.setAttribute("autocomplete", "off");
  addressInput.setAttribute("aria-describedby", [
    addressInput.getAttribute("aria-describedby"), status.id
  ].filter(Boolean).join(" "));

  let timer;
  let controller;

  addressInput.addEventListener("input", () => {
    clearTimeout(timer);
    controller?.abort();

    choices.replaceChildren();
    const query = addressInput.value.trim();
    status.textContent = "";
    if (query.length < 3) {
      status.textContent = "Type a full address, including city, to see suggestions.";
      return;
    }

    timer = setTimeout(async () => {
      const currentController = new AbortController();
      controller = currentController;
      status.textContent = "Looking for addresses…";
      try {
        const response = await fetch(`${endpoint}?q=${encodeURIComponent(query)}`, {
          signal: currentController.signal
        });
        if (!response.ok) {
          throw new Error("Address suggestions unavailable");
        }
        const data = await response.json();
        if (currentController.signal.aborted || addressInput.value.trim() !== query) {
          return;
        }
        for (const result of data.suggestions) {
          const button = document.createElement("button");
          button.type = "button";
          button.textContent = result.label;
          button.addEventListener("click", () => {
            for (const name of ["address", "city", "zip_code", "region", "country"]) {
              document.getElementById(`id_${name}`).value = result[name];
            }
            choices.replaceChildren();
            status.textContent = "Location filled in. You can edit any field.";
            addressInput.focus();
          });
          choices.append(button);
        }
        status.textContent = data.suggestions.length
          ? "Select an address suggestion to fill in your location."
          : "No address suggestions found. You can enter the location fields manually.";
      } catch (error) {
        if (currentController.signal.aborted || addressInput.value.trim() !== query) {
          return;
        }
        status.textContent = "Address suggestions are unavailable. You can enter the location fields manually.";
      }
    }, 300);
  });

  addressInput.addEventListener("keydown", event => {
    if (event.key === "Escape") {
      clearTimeout(timer);
      controller?.abort();
      choices.replaceChildren();
      status.textContent = "";
    }
  });
})();
