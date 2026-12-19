// Products page enhancement JavaScript
document.addEventListener('DOMContentLoaded', function () {
    // Initialize products page functionality
    initializeProductsPage();
});

function initializeProductsPage() {
    // Auto-submit form when category or sort changes
    const autoSubmitElements = document.querySelectorAll('#category, #sort');
    autoSubmitElements.forEach(element => {
        element.addEventListener('change', function () {
            this.form.submit();
        });
    });

    // Price range validation
    const minPrice = document.querySelector('input[name="min_price"]');
    const maxPrice = document.querySelector('input[name="max_price"]');

    if (minPrice && maxPrice) {
        minPrice.addEventListener('input', function () {
            if (maxPrice.value && parseInt(this.value) > parseInt(maxPrice.value)) {
                maxPrice.value = this.value;
            }
        });

        maxPrice.addEventListener('input', function () {
            if (minPrice.value && parseInt(this.value) < parseInt(minPrice.value)) {
                minPrice.value = this.value;
            }
        });
    }

    // Add to cart functionality (if cart is implemented)
    initializeAddToCart();
}


function initializeAddToCart() {
    // Add to cart buttons functionality
    const addToCartButtons = document.querySelectorAll('.add-to-cart-btn');

    addToCartButtons.forEach(button => {
        button.addEventListener('click', function (e) {
            e.preventDefault();

            const productId = this.dataset.productId;
            const productName = this.dataset.productName;

            // Show loading state
            const originalText = this.innerHTML;
            this.innerHTML = '<i class="bi bi-hourglass-split me-2"></i>Adding...';
            this.disabled = true;

            // Simulate add to cart (replace with actual cart API call)
            setTimeout(() => {
                // Show success message
                showNotification(`Added ${productName} to cart!`, 'success');

                // Reset button
                this.innerHTML = originalText;
                this.disabled = false;
            }, 1000);
        });
    });
}

function showNotification(message, type = 'info') {
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
    notification.style.cssText = 'top: 20px; right: 20px; z-index: 9999; min-width: 300px;';
    notification.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;

    // Add to page
    document.body.appendChild(notification);

    // Auto-remove after 5 seconds
    setTimeout(() => {
        if (notification.parentNode) {
            notification.remove();
        }
    }, 5000);
}

// Lazy loading for product images
function initializeLazyLoading() {
    const images = document.querySelectorAll('img[data-src]');

    const imageObserver = new IntersectionObserver((entries, observer) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                const img = entry.target;
                img.src = img.dataset.src;
                img.classList.remove('lazy');
                imageObserver.unobserve(img);
            }
        });
    });

    images.forEach(img => imageObserver.observe(img));
}

// Initialize lazy loading when DOM is ready
if ('IntersectionObserver' in window) {
    initializeLazyLoading();
}

// Enhanced filtering with AJAX (optional)
function initializeAjaxFiltering() {
    const filterForm = document.querySelector('form[action*="products"]');
    if (!filterForm) return;

    const filterInputs = filterForm.querySelectorAll('input, select');
    let filterTimeout;

    filterInputs.forEach(input => {
        input.addEventListener('change', function () {
            clearTimeout(filterTimeout);

            // Don't auto-submit for text inputs
            if (input.type === 'text' || input.type === 'number') {
                return;
            }

            filterTimeout = setTimeout(() => {
                filterForm.submit();
            }, 500);
        });
    });
}

// Initialize AJAX filtering
initializeAjaxFiltering();

