// Authentication JavaScript

const AuthPage = {
    init() {
        this.setupEventListeners();
    },

    setupEventListeners() {
        const togglePasswordBtn = document.getElementById('toggle-password');
        if (togglePasswordBtn) {
            togglePasswordBtn.addEventListener('click', this.togglePasswordVisibility);
        }

        const testAccountBtns = document.querySelectorAll('.test-account');
        testAccountBtns.forEach(btn => {
            btn.addEventListener('click', (e) => {
                const username = e.target.dataset.username;
                const password = e.target.dataset.password;
                this.fillTestCredentials(username, password);
            });
        });

        const loginForm = document.getElementById('login-form');
        if (loginForm) {
            loginForm.addEventListener('submit', this.handleLogin);
        }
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

    fillTestCredentials(username, password) {
        const usernameInput = document.getElementById('username');
        const passwordInput = document.getElementById('password');
        
        if (usernameInput && passwordInput) {
            usernameInput.value = username;
            passwordInput.value = password;
            App.showNotification(`Credenciales llenadas para ${username}`, 'info');
        }
    },


    async handleLogin(event) {
        event.preventDefault();
        
        const form = event.target;
        const submitBtn = form.querySelector('button[type="submit"]');
        
        const username = document.getElementById('username').value;
        const password = document.getElementById('password').value;
        
        if (!username || !password) {
            App.showNotification('Por favor ingresa usuario y contraseña', 'warning');
            return;
        }
        
        try {
            const originalText = submitBtn.innerHTML;
            submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Iniciando sesión...';
            submitBtn.disabled = true;
            
            // Hacer llamada real al backend
            const response = await fetch('/api/accounts/login/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    username: username,
                    password: password
                })
            });
            
            const data = await response.json();
            
            if (response.ok) {
                // Guardar tokens en localStorage
                localStorage.setItem('access_token', data.access);
                localStorage.setItem('refresh_token', data.refresh);
                localStorage.setItem('user_data', JSON.stringify(data.user));
                
                App.showNotification('¡Inicio de sesión exitoso!', 'success');
                
                setTimeout(() => {
                    window.location.href = "{% url 'shop_templates:home' %}";
                }, 1000);
            } else {
                throw new Error(data.detail || 'Error de autenticación');
            }
            
        } catch (error) {
            console.error('Login error:', error);
            App.showNotification(error.message || 'Error al iniciar sesión', 'danger');
        } finally {
            submitBtn.innerHTML = originalText;
            submitBtn.disabled = false;
        }
    }
};

document.addEventListener('DOMContentLoaded', function() {
    AuthPage.init();
});

