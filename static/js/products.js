// Products Page JavaScript

const ProductsPage = {
    currentPage: 1,
    pageSize: 12,
    filters: {
        search: '',
        category: '',
        min_price: '',
        max_price: ''
    },
    
    init() {
        this.loadProducts();
        this.setupEventListeners();
    },

    // Cargar productos con filtros
    async loadProducts(page = 1) {
        try {
            this.showLoading();
            
            let url = `products/?page=${page}&page_size=${this.pageSize}`;
            
            if (this.filters.search) {
                url += `&search=${encodeURIComponent(this.filters.search)}`;
            }
            
            if (this.filters.category) {
                url += `&category=${encodeURIComponent(this.filters.category)}`;
            }
            
            if (this.filters.min_price) {
                url += `&min_price=${this.filters.min_price}`;
            }
            
            if (this.filters.max_price) {
                url += `&max_price=${this.filters.max_price}`;
            }
            
            const response = await App.apiRequest(url);
            this.renderProducts(response.results || []);
            this.renderPagination(response);
            
        } catch (error) {
            console.error('Error loading products:', error);
            this.showErrorLoadingProducts();
        }
    },

    // Renderizar productos
    renderProducts(products) {
        const container = document.getElementById('products-grid');
        if (!container) return;

        if (products.length === 0) {
            container.innerHTML = `
                <div class="col-12 text-center">
                    <div class="alert alert-info">
                        <i class="fas fa-search"></i>
                        No se encontraron productos con los filtros aplicados
                    </div>
                </div>
            `;
            return;
        }

        container.innerHTML = products.map(product => `
            <div class="col-lg-3 col-md-4 col-sm-6 mb-4">
                <div class="card product-card h-100">
                    <div class="position-relative">
                        <img src="${product.image || '/static/images/placeholder.jpg'}" 
                             class="card-img-top" alt="${product.name}"
                             style="height: 200px; object-fit: cover;">
                        ${product.category ? `<span class="badge bg-primary position-absolute top-0 start-0 m-2">${product.category}</span>` : ''}
                    </div>
                    <div class="card-body d-flex flex-column">
                        <h6 class="card-title">${product.name}</h6>
                        <p class="card-text text-muted small flex-grow-1">${product.description || ''}</p>
                        <div class="mt-auto">
                            <div class="d-flex justify-content-between align-items-center">
                                <span class="h6 mb-0 text-primary">${App.formatPrice(product.price)}</span>
                                <button class="btn btn-primary btn-sm" 
                                        onclick="ProductsPage.addToCart(${product.id})"
                                        title="Agregar al carrito">
                                    <i class="fas fa-cart-plus"></i>
                                </button>
                            </div>
                            <button class="btn btn-outline-primary btn-sm w-100 mt-2" 
                                    onclick="ProductsPage.showProductDetail(${product.id})">
                                <i class="fas fa-eye"></i> Ver detalles
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        `).join('');
    },

    // Renderizar paginación
    renderPagination(response) {
        const container = document.getElementById('products-pagination');
        if (!container || !response.next && !response.previous) return;

        container.innerHTML = '';

        // Botón anterior
        if (response.previous) {
            const prevLi = document.createElement('li');
            prevLi.className = 'page-item';
            prevLi.innerHTML = `
                <a class="page-link" href="#" onclick="ProductsPage.changePage(${this.currentPage - 1})">
                    <i class="fas fa-chevron-left"></i>
                </a>
            `;
            container.appendChild(prevLi);
        }

        // Números de página
        const currentPage = Math.ceil((response.count - (response.count % this.pageSize)) / this.pageSize) + 1;
        const totalPages = Math.ceil(response.count / this.pageSize);
        
        for (let i = 1; i <= Math.min(totalPages, 5); i++) {
            const li = document.createElement('li');
            li.className = `page-item ${i === currentPage ? 'active' : ''}`;
            li.innerHTML = `
                <a class="page-link" href="#" onclick="ProductsPage.changePage(${i})">${i}</a>
            `;
            container.appendChild(li);
        }

        // Botón siguiente
        if (response.next) {
            const nextLi = document.createElement('li');
            nextLi.className = 'page-item';
            nextLi.innerHTML = `
                <a class="page-link" href="#" onclick="ProductsPage.changePage(${this.currentPage + 1})">
                    <i class="fas fa-chevron-right"></i>
                </a>
            `;
            container.appendChild(nextLi);
        }
    },

    // Cambiar página
    changePage(page) {
        this.currentPage = page;
        this.loadProducts(page);
    },

    // Agregar al carrito
    addToCart(productId) {
        if (App.addToCart(productId, 1)) {
            const button = event.target.closest('button');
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

    // Mostrar detalle del producto
    async showProductDetail(productId) {
        try {
            const product = await App.apiRequest(`products/${productId}/`);
            this.renderProductModal(product);
            new bootstrap.Modal(document.getElementById('productModal')).show();
        } catch (error) {
            console.error('Error loading product detail:', error);
            App.showNotification('Error al cargar el detalle del producto', 'danger');
        }
    },

    // Renderizar modal del producto
    renderProductModal(product) {
        const modal = document.getElementById('productModal');
        const title = document.getElementById('productModalTitle');
        const body = document.getElementById('productModalBody');
        const addToCartBtn = document.getElementById('add-to-cart-modal');

        title.textContent = product.name;
        body.innerHTML = `
            <div class="row">
                <div class="col-md-6">
                    <img src="${product.image || '/static/images/placeholder.jpg'}" 
                         class="img-fluid rounded" alt="${product.name}">
                </div>
                <div class="col-md-6">
                    <h4>${product.name}</h4>
                    <p class="text-muted">${product.category || 'Sin categoría'}</p>
                    <p>${product.description || 'Sin descripción'}</p>
                    <h5 class="text-primary">${App.formatPrice(product.price)}</h5>
                    <div class="mb-3">
                        <label for="quantity" class="form-label">Cantidad:</label>
                        <div class="input-group" style="width: 120px;">
                            <button class="btn btn-outline-secondary" type="button" onclick="ProductsPage.decrementQuantity()">-</button>
                            <input type="number" class="form-control text-center" id="quantity" value="1" min="1" max="99">
                            <button class="btn btn-outline-secondary" type="button" onclick="ProductsPage.incrementQuantity()">+</button>
                        </div>
                    </div>
                </div>
            </div>
        `;

        addToCartBtn.onclick = () => {
            const quantity = parseInt(document.getElementById('quantity').value);
            if (App.addToCart(product.id, quantity)) {
                bootstrap.Modal.getInstance(modal).hide();
            }
        };
    },

    // Incrementar cantidad
    incrementQuantity() {
        const input = document.getElementById('quantity');
        const currentValue = parseInt(input.value);
        if (currentValue < 99) {
            input.value = currentValue + 1;
        }
    },

    // Decrementar cantidad
    decrementQuantity() {
        const input = document.getElementById('quantity');
        const currentValue = parseInt(input.value);
        if (currentValue > 1) {
            input.value = currentValue - 1;
        }
    },

    // Mostrar loading
    showLoading() {
        const container = document.getElementById('products-grid');
        if (container) {
            container.innerHTML = `
                <div class="col-12 text-center">
                    <div class="spinner-border" role="status">
                        <span class="visually-hidden">Cargando productos...</span>
                    </div>
                </div>
            `;
        }
    },

    // Mostrar error al cargar productos
    showErrorLoadingProducts() {
        const container = document.getElementById('products-grid');
        if (container) {
            container.innerHTML = `
                <div class="col-12 text-center">
                    <div class="alert alert-danger">
                        <i class="fas fa-exclamation-triangle"></i>
                        Error al cargar productos. Intenta nuevamente.
                        <button class="btn btn-sm btn-outline-danger ms-2" onclick="ProductsPage.loadProducts()">
                            Reintentar
                        </button>
                    </div>
                </div>
            `;
        }
    },

    // Configurar event listeners
    setupEventListeners() {
        // Búsqueda en tiempo real
        const searchInput = document.getElementById('search-input');
        if (searchInput) {
            let searchTimeout;
            searchInput.addEventListener('input', (e) => {
                clearTimeout(searchTimeout);
                searchTimeout = setTimeout(() => {
                    this.filters.search = e.target.value;
                    this.currentPage = 1;
                    this.loadProducts();
                }, 500);
            });
        }

        // Filtro por categoría
        const categoryFilter = document.getElementById('category-filter');
        if (categoryFilter) {
            categoryFilter.addEventListener('change', (e) => {
                this.filters.category = e.target.value;
                this.currentPage = 1;
                this.loadProducts();
            });
        }

        // Filtro de precio
        const priceInputs = document.querySelectorAll('#min-price, #max-price');
        priceInputs.forEach(input => {
            input.addEventListener('change', () => {
                this.filters.min_price = document.getElementById('min-price')?.value || '';
                this.filters.max_price = document.getElementById('max-price')?.value || '';
                this.currentPage = 1;
                this.loadProducts();
            });
        });
    }
};

// Inicializar cuando el DOM esté listo
document.addEventListener('DOMContentLoaded', function() {
    ProductsPage.init();
});
