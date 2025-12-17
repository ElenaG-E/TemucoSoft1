// Cart Page JavaScript

const CartPage = {
    cart: [],
    total: 0,
    
    init() {
        this.loadCart();
        this.setupEventListeners();
    },

    // Cargar carrito
    async loadCart() {
        try {
            this.cart = App.getCart();
            if (this.cart.length === 0) {
                this.showEmptyCart();
                return;
            }
            
            // Obtener detalles de productos
            await this.loadProductsDetails();
            this.renderCart();
            this.updateTotals();
            
        } catch (error) {
            console.error('Error loading cart:', error);
            App.showNotification('Error al cargar el carrito', 'danger');
        }
    },

    // Cargar detalles de productos
    async loadProductsDetails() {
        const detailedCart = [];
        
        for (const item of this.cart) {
            try {
                const product = await App.apiRequest(`products/${item.product_id}/`);
                detailedCart.push({
                    ...item,
                    product: product
                });
            } catch (error) {
                console.error(`Error loading product ${item.product_id}:`, error);
                // Continuar con el producto sin detalles
                detailedCart.push({
                    ...item,
                    product: {
                        id: item.product_id,
                        name: `Producto ${item.product_id}`,
                        price: 0,
                        image: '/static/images/placeholder.jpg'
                    }
                });
            }
        }
        
        this.cart = detailedCart;
    },

    // Renderizar carrito
    renderCart() {
        const container = document.getElementById('cart-items');
        if (!container) return;

        if (this.cart.length === 0) {
            this.showEmptyCart();
            return;
        }

        container.innerHTML = this.cart.map((item, index) => `
            <div class="cart-item d-flex align-items-center py-3 border-bottom" data-product-id="${item.product_id}">
                <div class="flex-shrink-0 me-3">
                    <img src="${item.product.image || '/static/images/placeholder.jpg'}" 
                         alt="${item.product.name}" class="img-fluid rounded"
                         style="width: 80px; height: 80px; object-fit: cover;">
                </div>
                <div class="flex-grow-1">
                    <h6 class="mb-1">${item.product.name}</h6>
                    <p class="text-muted mb-2">${item.product.description || ''}</p>
                    <div class="d-flex align-items-center">
                        <span class="text-primary fw-bold">${App.formatPrice(item.product.price)}</span>
                    </div>
                </div>
                <div class="flex-shrink-0">
                    <div class="input-group" style="width: 120px;">
                        <button class="btn btn-outline-secondary btn-sm" type="button" 
                                onclick="CartPage.decrementQuantity(${index})">-</button>
                        <input type="number" class="form-control form-control-sm text-center" 
                               value="${item.quantity}" min="1" max="99"
                               onchange="CartPage.updateQuantity(${index}, this.value)">
                        <button class="btn btn-outline-secondary btn-sm" type="button" 
                                onclick="CartPage.incrementQuantity(${index})">+</button>
                    </div>
                </div>
                <div class="flex-shrink-0 ms-3 text-end">
                    <div class="fw-bold">${App.formatPrice(item.product.price * item.quantity)}</div>
                    <button class="btn btn-outline-danger btn-sm mt-2" 
                            onclick="CartPage.removeItem(${index})"
                            title="Remover producto">
                        <i class="fas fa-trash"></i>
                    </button>
                </div>
            </div>
        `).join('');
    },

    // Mostrar carrito vacío
    showEmptyCart() {
        const container = document.getElementById('cart-items');
        if (container) {
            container.innerHTML = `
                <div class="text-center py-5">
                    <i class="fas fa-shopping-cart fa-3x text-muted mb-3"></i>
                    <h4>Tu carrito está vacío</h4>
                    <p class="text-muted">¡Agrega algunos productos para comenzar!</p>
                    <a href="{% url 'shop_templates:products' %}" class="btn btn-primary">
                        <i class="fas fa-shopping-bag"></i> Ver Productos
                    </a>
                </div>
            `;
        }
        this.updateTotals();
    },

    // Incrementar cantidad
    incrementQuantity(index) {
        const item = this.cart[index];
        if (item.quantity < 99) {
            this.updateQuantity(index, item.quantity + 1);
        }
    },

    // Decrementar cantidad
    decrementQuantity(index) {
        const item = this.cart[index];
        if (item.quantity > 1) {
            this.updateQuantity(index, item.quantity - 1);
        }
    },

    // Actualizar cantidad
    async updateQuantity(index, newQuantity) {
        const quantity = parseInt(newQuantity);
        if (isNaN(quantity) || quantity < 1) return;
        
        const item = this.cart[index];
        item.quantity = quantity;
        
        // Actualizar en localStorage
        App.updateCartQuantity(item.product_id, quantity);
        
        // Actualizar vista
        this.renderCart();
        this.updateTotals();
    },

    // Remover item
    removeItem(index) {
        const item = this.cart[index];
        
        if (confirm(`¿Estás seguro de que quieres remover "${item.product.name}" del carrito?`)) {
            // Remover de localStorage
            App.removeFromCart(item.product_id);
            
            // Remover de la vista
            this.cart.splice(index, 1);
            this.renderCart();
            this.updateTotals();
        }
    },

    // Actualizar totales
    updateTotals() {
        const subtotal = this.cart.reduce((sum, item) => {
            return sum + (item.product.price * item.quantity);
        }, 0);
        
        const shipping = subtotal > 50000 ? 0 : 2990; // Envío gratis sobre $50,000
        const total = subtotal + shipping;
        
        // Actualizar en la vista
        const subtotalEl = document.getElementById('subtotal');
        const shippingEl = document.getElementById('shipping');
        const totalEl = document.getElementById('total');
        const checkoutBtn = document.getElementById('checkout-btn');
        
        if (subtotalEl) subtotalEl.textContent = App.formatPrice(subtotal);
        if (shippingEl) shippingEl.textContent = shipping === 0 ? 'Gratis' : App.formatPrice(shipping);
        if (totalEl) totalEl.textContent = App.formatPrice(total);
        
        if (checkoutBtn) {
            checkoutBtn.disabled = this.cart.length === 0;
            if (this.cart.length === 0) {
                checkoutBtn.innerHTML = '<i class="fas fa-shopping-cart"></i> Carrito Vacío';
            } else {
                checkoutBtn.innerHTML = '<i class="fas fa-credit-card"></i> Proceder al Pago';
            }
        }
    },

    // Proceder al checkout
    showCheckout() {
        if (this.cart.length === 0) {
            App.showNotification('Tu carrito está vacío', 'warning');
            return;
        }
        
        // Verificar si el usuario está autenticado
        // En un caso real, verificarías el estado de autenticación
        new bootstrap.Modal(document.getElementById('checkoutModal')).show();
    },

    // Confirmar pedido
    async confirmCheckout() {
        const form = document.getElementById('checkout-form');
        const formData = new FormData(form);
        
        // Validar campos
        const customerName = formData.get('customer-name') || document.getElementById('customer-name').value;
        const customerEmail = formData.get('customer-email') || document.getElementById('customer-email').value;
        const customerPhone = formData.get('customer-phone') || document.getElementById('customer-phone').value;
        const shippingAddress = formData.get('shipping-address') || document.getElementById('shipping-address').value;
        const paymentMethod = formData.get('payment-method') || document.getElementById('payment-method').value;
        
        if (!customerName || !customerEmail || !customerPhone || !shippingAddress || !paymentMethod) {
            App.showNotification('Por favor completa todos los campos', 'warning');
            return;
        }
        
        try {
            // Crear pedido
            const orderData = {
                customer_name: customerName,
                customer_email: customerEmail,
                customer_phone: customerPhone,
                customer_address: shippingAddress,
                items: this.cart.map(item => ({
                    product: item.product_id,
                    quantity: item.quantity,
                    unit_price: item.product.price
                })),
                payment_method: paymentMethod
            };
            
            const order = await App.apiRequest('orders/', {
                method: 'POST',
                body: JSON.stringify(orderData)
            });
            
            // Limpiar carrito
            App.clearCart();
            
            // Cerrar modal
            bootstrap.Modal.getInstance(document.getElementById('checkoutModal')).hide();
            
            // Mostrar confirmación
            App.showNotification(`¡Pedido #${order.order_number} creado exitosamente!`, 'success');
            
            // Redirigir a pedidos
            setTimeout(() => {
                window.location.href = "{% url 'shop_templates:orders' %}";
            }, 2000);
            
        } catch (error) {
            console.error('Error creating order:', error);
            App.showNotification('Error al crear el pedido. Intenta nuevamente.', 'danger');
        }
    },

    // Configurar event listeners
    setupEventListeners() {
        const checkoutBtn = document.getElementById('checkout-btn');
        if (checkoutBtn) {
            checkoutBtn.addEventListener('click', () => this.showCheckout());
        }
        
        const confirmCheckoutBtn = document.getElementById('confirm-checkout');
        if (confirmCheckoutBtn) {
            confirmCheckoutBtn.addEventListener('click', () => this.confirmCheckout());
        }
        
        // Validación de formulario en tiempo real
        const inputs = document.querySelectorAll('#checkout-form input, #checkout-form select');
        inputs.forEach(input => {
            input.addEventListener('blur', this.validateField);
        });
    },

    // Validar campo
    validateField(event) {
        const field = event.target;
        const value = field.value.trim();
        
        // Remover clases previas
        field.classList.remove('is-valid', 'is-invalid');
        
        // Validaciones específicas
        if (field.type === 'email') {
            if (value && !App.validateEmail(value)) {
                field.classList.add('is-invalid');
                return false;
            }
        }
        
        if (field.required && !value) {
            field.classList.add('is-invalid');
            return false;
        }
        
        if (value) {
            field.classList.add('is-valid');
        }
        
        return true;
    }
};

// Inicializar cuando el DOM esté listo
document.addEventListener('DOMContentLoaded', function() {
    CartPage.init();
});
