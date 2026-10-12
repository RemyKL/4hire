const remoteInput = document.getElementById("id_remote");
const locationInputs = ["address", "city", "zip_code", "region", "country"].map(
    name => document.getElementById(`id_${name}`)
);

function updateLocationRequirements() {
    for (const input of locationInputs) {
        input.required = !remoteInput.checked;
    }
}

remoteInput.addEventListener("change", updateLocationRequirements);
updateLocationRequirements();
