// Register Page JavaScript

const RegisterPage = {
    init() {
        this.setupEventListeners();
    },

    setupEventListeners() {
        const togglePasswordBtn = document.getElementById('toggle-password');
        if (togglePasswordBtn) {
            togglePasswordBtn.addEventListener('click', this.togglePasswordVisibility);
        }

        const registerForm = document.getElementById('register-form');
        if (registerForm) {
            registerForm.addEventListener('submit', this.handleRegister);
        }

        this.setupRealTimeValidation();
    },

    togglePasswordVisibility() {
        const passwordInput = document.getElementById('password');
        const toggleBtn = document.getElementById('toggle-password');
        const icon = toggleBtn.querySelector('i');
        
        if (passwordInput.type === 'password') {
            passwordInput.type = 'text';
            icon.classList.remove('fa-eye');
            icon.classList.add('fa-eye-slash');
        } else {
            passwordInput.type = 'password';
            icon.classList.remove('fa-eye-slash');
            icon.classList.add('fa-eye');
        }
    },

    setupRealTimeValidation() {
        const rutInput = document.getElementById('rut');
        if (rutInput) {
            rutInput.addEventListener('input', this.formatRut);
        }

        const phoneInput = document.getElementById('phone');
        if (phoneInput) {
            phoneInput.addEventListener('input', this.formatPhone);
        }
    },

    formatRut(event) {
        let value = event.target.value.replace(/[^\dkK]/g, '');
        if (value.length > 1) {
            value = value.slice(0, -1) + '-' + value.slice(-1);
        }
        event.target.value = value;
    },

    formatPhone(event) {
        let value = event.target.value.replace(/\D/g, '');
        if (value.startsWith('569')) {
            value = '+' + value;
        } else if (value.startsWith('9')) {
            value = '+56' + value;
        }
        event.target.value = value;
    },

    async handleRegister(event) {
        event.preventDefault();
        
        const form = event.target;
        const submitBtn = form.querySelector('button[type="submit"]');
        
        const firstName = document.getElementById('first_name').value;
        const lastName = document.getElementById('last_name').value;
        const email = document.getElementById('email').value;
        const username = document.getElementById('username').value;
        const rut = document.getElementById('rut').value;
        const phone = document.getElementById('phone').value;
        const password = document.getElementById('password').value;
        const acceptTerms = document.getElementById('accept-terms').checked;
        
        if (!firstName || !lastName || !email || !username || !rut || !phone || !password) {
            App.showNotification('Por favor completa todos los campos requeridos', 'warning');
            return;
        }
        
        if (!acceptTerms) {
            App.showNotification('Debes aceptar los términos y condiciones', 'warning');
            return;
        }
        
        try {
            const originalText = submitBtn.innerHTML;
            submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Creando cuenta...';
            submitBtn.disabled = true;
            
            setTimeout(() => {
                App.showNotification('¡Cuenta creada exitosamente!', 'success');
                setTimeout(() => {
                    window.location.href = "{% url 'shop_templates:login' %}";
                }, 2000);
            }, 2000);
            
        } catch (error) {
            console.error('Registration error:', error);
            App.showNotification('Error al crear la cuenta', 'danger');
        } finally {
            submitBtn.innerHTML = originalText;
            submitBtn.disabled = false;
        }
    }
};

document.addEventListener('DOMContentLoaded', function() {
    RegisterPage.init();
});

