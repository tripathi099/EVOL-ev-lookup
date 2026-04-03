let map;
let markers = [];

// Initialize the map
function initializeMap() {
    map = new google.maps.Map(document.getElementById("map"), {
        center: { lat: 47.6097, lng: -122.3331 }, // Centered on Seattle
        zoom: 9,
    });
}

// Function to fetch and display data on the map based on the selected type
function fetchMapData(type) {
    fetch("/get_map_data", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify({ type }),
    })
        .then((response) => response.json())
        .then((data) => {
            clearMarkers(); // Remove any existing markers on the map

            // Add new markers based on fetched data
            data.forEach((entry) => {
                const [lng, lat] = entry.coordinates;
                const popupContent = `
                    <div>
                        <h4>${entry.Make || "N/A"} ${entry.Model || "N/A"}</h4>
                        <p><strong>Type:</strong> ${entry["Electric Vehicle Type"] || "N/A"}</p>
                        <p><strong>Range:</strong> ${entry["Electric Range"] || "N/A"} miles</p>
                        <p><strong>Year:</strong> ${entry["Model Year"] || "N/A"}</p>
                        <p><strong>County:</strong> ${entry.County || "N/A"}</p>
                        <p><strong>City:</strong> ${entry.City || "N/A"}</p>
                    </div>
                `;

                // Create a new marker
                const marker = new google.maps.Marker({
                    position: { lat, lng },
                    map,
                });

                // Add an info window to the marker
                const infoWindow = new google.maps.InfoWindow({
                    content: popupContent,
                });

                // Open info window on marker click
                marker.addListener("click", () => {
                    infoWindow.open(map, marker);
                });

                markers.push(marker); // Store the marker for clearing later
            });
        })
        .catch((error) => console.error("Error fetching map data:", error));
}

// Function to clear existing markers from the map
function clearMarkers() {
    markers.forEach((marker) => marker.setMap(null)); // Remove markers from the map
    markers = []; // Clear the markers array
}

// Event Listeners for Buttons
document.getElementById("btn-ev-cars").addEventListener("click", () => {
    fetchMapData("registrations"); // Fetch and display all EV registrations
});

document.getElementById("btn-longest-range").addEventListener("click", () => {
    fetchMapData("longest_range"); // Fetch and display top 10 longest-range EVs
});

document.getElementById("btn-clean-energy").addEventListener("click", () => {
    fetchMapData("clean_energy"); // Fetch and display EVs eligible for clean energy
});

document.getElementById("btn-bev").addEventListener("click", () => {
    fetchMapData("bev"); // Fetch and display Battery Electric Vehicles (BEVs)
});

document.getElementById("btn-phev").addEventListener("click", () => {
    fetchMapData("phev"); // Fetch and display Plug-In Hybrid Electric Vehicles (PHEVs)
});

// Initialize the map on page load
initializeMap();
