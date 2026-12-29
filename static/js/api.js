/**
 * Work Bank API Client (DRF + Simple JWT + Session CSRF fallback)
 * Preserves existing UI/UX while providing instant AJAX mutations,
 * automatic JWT refresh-on-401, toast notifications, and loading states.
 */
(function (window) {
    'use strict';

    const ACCESS_KEY = 'workbank_access_token';
    const REFRESH_KEY = 'workbank_refresh_token';
    const API_BASE = '/api';

    function getCookie(name) {
        const match = document.cookie.match(new RegExp('(^|;\\s*)' + name + '=([^;]+)'));
        return match ? decodeURIComponent(match[2]) : null;
    }

    function getTokens() {
        return {
            access: sessionStorage.getItem(ACCESS_KEY) || localStorage.getItem(ACCESS_KEY),
            refresh: sessionStorage.getItem(REFRESH_KEY) || localStorage.getItem(REFRESH_KEY),
        };
    }

    function setTokens(tokens) {
        if (!tokens) return;
        if (tokens.access) localStorage.setItem(ACCESS_KEY, tokens.access);
        if (tokens.refresh) localStorage.setItem(REFRESH_KEY, tokens.refresh);
    }

    function clearTokens() {
        sessionStorage.removeItem(ACCESS_KEY);
        sessionStorage.removeItem(REFRESH_KEY);
        localStorage.removeItem(ACCESS_KEY);
        localStorage.removeItem(REFRESH_KEY);
    }

    function showToast(message, type) {
        const colors = {
            success: 'bg-secondary-container text-on-secondary-container',
            error: 'bg-error-container text-on-error-container',
            warning: 'bg-tertiary-fixed text-on-tertiary-fixed-variant',
            info: 'bg-surface-container-high text-primary',
        };
        const icons = {
            success: 'check_circle',
            error: 'error',
            warning: 'warning',
            info: 'info',
        };
        const kind = colors[type] ? type : 'info';

        let container = document.getElementById('wb-toast-container');
        if (!container) {
            container = document.createElement('div');
            container.id = 'wb-toast-container';
            container.className = 'fixed bottom-6 right-6 z-50 flex flex-col gap-2 max-w-sm';
            document.body.appendChild(container);
        }

        const toast = document.createElement('div');
        toast.className = `flex items-center gap-2.5 px-5 py-3.5 rounded-xl ambient-shadow text-sm font-medium transition-all duration-300 ${colors[kind]}`;
        const icon = document.createElement('span');
        icon.className = 'material-symbols-outlined text-[20px] fill-icon';
        icon.textContent = icons[kind];
        const text = document.createElement('span');
        text.textContent = message;
        toast.appendChild(icon);
        toast.appendChild(text);
        container.appendChild(toast);

        setTimeout(() => {
            toast.style.opacity = '0';
            setTimeout(() => toast.remove(), 300);
        }, 3200);
    }

    async function refreshAccessToken() {
        const { refresh } = getTokens();
        if (!refresh) return false;
        try {
            const res = await fetch(`${API_BASE}/auth/token/refresh/`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ refresh }),
            });
            if (!res.ok) {
                clearTokens();
                return false;
            }
            const data = await res.json();
            setTokens(data);
            return true;
        } catch {
            return false;
        }
    }

    async function request(path, options, _retried) {
        const opts = Object.assign({ method: 'GET', headers: {} }, options || {});
        const headers = Object.assign({ Accept: 'application/json' }, opts.headers);
        const { access } = getTokens();

        if (access && !headers.Authorization) {
            headers.Authorization = `Bearer ${access}`;
        }
        if (opts.method !== 'GET' && opts.method !== 'HEAD') {
            const csrf = getCookie('csrftoken');
            if (csrf && !headers['X-CSRFToken']) {
                headers['X-CSRFToken'] = csrf;
            }
        }
        if (opts.body && typeof opts.body === 'object' && !(opts.body instanceof FormData)) {
            headers['Content-Type'] = 'application/json';
            opts.body = JSON.stringify(opts.body);
        }

        const res = await fetch(`${API_BASE}${path}`, {
            method: opts.method,
            headers,
            body: opts.body,
            credentials: 'same-origin',
        });

        if (res.status === 401 && !_retried && getTokens().refresh) {
            const refreshed = await refreshAccessToken();
            if (refreshed) {
                return request(path, options, true);
            }
        }

        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
            const msg = data.error || data.detail || `Request failed (${res.status})`;
            const err = new Error(msg);
            err.status = res.status;
            err.data = data;
            throw err;
        }
        return data;
    }

    window.WorkBankAPI = {
        getTokens,
        setTokens,
        clearTokens,
        showToast,
        request,
        auth: {
            login: async (email, password) => {
                const data = await request('/auth/login/', { method: 'POST', body: { email, password } });
                setTokens(data.tokens);
                return data;
            },
            register: async (payload) => {
                const data = await request('/auth/register/', { method: 'POST', body: payload });
                setTokens(data.tokens);
                return data;
            },
            logout: async () => {
                const { refresh } = getTokens();
                try {
                    if (refresh) {
                        await request('/auth/logout/', { method: 'POST', body: { refresh } });
                    }
                } finally {
                    clearTokens();
                }
            },
            me: () => request('/auth/me/'),
        },
        jobs: {
            list: (queryString) => request(`/jobs/${queryString ? '?' + queryString : ''}`),
            get: (id) => request(`/jobs/${id}/`),
            create: (payload) => request('/jobs/', { method: 'POST', body: payload }),
            update: (id, payload) => request(`/jobs/${id}/`, { method: 'PATCH', body: payload }),
            remove: (id) => request(`/jobs/${id}/`, { method: 'DELETE' }),
            toggleSave: (id) => request(`/jobs/${id}/save/`, { method: 'POST' }),
        },
        applications: {
            list: () => request('/applications/'),
            apply: (payload) => request('/applications/', { method: 'POST', body: payload }),
            updateStatus: (id, status) => request(`/applications/${id}/`, { method: 'PATCH', body: { status } }),
        },
        earnings: (period) => request(`/earnings/?period=${encodeURIComponent(period || '30d')}`),
        profiles: {
            get: (userId) => request(`/profiles/${userId}/`),
            update: (userId, payload) => request(`/profiles/${userId}/`, { method: 'PATCH', body: payload }),
        },
        reviews: {
            list: (revieweeId) => request(`/reviews/?reviewee=${revieweeId}`),
            create: (payload) => request('/reviews/', { method: 'POST', body: payload }),
        },
        messages: {
            threads: () => request('/messages/threads/'),
            list: (partnerId) => request(`/messages/?with=${partnerId}`),
            send: (payload) => request('/messages/', { method: 'POST', body: payload }),
        },
    };

    // Progressive enhancement: intercept bookmark toggle forms cleanly via REST API
    document.addEventListener('DOMContentLoaded', () => {
        document.querySelectorAll('form[data-api-save-job]').forEach((form) => {
            form.addEventListener('submit', async (e) => {
                e.preventDefault();
                const jobId = form.dataset.apiSaveJob;
                const btn = form.querySelector('button[type="submit"]');
                const icon = form.querySelector('.material-symbols-outlined');
                if (btn) btn.disabled = true;
                try {
                    const data = await window.WorkBankAPI.jobs.toggleSave(jobId);
                    if (icon) {
                        icon.textContent = data.saved ? 'bookmark' : 'bookmark_border';
                        icon.classList.toggle('fill-icon', data.saved);
                        icon.classList.toggle('text-secondary', data.saved);
                        icon.classList.toggle('text-secondary-fixed', data.saved && form.dataset.onDark === '1');
                    }
                    showToast(data.message, 'success');
                } catch (err) {
                    showToast(err.message || 'Could not update bookmark.', 'error');
                } finally {
                    if (btn) btn.disabled = false;
                }
            });
        });

        // Clear JWT tokens cleanly when clicking Logout
        document.querySelectorAll('form[data-api-logout]').forEach((form) => {
            form.addEventListener('submit', () => {
                clearTokens();
            });
        });
    });
})(window);
