// JavaScript to ensure carousel functionality
document.addEventListener("DOMContentLoaded", () => {
    const items = document.querySelectorAll(".carousel-item");
    let currentIndex = 0;

    function showNextItem() {
        items[currentIndex].style.opacity = 0; // Hide current
        currentIndex = (currentIndex + 1) % items.length; // Move to next
        items[currentIndex].style.opacity = 1; // Show next
    }

    setInterval(showNextItem, 3000); // Change item every 3 seconds
});
