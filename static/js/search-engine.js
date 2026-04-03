document.getElementById("search-button").addEventListener("click", () => {
    const queryInput = document.getElementById("query-input");
    const resultsContainer = document.getElementById("results-container");
    const loadingIndicator = document.getElementById("loading-indicator");

    // Clear previous results
    resultsContainer.innerHTML = "";
    resultsContainer.classList.add("hidden");
    loadingIndicator.style.display = "block"; // Show the loading indicator

    const query = queryInput.value.trim();

    if (query === "") {
        loadingIndicator.style.display = "none"; // Hide the loading indicator
        resultsContainer.innerHTML = "<p>Please enter a query.</p>";
        resultsContainer.classList.remove("hidden");
        return;
    }

    // Send the query to the backend
    fetch("/search", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify({ query }),
    })
        .then((response) => response.json())
        .then((data) => {
            loadingIndicator.style.display = "none"; // Hide the loading indicator
            resultsContainer.innerHTML = `<p>Results for: <strong>${query}</strong></p>${data.result}`;
            resultsContainer.classList.remove("hidden");
        })
        .catch((error) => {
            loadingIndicator.style.display = "none"; // Hide the loading indicator
            resultsContainer.innerHTML = `<p>An error occurred: ${error.message}</p>`;
            resultsContainer.classList.remove("hidden");
        });
});
