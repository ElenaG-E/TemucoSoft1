// TemucoSoft - Main JavaScript File

// Configuración global
const App = {
    API_BASE_URL: '/api/',
    CSRF_TOKEN: null,
    
    // Inicialización
    init() {
        this.setupCSRF();
        this.loadCartCount();
        this.setupEventListeners();
    },
    
    // Configurar CSRF token
    setupCSRF() {
        const cookies = document.cookie.split(';');
        for (let cookie of cookies) {
            const [name, value] = cookie.trim().split('=');
            if (name === 'csrftoken') {
                this.CSRF_TOKEN = value;
                break;
            }
        }
    },
    
    // Cargar contador del carrito
    loadCartCount() {
        const cart = this.getCart();
        const count = cart.reduce((sum, item) => sum + item.quantity, 0);
        const cartCount = document.getElementById('cart-count');
        if (cartCount) {
            cartCount.textContent = count;
            cartCount.style.display = count > 0 ? 'inline' : 'none';
        }
    },
    
    // Configurar event listeners
    setupEventListeners() {
        // Manejar errores de red
        window.addEventListener('online', () => {
            this.showNotification('Conexión restaurada', 'success');
        });
        
        window.addEventListener('offline', () => {
            this.showNotification('Sin conexión a internet', 'warning');
        });
    },
    
    // Obtener carrito del localStorage
    getCart() {
        try {
            const cart = localStorage.getItem('temuchosoft_cart');
            return cart ? JSON.parse(cart) : [];
        } catch (error) {
            console.error('Error loading cart:', error);
            return [];
        }
    },
    
    // Guardar carrito en localStorage
    saveCart(cart) {
        try {
            localStorage.setItem('temuchosoft_cart', JSON.stringify(cart));
            this.loadCartCount();
            return true;
        } catch (error) {
            console.error('Error saving cart:', error);
            return false;
        }
    },
    
    // Agregar producto al carrito
    addToCart(productId, quantity = 1) {
        const cart = this.getCart();
        const existingItem = cart.find(item => item.product_id === productId);
        
        if (existingItem) {
            existingItem.quantity += quantity;
        } else {
            cart.push({
                product_id: productId,
                quantity: quantity,
                added_at: new Date().toISOString()
            });
        }
        
        if (this.saveCart(cart)) {
            this.showNotification('Producto agregado al carrito', 'success');
            return true;
        }
        return false;
    },
    
    // Remover producto del carrito
    removeFromCart(productId) {
        const cart = this.getCart();
        const updatedCart = cart.filter(item => item.product_id !== productId);
        
        if (this.saveCart(updatedCart)) {
            this.showNotification('Producto removido del carrito', 'info');
            return true;
        }
        return false;
    },
    
    // Actualizar cantidad en el carrito
    updateCartQuantity(productId, quantity) {
        if (quantity <= 0) {
            return this.removeFromCart(productId);
        }
        
        const cart = this.getCart();
        const item = cart.find(item => item.product_id === productId);
        
        if (item) {
            item.quantity = quantity;
            if (this.saveCart(cart)) {
                return true;
            }
        }
        return false;
    },
    
    // Limpiar carrito
    clearCart() {
        if (this.saveCart([])) {
            this.showNotification('Carrito limpiado', 'info');
            return true;
        }
        return false;
    },
    
    // Mostrar notificación
    showNotification(message, type = 'info', duration = 3000) {
        const notification = document.createElement('div');
        notification.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
        notification.style.cssText = 'top: 20px; right: 20px; z-index: 9999; min-width: 300px;';
        notification.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        document.body.appendChild(notification);
        
        setTimeout(() => {
            if (notification.parentNode) {
                notification.parentNode.removeChild(notification);
            }
        }, duration);
    },
    
    // Formatear precio
    formatPrice(price) {
        return new Intl.NumberFormat('es-CL', {
            style: 'currency',
            currency: 'CLP',
            minimumFractionDigits: 0
        }).format(price);
    },
    
    // Formatear fecha
    formatDate(dateString) {
        return new Date(dateString).toLocaleDateString('es-CL', {
            year: 'numeric',
            month: 'long',
            day: 'numeric'
        });
    },
    
    // Validar email
    validateEmail(email) {
        const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        return re.test(email);
    },
    
    // Validar RUT chileno
    validateRut(rut) {
        const cleanRut = rut.replace(/[^\d]/g, '');
        if (cleanRut.length < 7) return false;
        
        const body = cleanRut.slice(0, -1);
        const dv = cleanRut.slice(-1);
        
        let sum = 0;
        let multiplier = 2;
        
        for (let i = body.length - 1; i >= 0; i--) {
            sum += parseInt(body.charAt(i)) * multiplier;
            multiplier = multiplier === 7 ? 2 : multiplier + 1;
        }
        
        const calculatedDv = 11 - (sum % 11);
        const expectedDv = calculatedDv === 11 ? '0' : calculatedDv === 10 ? 'K' : calculatedDv.toString();
        
        return expectedDv.toUpperCase() === dv.toUpperCase();
    },
    
    // Hacer petición AJAX
    async apiRequest(endpoint, options = {}) {
        const url = this.API_BASE_URL + endpoint;
        const defaultOptions = {
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': this.CSRF_TOKEN
            },
            credentials: 'include'
        };
        
        try {
            const response = await fetch(url, { ...defaultOptions, ...options });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const contentType = response.headers.get('content-type');
            if (contentType && contentType.includes('application/json')) {
                return await response.json();
            }
            
            return response.text();
        } catch (error) {
            console.error('API Request failed:', error);
            this.showNotification('Error de conexión. Intenta nuevamente.', 'danger');
            throw error;
        }
    }
};

// Inicializar cuando el DOM esté listo
document.addEventListener('DOMContentLoaded', function() {
    App.init();
});

// Exportar para uso global
window.App = App;
