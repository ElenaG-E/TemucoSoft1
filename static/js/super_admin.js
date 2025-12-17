// super_admin.js - Funcionalidad del Dashboard Super Admin
// Este archivo contiene las funciones JavaScript para el dashboard

const SuperAdmin = {
    init() {
        // Verificar autenticación antes de inicializar
        if (!this.isAuthenticated()) {
            this.showNotification('No tienes permisos para acceder a esta página', 'error');
            setTimeout(() => {
                window.location.href = '/shop/login/';
            }, 2000);
            return;
        }
        
        this.setupEventListeners();
        this.loadTenants();
    },

    setupEventListeners() {
        // Formularios modales
        const tenantForm = document.getElementById('tenantForm');
        const adminForm = document.getElementById('adminForm');
        
        if (tenantForm) {
            tenantForm.addEventListener('submit', this.handleTenantSubmit.bind(this));
        }
        
        if (adminForm) {
            adminForm.addEventListener('submit', this.handleAdminSubmit.bind(this));
        }

        // Cerrar modales al hacer clic fuera
        window.addEventListener('click', (event) => {
            const tenantModal = document.getElementById('tenantModal');
            const adminModal = document.getElementById('adminModal');
            
            if (event.target === tenantModal) {
                this.closeTenantModal();
            }
            if (event.target === adminModal) {
                this.closeAdminModal();
            }
        });
    },



    async loadTenants() {
        try {
            const token = this.getAuthToken();
            if (!token) {
                this.showNotification('No hay sesión activa', 'error');
                return;
            }

            const response = await fetch('/api/companies/companies/', {
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${token}`
                }
            });
            
            if (response.ok) {
                const companies = await response.json();
                this.renderTenants(companies);
                this.populateCompanySelect(companies);
            } else {
                if (response.status === 401) {
                    this.showNotification('Sesión expirada. Por favor, inicia sesión nuevamente.', 'error');
                    setTimeout(() => {
                        window.location.href = '/shop/login/';
                    }, 2000);
                    return;
                }
                throw new Error('Error al cargar tenants');
            }
        } catch (error) {
            console.error('Error:', error);
            this.showNotification('Error al cargar la lista de tenants', 'error');
        }
    },

    renderTenants(companies) {
        const container = document.getElementById('tenants-list');
        if (!container) return;

        if (companies.length === 0) {
            container.innerHTML = `
                <div style="text-align: center; padding: 40px; color: #666;">
                    <i class="fas fa-building" style="font-size: 3em; margin-bottom: 15px; opacity: 0.3;"></i>
                    <p>No hay tenants creados aún</p>
                    <p>Crea tu primer tenant usando el botón de arriba</p>
                </div>
            `;
            return;
        }

        const table = `
            <table class="tenants-table">
                <thead>
                    <tr>
                        <th>Empresa</th>
                        <th>RUT</th>
                        <th>Email</th>
                        <th>Plan</th>
                        <th>Estado</th>
                        <th>Usuarios</th>
                        <th>Fecha Creación</th>
                    </tr>
                </thead>
                <tbody>
                    ${companies.map(company => `
                        <tr>
                            <td><strong>${company.name}</strong></td>
                            <td>${company.rut}</td>
                            <td>${company.email}</td>
                            <td>
                                <span class="plan-badge plan-${company.plan}">
                                    ${company.plan.charAt(0).toUpperCase() + company.plan.slice(1)}
                                </span>
                            </td>
                            <td>
                                <span class="status-badge ${company.is_active ? 'status-active' : 'status-inactive'}">
                                    ${company.is_active ? 'Activo' : 'Inactivo'}
                                </span>
                            </td>
                            <td>
                                <span style="color: #667eea; font-weight: 600;">
                                    ${company.user_count || 0}
                                </span>
                            </td>
                            <td>${new Date(company.created_at).toLocaleDateString()}</td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        `;

        container.innerHTML = table;
    },

    populateCompanySelect(companies) {
        const select = document.getElementById('adminCompany');
        if (!select) return;

        // Limpiar opciones existentes excepto la primera
        while (select.children.length > 1) {
            select.removeChild(select.lastChild);
        }

        // Agregar opciones de empresas activas
        companies.filter(company => company.is_active).forEach(company => {
            const option = document.createElement('option');
            option.value = company.id;
            option.textContent = `${company.name} (${company.rut})`;
            select.appendChild(option);
        });
    },


    async handleTenantSubmit(event) {
        event.preventDefault();
        
        const form = event.target;
        const formData = new FormData(form);
        const data = Object.fromEntries(formData.entries());
        
        // Limpiar errores previos
        this.clearFormErrors('tenantForm');
        
        // Validaciones básicas
        if (!data.name || !data.rut || !data.email || !data.plan) {
            this.showFormError('tenantForm', 'Todos los campos marcados con * son obligatorios');
            return;
        }

        // Validar formato RUT
        if (!this.validateRut(data.rut)) {
            this.showFieldError('tenantRut', 'RUT inválido (formato o dígito verificador incorrecto)');
            return;
        }

        try {
            this.showLoading('tenantForm', true);
            
            const token = this.getAuthToken();
            if (!token) {
                this.showNotification('No hay sesión activa', 'error');
                return;
            }

            const response = await fetch('/api/companies/companies/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${token}`
                },
                body: JSON.stringify(data)
            });

            const result = await response.json();

            if (response.ok) {
                this.showNotification('Tenant creado exitosamente', 'success');
                this.closeTenantModal();
                this.loadTenants(); // Recargar la lista
                form.reset(); // Limpiar formulario
            } else {
                if (response.status === 401) {
                    this.showNotification('Sesión expirada. Por favor, inicia sesión nuevamente.', 'error');
                    setTimeout(() => {
                        window.location.href = '/shop/login/';
                    }, 2000);
                    return;
                }
                // Mostrar errores del servidor
                this.showServerErrors('tenantForm', result);
            }
        } catch (error) {
            console.error('Error:', error);
            this.showNotification('Error al crear el tenant', 'error');
        } finally {
            this.showLoading('tenantForm', false);
        }
    },


    async handleAdminSubmit(event) {
        event.preventDefault();
        
        const form = event.target;
        const formData = new FormData(form);
        const data = Object.fromEntries(formData.entries());
        
        // Limpiar errores previos
        this.clearFormErrors('adminForm');
        
        // Validaciones básicas
        if (!data.username || !data.email || !data.password || !data.first_name || !data.last_name || !data.company) {
            this.showFormError('adminForm', 'Todos los campos marcados con * son obligatorios');
            return;
        }

        // Validar formato RUT si se proporciona
        if (data.rut && !this.validateRut(data.rut)) {
            this.showFieldError('adminRut', 'Formato de RUT inválido (XX.XXX.XXX-X)');
            return;
        }

        try {
            this.showLoading('adminForm', true);
            
            const token = this.getAuthToken();
            if (!token) {
                this.showNotification('No hay sesión activa', 'error');
                return;
            }

            const response = await fetch('/api/accounts/users/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${token}`
                },
                body: JSON.stringify({
                    ...data,
                    role: 'admin_cliente'
                })
            });

            const result = await response.json();

            if (response.ok) {
                this.showNotification('Admin Cliente creado exitosamente', 'success');
                this.closeAdminModal();
                this.loadTenants(); // Recargar para actualizar conteos
                form.reset(); // Limpiar formulario
            } else {
                if (response.status === 401) {
                    this.showNotification('Sesión expirada. Por favor, inicia sesión nuevamente.', 'error');
                    setTimeout(() => {
                        window.location.href = '/shop/login/';
                    }, 2000);
                    return;
                }
                // Mostrar errores del servidor
                this.showServerErrors('adminForm', result);
            }
        } catch (error) {
            console.error('Error:', error);
            this.showNotification('Error al crear el Admin Cliente', 'error');
        } finally {
            this.showLoading('adminForm', false);
        }
    },

    // Funciones de modal
    openTenantModal() {
        document.getElementById('tenantModal').style.display = 'block';
        document.body.style.overflow = 'hidden';
    },

    closeTenantModal() {
        document.getElementById('tenantModal').style.display = 'none';
        document.body.style.overflow = 'auto';
        this.clearFormErrors('tenantForm');
    },

    openAdminModal() {
        document.getElementById('adminModal').style.display = 'block';
        document.body.style.overflow = 'hidden';
    },

    closeAdminModal() {
        document.getElementById('adminModal').style.display = 'none';
        document.body.style.overflow = 'auto';
        this.clearFormErrors('adminForm');
    },

    // Funciones de validación
    validateRut(rut) {
        if (!rut) return false;

        // Limpiar formato
        const rutLimpio = rut.replace(/[.-]/g, '').toUpperCase();
        
        // Separar cuerpo y dígito verificador
        const cuerpo = rutLimpio.slice(0, -1);
        let dv = rutLimpio.slice(-1);

        // Validar formato básico
        if (!/^\d+$/.test(cuerpo)) return false;

        // Calcular dígito verificador
        let suma = 0;
        let multiplo = 2;

        for (let i = cuerpo.length - 1; i >= 0; i--) {
            suma += parseInt(cuerpo.charAt(i), 10) * multiplo;
            if (multiplo < 7) {
                multiplo++;
            } else {
                multiplo = 2;
            }
        }

        const dvEsperado = 11 - (suma % 11);
        
        let dvCalculado;
        if (dvEsperado === 11) {
            dvCalculado = '0';
        } else if (dvEsperado === 10) {
            dvCalculado = 'K';
        } else {
            dvCalculado = dvEsperado.toString();
        }

        return dv === dvCalculado;
    },

    // Funciones de UI
    showNotification(message, type = 'info') {
        // Crear elemento de notificación
        const notification = document.createElement('div');
        notification.className = `notification notification-${type}`;
        notification.innerHTML = `
            <div style="
                position: fixed;
                top: 20px;
                right: 20px;
                padding: 15px 25px;
                border-radius: 8px;
                color: white;
                font-weight: 600;
                z-index: 9999;
                animation: slideInRight 0.3s ease;
                background: ${type === 'success' ? '#28a745' : type === 'error' ? '#dc3545' : '#17a2b8'};
            ">
                <i class="fas fa-${type === 'success' ? 'check-circle' : type === 'error' ? 'exclamation-circle' : 'info-circle'}"></i>
                ${message}
            </div>
        `;

        document.body.appendChild(notification);

        // Remover después de 3 segundos
        setTimeout(() => {
            notification.style.animation = 'slideOutRight 0.3s ease';
            setTimeout(() => {
                document.body.removeChild(notification);
            }, 300);
        }, 3000);
    },

    showFormError(formId, message) {
        const form = document.getElementById(formId);
        const errorDiv = document.createElement('div');
        errorDiv.className = 'error-message';
        errorDiv.style.textAlign = 'center';
        errorDiv.style.marginTop = '15px';
        errorDiv.innerHTML = `<i class="fas fa-exclamation-triangle"></i> ${message}`;
        
        form.appendChild(errorDiv);
        
        // Remover después de 5 segundos
        setTimeout(() => {
            if (errorDiv.parentNode) {
                errorDiv.parentNode.removeChild(errorDiv);
            }
        }, 5000);
    },

    showFieldError(fieldId, message) {
        const field = document.getElementById(fieldId);
        const errorDiv = document.getElementById(fieldId + 'Error');
        if (errorDiv) {
            errorDiv.textContent = message;
            errorDiv.style.display = 'block';
        }
    },

    showServerErrors(formId, errors) {
        Object.keys(errors).forEach(field => {
            const fieldId = formId.replace('Form', '') + field.charAt(0).toUpperCase() + field.slice(1);
            const errorMessage = Array.isArray(errors[field]) ? errors[field][0] : errors[field];
            this.showFieldError(fieldId, errorMessage);
        });
    },


    clearFormErrors(formId) {
        const form = document.getElementById(formId);
        const errorElements = form.querySelectorAll('.error-message');
        errorElements.forEach(el => {
            if (el.id && el.id.endsWith('Error')) {
                el.style.display = 'none';
            } else {
                el.remove();
            }
        });
    },

    showLoading(formId, show) {
        const form = document.getElementById(formId);
        const submitBtn = form.querySelector('button[type="submit"]');
        
        if (show) {
            form.classList.add('loading');
            submitBtn.disabled = true;
            const originalContent = submitBtn.innerHTML;
            submitBtn.dataset.originalContent = originalContent;
            submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Procesando...';
        } else {
            form.classList.remove('loading');
            submitBtn.disabled = false;
            submitBtn.innerHTML = submitBtn.dataset.originalContent;
        }
    },




    // Funciones de autenticación
    getAuthToken() {
        return localStorage.getItem('access_token');
    },

    getUserData() {
        const userData = localStorage.getItem('user_data');
        return userData ? JSON.parse(userData) : null;
    },


    isLoggedIn() {
        return !!this.getAuthToken();
    },

    isAuthenticated() {
        const token = this.getAuthToken();
        const userData = this.getUserData();
        return token && userData && (userData.role === 'super_admin');
    },

    logout() {
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
        localStorage.removeItem('user_data');
        window.location.href = '/shop/login/';
    },

    getCsrfToken() {
        // Para JWT no necesitamos CSRF token
        return '';
    }
};



// Funciones globales para los modales (llamadas desde HTML)
// VERSIÓN SIMPLIFICADA Y ROBUSTA
window.openTenantModal = function() {
    console.log('Abriendo modal tenant...');
    const modal = document.getElementById('tenantModal');
    if (modal) {
        modal.style.display = 'block';
        document.body.style.overflow = 'hidden';
        console.log('✓ Modal tenant abierto');
    } else {
        console.error('❌ Modal tenant no encontrado');
        alert('Error: Modal no encontrado');
    }
};

window.closeTenantModal = function() {
    console.log('Cerrando modal tenant...');
    const modal = document.getElementById('tenantModal');
    if (modal) {
        modal.style.display = 'none';
        document.body.style.overflow = 'auto';
        console.log('✓ Modal tenant cerrado');
    }
};

window.openAdminModal = function() {
    console.log('Abriendo modal admin...');
    const modal = document.getElementById('adminModal');
    if (modal) {
        modal.style.display = 'block';
        document.body.style.overflow = 'hidden';
        console.log('✓ Modal admin abierto');
    } else {
        console.error('❌ Modal admin no encontrado');
        alert('Error: Modal no encontrado');
    }
};

window.closeAdminModal = function() {
    console.log('Cerrando modal admin...');
    const modal = document.getElementById('adminModal');
    if (modal) {
        modal.style.display = 'none';
        document.body.style.overflow = 'auto';
        console.log('✓ Modal admin cerrado');
    }
};

// Agregar estilos de animación CSS dinámicamente
if (!document.getElementById('notification-styles')) {
    const style = document.createElement('style');
    style.id = 'notification-styles';
    style.textContent = `
        @keyframes slideInRight {
            from {
                transform: translateX(100%);
                opacity: 0;
            }
            to {
                transform: translateX(0);
                opacity: 1;
            }
        }
        
        @keyframes slideOutRight {
            from {
                transform: translateX(0);
                opacity: 1;
            }
            to {
                transform: translateX(100%);
                opacity: 0;
            }
        }
    `;
    document.head.appendChild(style);
}
