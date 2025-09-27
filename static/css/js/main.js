document.addEventListener('DOMContentLoaded', () => {
    // Select all accordion headers
    const accordionHeaders = document.querySelectorAll('.accordion-header');

    accordionHeaders.forEach(header => {
        header.addEventListener('click', () => {
            const content = header.nextElementSibling;
            const toggleIcon = header.querySelector('.toggle-icon');

            // Toggle 'active' class on the header
            header.classList.toggle('active');

            // Toggle 'open' class on the content
            content.classList.toggle('open');
        });
    });
});