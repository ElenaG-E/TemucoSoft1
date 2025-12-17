// Orders Page JavaScript

const OrdersPage = {
    orders: [],
    currentFilter: '',
    currentSearch: '',
    
    init() {
        this.loadOrders();
        this.setupEventListeners();
    },

    // Cargar pedidos
    async loadOrders() {
        try {
            this.showLoading();
            
            // Simular carga de pedidos para demo
            setTimeout(() => {
                this.orders = [
                    {
                        id: 1,
                        order_number: 'TS-2025-001',
                        customer_name: 'Juan Pérez',
                        total: 299990,
                        status: 'enviado',
                        created_at: '2025-12-15T10:30:00Z',
                        items: [
                            {
                                product: {
                                    name: 'Samsung Galaxy A54',
                                    price: 299990
                                },
                                quantity: 1,
                                unit_price: 299990
                            }
                        ]
                    },
                    {
                        id: 2,
                        order_number: 'TS-2025-002',
                        customer_name: 'María González',
                        total: 89990,
                        status: 'entregado',
                        created_at: '2025-12-10T14:15:00Z',
                        items: [
                            {
                                product: {
                                    name: 'Audífonos Bluetooth Sony',
                                    price: 89990
                                },
                                quantity: 1,
                                unit_price: 89990
                            }
                        ]
                    }
                ];
                
                this.renderOrders();
            }, 1000);
            
        } catch (error) {
            console.error('Error loading orders:', error);
            this.showErrorLoadingOrders();
        }
    },

    // Renderizar pedidos
    renderOrders() {
        const container = document.getElementById('orders-container');
        const emptyState = document.getElementById('empty-orders');
        
        if (!container) return;

        if (this.orders.length === 0) {
            container.style.display = 'none';
            if (emptyState) emptyState.style.display = 'block';
            return;
        }

        if (emptyState) emptyState.style.display = 'none';
        container.style.display = 'block';

        container.innerHTML = this.orders.map(order => `
            <div class="card mb-3">
                <div class="card-header d-flex justify-content-between align-items-center">
                    <div>
                        <h6 class="mb-0">Pedido #${order.order_number}</h6>
                        <small class="text-muted">${App.formatDate(order.created_at)}</small>
                    </div>
                    <div class="text-end">
                        <span class="badge bg-${this.getStatusColor(order.status)}">${this.getStatusText(order.status)}</span>
                        <div class="fw-bold">${App.formatPrice(order.total)}</div>
                    </div>
                </div>
                <div class="card-body">
                    <div class="row">
                        <div class="col-md-8">
                            <p class="mb-2"><strong>Cliente:</strong> ${order.customer_name}</p>
                            <p class="mb-2"><strong>Productos:</strong></p>
                            <ul class="list-unstyled">
                                ${order.items.map(item => `
                                    <li class="mb-1">
                                        <i class="fas fa-check text-success"></i>
                                        ${item.product.name} (x${item.quantity})
                                    </li>
                                `).join('')}
                            </ul>
                        </div>
                        <div class="col-md-4 text-md-end">
                            <button class="btn btn-outline-primary btn-sm" 
                                    onclick="OrdersPage.showOrderDetail(${order.id})">
                                <i class="fas fa-eye"></i> Ver Detalles
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        `).join('');
    },

    // Obtener color del estado
    getStatusColor(status) {
        const colors = {
            'pendiente': 'warning',
            'confirmado': 'info',
            'preparando': 'secondary',
            'enviado': 'primary',
            'entregado': 'success',
            'cancelado': 'danger'
        };
        return colors[status] || 'secondary';
    },

    // Obtener texto del estado
    getStatusText(status) {
        const texts = {
            'pendiente': 'Pendiente',
            'confirmado': 'Confirmado',
            'preparando': 'Preparando',
            'enviado': 'Enviado',
            'entregado': 'Entregado',
            'cancelado': 'Cancelado'
        };
        return texts[status] || status;
    },

    // Mostrar detalle del pedido
    showOrderDetail(orderId) {
        const order = this.orders.find(o => o.id === orderId);
        if (!order) return;

        const modal = document.getElementById('orderModal');
        const title = modal.querySelector('.modal-title');
        const body = modal.querySelector('#orderModalBody');

        title.textContent = `Detalle del Pedido #${order.order_number}`;
        body.innerHTML = `
            <div class="row">
                <div class="col-md-6">
                    <h6>Información del Pedido</h6>
                    <p><strong>Número:</strong> ${order.order_number}</p>
                    <p><strong>Cliente:</strong> ${order.customer_name}</p>
                    <p><strong>Fecha:</strong> ${App.formatDate(order.created_at)}</p>
                    <p><strong>Estado:</strong> 
                        <span class="badge bg-${this.getStatusColor(order.status)}">${this.getStatusText(order.status)}</span>
                    </p>
                </div>
                <div class="col-md-6">
                    <h6>Productos</h6>
                    <ul class="list-group">
                        ${order.items.map(item => `
                            <li class="list-group-item d-flex justify-content-between align-items-center">
                                <div>
                                    <h6 class="mb-1">${item.product.name}</h6>
                                    <small class="text-muted">Cantidad: ${item.quantity}</small>
                                </div>
                                <span class="badge bg-primary rounded-pill">
                                    ${App.formatPrice(item.unit_price * item.quantity)}
                                </span>
                            </li>
                        `).join('')}
                    </ul>
                    <div class="mt-3">
                        <div class="d-flex justify-content-between">
                            <strong>Total:</strong>
                            <strong class="text-primary">${App.formatPrice(order.total)}</strong>
                        </div>
                    </div>
                </div>
            </div>
        `;

        // Configurar botón de imprimir
        const printBtn = document.getElementById('print-order');
        printBtn.onclick = () => this.printOrder(order);

        new bootstrap.Modal(modal).show();
    },

    // Imprimir pedido
    printOrder(order) {
        const printWindow = window.open('', '_blank');
        printWindow.document.write(`
            <html>
                <head>
                    <title>Pedido #${order.order_number}</title>
                    <style>
                        body { font-family: Arial, sans-serif; margin: 20px; }
                        .header { text-align: center; margin-bottom: 30px; }
                        .order-info { margin-bottom: 20px; }
                        .items-table { width: 100%; border-collapse: collapse; }
                        .items-table th, .items-table td { border: 1px solid #ddd; padding: 8px; text-align: left; }
                        .items-table th { background-color: #f2f2f2; }
                        .total { text-align: right; font-weight: bold; font-size: 1.2em; }
                    </style>
                </head>
                <body>
                    <div class="header">
                        <h1>TemucoSoft S.A.</h1>
                        <h2>Pedido #${order.order_number}</h2>
                    </div>
                    
                    <div class="order-info">
                        <p><strong>Cliente:</strong> ${order.customer_name}</p>
                        <p><strong>Fecha:</strong> ${App.formatDate(order.created_at)}</p>
                        <p><strong>Estado:</strong> ${this.getStatusText(order.status)}</p>
                    </div>
                    
                    <table class="items-table">
                        <thead>
                            <tr>
                                <th>Producto</th>
                                <th>Cantidad</th>
                                <th>Precio Unitario</th>
                                <th>Total</th>
                            </tr>
                        </thead>
                        <tbody>
                            ${order.items.map(item => `
                                <tr>
                                    <td>${item.product.name}</td>
                                    <td>${item.quantity}</td>
                                    <td>${App.formatPrice(item.unit_price)}</td>
                                    <td>${App.formatPrice(item.unit_price * item.quantity)}</td>
                                </tr>
                            `).join('')}
                        </tbody>
                    </table>
                    
                    <div class="total">
                        <p>Total: ${App.formatPrice(order.total)}</p>
                    </div>
                </body>
            </html>
        `);
        printWindow.document.close();
        printWindow.print();
    },

    // Mostrar loading
    showLoading() {
        const container = document.getElementById('orders-container');
        if (container) {
            container.innerHTML = `
                <div class="text-center">
                    <div class="spinner-border" role="status">
                        <span class="visually-hidden">Cargando pedidos...</span>
                    </div>
                </div>
            `;
        }
    },

    // Mostrar error al cargar pedidos
    showErrorLoadingOrders() {
        const container = document.getElementById('orders-container');
        if (container) {
            container.innerHTML = `
                <div class="text-center">
                    <div class="alert alert-danger">
                        <i class="fas fa-exclamation-triangle"></i>
                        Error al cargar pedidos. Intenta nuevamente.
                        <button class="btn btn-sm btn-outline-danger ms-2" onclick="OrdersPage.loadOrders()">
                            Reintentar
                        </button>
                    </div>
                </div>
            `;
        }
    },

    // Configurar event listeners
    setupEventListeners() {
        // Filtro por estado
        const statusFilter = document.getElementById('status-filter');
        if (statusFilter) {
            statusFilter.addEventListener('change', (e) => {
                this.currentFilter = e.target.value;
                this.filterOrders();
            });
        }

        // Búsqueda
        const searchInput = document.getElementById('search-orders');
        if (searchInput) {
            let searchTimeout;
            searchInput.addEventListener('input', (e) => {
                clearTimeout(searchTimeout);
                searchTimeout = setTimeout(() => {
                    this.currentSearch = e.target.value;
                    this.filterOrders();
                }, 500);
            });
        }
    },

    // Filtrar pedidos
    filterOrders() {
        let filteredOrders = this.orders;

        // Filtrar por estado
        if (this.currentFilter) {
            filteredOrders = filteredOrders.filter(order => order.status === this.currentFilter);
        }

        // Filtrar por búsqueda
        if (this.currentSearch) {
            const searchTerm = this.currentSearch.toLowerCase();
            filteredOrders = filteredOrders.filter(order => 
                order.order_number.toLowerCase().includes(searchTerm) ||
                order.customer_name.toLowerCase().includes(searchTerm)
            );
        }

        // Renderizar pedidos filtrados
        const container = document.getElementById('orders-container');
        const emptyState = document.getElementById('empty-orders');
        
        if (filteredOrders.length === 0) {
            container.style.display = 'none';
            if (emptyState) emptyState.style.display = 'block';
        } else {
            if (emptyState) emptyState.style.display = 'none';
            container.style.display = 'block';
            container.innerHTML = this.generateOrdersHTML(filteredOrders);
        }
    },

    // Generar HTML de pedidos
    generateOrdersHTML(orders) {
        return orders.map(order => `
            <div class="card mb-3">
                <div class="card-header d-flex justify-content-between align-items-center">
                    <div>
                        <h6 class="mb-0">Pedido #${order.order_number}</h6>
                        <small class="text-muted">${App.formatDate(order.created_at)}</small>
                    </div>
                    <div class="text-end">
                        <span class="badge bg-${this.getStatusColor(order.status)}">${this.getStatusText(order.status)}</span>
                        <div class="fw-bold">${App.formatPrice(order.total)}</div>
                    </div>
                </div>
                <div class="card-body">
                    <div class="row">
                        <div class="col-md-8">
                            <p class="mb-2"><strong>Cliente:</strong> ${order.customer_name}</p>
                            <p class="mb-2"><strong>Productos:</strong></p>
                            <ul class="list-unstyled">
                                ${order.items.map(item => `
                                    <li class="mb-1">
                                        <i class="fas fa-check text-success"></i>
                                        ${item.product.name} (x${item.quantity})
                                    </li>
                                `).join('')}
                            </ul>
                        </div>
                        <div class="col-md-4 text-md-end">
                            <button class="btn btn-outline-primary btn-sm" 
                                    onclick="OrdersPage.showOrderDetail(${order.id})">
                                <i class="fas fa-eye"></i> Ver Detalles
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        `).join('');
    }
};

// Inicializar cuando el DOM esté listo
document.addEventListener('DOMContentLoaded', function() {
    OrdersPage.init();
});

