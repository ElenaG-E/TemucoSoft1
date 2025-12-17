// Home Page JavaScript

const HomePage = {
    init() {
        this.loadFeaturedProducts();
        this.setupEventListeners();
    },

    // Cargar productos destacados
    async loadFeaturedProducts() {
        try {
            const response = await App.apiRequest('products/?featured=true');
            this.renderFeaturedProducts(response.results || []);
        } catch (error) {
            console.error('Error loading featured products:', error);
            this.showErrorLoadingProducts();
        }
    },

    // Renderizar productos destacados
    renderFeaturedProducts(products) {
        const container = document.getElementById('featured-products');
        if (!container) return;

        if (products.length === 0) {
            container.innerHTML = `
                <div class="col-12 text-center">
                    <p class="text-muted">No hay productos destacados disponibles</p>
                </div>
            `;
            return;
        }

        container.innerHTML = products.map(product => `
            <div class="col-lg-4 col-md-6 mb-4">
                <div class="card product-card h-100">
                    <img src="${product.image || '/static/images/placeholder.jpg'}" 
                         class="card-img-top" alt="${product.name}" 
                         style="height: 200px; object-fit: cover;">
                    <div class="card-body">
                        <h5 class="card-title">${product.name}</h5>
                        <p class="card-text text-muted">${product.description || ''}</p>
                        <div class="d-flex justify-content-between align-items-center">
                            <span class="h5 mb-0 text-primary">${App.formatPrice(product.price)}</span>
                            <button class="btn btn-primary btn-sm" onclick="HomePage.addToCart(${product.id})">
                                <i class="fas fa-cart-plus"></i> Agregar
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        `).join('');

        // Aplicar animación
        container.classList.add('fade-in');
    },

    // Agregar al carrito
    addToCart(productId) {
        if (App.addToCart(productId, 1)) {
            // Feedback visual
            const button = event.target;
            const originalText = button.innerHTML;
            button.innerHTML = '<i class="fas fa-check"></i> Agregado';
            button.classList.remove('btn-primary');
            button.classList.add('btn-success');
            
            setTimeout(() => {
                button.innerHTML = originalText;
                button.classList.remove('btn-success');
                button.classList.add('btn-primary');
            }, 2000);
        }
    },

    // Mostrar error al cargar productos
    showErrorLoadingProducts() {
        const container = document.getElementById('featured-products');
        if (container) {
            container.innerHTML = `
                <div class="col-12 text-center">
                    <div class="alert alert-warning">
                        <i class="fas fa-exclamation-triangle"></i>
                        Error al cargar productos destacados
                    </div>
                </div>
            `;
        }
    },

    // Configurar event listeners
    setupEventListeners() {
        // Smooth scroll para enlaces internos
        document.querySelectorAll('a[href^="#"]').forEach(anchor => {
            anchor.addEventListener('click', function (e) {
                e.preventDefault();
                const target = document.querySelector(this.getAttribute('href'));
                if (target) {
                    target.scrollIntoView({
                        behavior: 'smooth',
                        block: 'start'
                    });
                }
            });
        });

        // Lazy loading para imágenes
        this.setupLazyLoading();

        // Animaciones en scroll
        this.setupScrollAnimations();
    },

    // Configurar lazy loading
    setupLazyLoading() {
        if ('IntersectionObserver' in window) {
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

            document.querySelectorAll('img[data-src]').forEach(img => {
                imageObserver.observe(img);
            });
        }
    },

    // Configurar animaciones en scroll
    setupScrollAnimations() {
        if ('IntersectionObserver' in window) {
            const animationObserver = new IntersectionObserver((entries) => {
                entries.forEach(entry => {
                    if (entry.isIntersecting) {
                        entry.target.classList.add('fade-in');
                    }
                });
            }, {
                threshold: 0.1
            });

            // Observar elementos con animación
            document.querySelectorAll('.category-card, .feature-icon').forEach(el => {
                animationObserver.observe(el);
            });
        }
    }
};

// Inicializar cuando el DOM esté listo
document.addEventListener('DOMContentLoaded', function() {
    HomePage.init();
});
