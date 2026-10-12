const accountTypes = document.querySelectorAll('input[name="role"]');
const locationFields = ["address", "city", "zip_code", "region", "country"];

function updateLocationRequirements() {
  const role = document.querySelector('input[name="role"]:checked')?.value;
  for (const name of locationFields) {
    document.getElementById(`id_${name}`).required = role === "job_seeker";
  }
}

for (const accountType of accountTypes) {
  accountType.addEventListener("change", updateLocationRequirements);
}
updateLocationRequirements();
