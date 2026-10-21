const filterDistance = document.getElementById('distance-filter');
const filterButton = document.getElementById('apply-distance-filter');
const locationError = document.getElementById('location-error');

filterButton.addEventListener('click', () => {
    locationError.textContent = '';

    if (!filterDistance.reportValidity()) return;

    if (!navigator.geolocation) {
        locationError.textContent =
            'Your browser does not support location access.';
        return;
    }

    const distance = filterDistance.value;
    const urlParams = new URLSearchParams(window.location.search);

    filterButton.disabled = true;
    filterButton.textContent = 'Getting Location…';

    navigator.geolocation.getCurrentPosition(
        (position) => {
            urlParams.set('latitude', position.coords.latitude);
            urlParams.set('longitude', position.coords.longitude);
            urlParams.set('distance', distance);

            window.location.search = urlParams.toString();
        },
        (error) => {
            if (error.code === error.PERMISSION_DENIED) {
                locationError.textContent =
                    'Location access was denied. Allow location access in your browser’s site settings and try again.';
            } else if (error.code === error.TIMEOUT) {
                locationError.textContent =
                    'Getting your location took too long. Please try again.';
            } else {
                locationError.textContent =
                    'Your location could not be determined. Please try again.';
            }

            filterButton.disabled = false;
            filterButton.textContent = 'Apply Distance Filter';
        },
        { timeout: 10000 }
    );
});
