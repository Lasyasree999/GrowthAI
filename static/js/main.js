/**
 * GrowthPilot AI — Core JavaScript
 * =================================
 * Sidebar, Toast, API call helpers, drag-and-drop, UI animations.
 */

document.addEventListener('DOMContentLoaded', () => {
    // ── Active Navigation Highlighting ──
    highlightActiveNav();

    // ── Sidebar Toggle ──
    initSidebar();

    // ── Dark Mode Toggle ──
    initDarkMode();

    // ── Search Navigation Filter ──
    initNavSearch();

    // ── Auto Dismiss Alerts ──
    initAutoDismissAlerts();

    // ── Initialize Counters ──
    initCounters();

    // ── Responsive Auto-Collapse ──
    handleResponsiveSidebar();
    window.addEventListener('resize', handleResponsiveSidebar);
});

/* ── Active Nav Highlight ────────────────────────────────────────── */
function highlightActiveNav() {
    const currentPath = window.location.pathname;
    const navLinks = document.querySelectorAll('.sidebar-nav .nav-link');
    navLinks.forEach(link => {
        const href = link.getAttribute('href');
        if (href && (currentPath === href || (href !== '/' && currentPath.startsWith(href)))) {
            link.classList.add('active');
            // Expand parent collapse if nested
            const collapseParent = link.closest('.collapse');
            if (collapseParent) {
                collapseParent.classList.add('show');
                const toggleBtn = document.querySelector(`[data-bs-target="#${collapseParent.id}"]`);
                if (toggleBtn) toggleBtn.setAttribute('aria-expanded', 'true');
            }
        }
    });
}

/* ── Sidebar Expansion/Collapse ──────────────────────────────────── */
function initSidebar() {
    const toggleBtn = document.getElementById('sidebarToggle');
    const sidebar = document.getElementById('sidebar');
    const mainContent = document.getElementById('mainContent');

    if (toggleBtn && sidebar) {
        toggleBtn.addEventListener('click', () => {
            sidebar.classList.toggle('collapsed');
            if (mainContent) mainContent.classList.toggle('expanded');
        });
    }
}

function handleResponsiveSidebar() {
    const sidebar = document.getElementById('sidebar');
    const mainContent = document.getElementById('mainContent');
    if (!sidebar) return;

    if (window.innerWidth < 992) {
        sidebar.classList.add('collapsed');
        if (mainContent) mainContent.classList.add('expanded');
    } else {
        sidebar.classList.remove('collapsed');
        if (mainContent) mainContent.classList.remove('expanded');
    }
}

/* ── Dark Mode Logic ──────────────────────────────────────────────── */
function initDarkMode() {
    const toggleBtn = document.getElementById('darkModeToggle');
    if (!toggleBtn) return;

    const currentTheme = localStorage.getItem('theme') || 'dark';
    document.documentElement.setAttribute('data-theme', currentTheme);
    updateDarkModeIcon(currentTheme);

    toggleBtn.addEventListener('click', () => {
        const activeTheme = document.documentElement.getAttribute('data-theme');
        const newTheme = activeTheme === 'dark' ? 'light' : 'dark';
        document.documentElement.setAttribute('data-theme', newTheme);
        localStorage.setItem('theme', newTheme);
        updateDarkModeIcon(newTheme);
        showToast(`Switched to ${newTheme} mode`, 'info');
    });
}

function updateDarkModeIcon(theme) {
    const icon = document.querySelector('#darkModeToggle i');
    if (!icon) return;
    if (theme === 'dark') {
        icon.className = 'bi bi-sun-fill text-warning';
    } else {
        icon.className = 'bi bi-moon-fill text-primary';
    }
}

/* ── Navigation Search ───────────────────────────────────────────── */
function initNavSearch() {
    const searchInput = document.getElementById('navSearchInput');
    if (!searchInput) return;

    searchInput.addEventListener('input', (e) => {
        const query = e.target.value.toLowerCase().trim();
        const navItems = document.querySelectorAll('.sidebar-nav .nav-item');

        navItems.forEach(item => {
            const link = item.querySelector('.nav-link');
            if (!link) return;
            const text = link.textContent.toLowerCase();
            if (text.includes(query) || link.closest('.sidebar-header')) {
                item.style.display = 'block';
            } else {
                item.style.display = 'none';
            }
        });
    });
}

/* ── Counter Animations ──────────────────────────────────────────── */
function initCounters() {
    const counters = document.querySelectorAll('.animate-counter');
    counters.forEach(counter => {
        const target = parseFloat(counter.getAttribute('data-target') || '0');
        const duration = 1000; // 1 second
        const startTime = performance.now();
        const isFloat = counter.getAttribute('data-float') === 'true';

        function updateCounter(currentTime) {
            const elapsed = currentTime - startTime;
            const progress = Math.min(elapsed / duration, 1);
            // Ease out quad
            const easeProgress = progress * (2 - progress);
            const value = easeProgress * target;

            if (isFloat) {
                counter.textContent = value.toFixed(1);
            } else {
                counter.textContent = Math.floor(value).toLocaleString();
            }

            if (progress < 1) {
                requestAnimationFrame(updateCounter);
            } else {
                if (isFloat) {
                    counter.textContent = target.toFixed(1);
                } else {
                    counter.textContent = target.toLocaleString();
                }
            }
        }
        requestAnimationFrame(updateCounter);
    });
}

/* ── Auto Dismiss Alerts ─────────────────────────────────────────── */
function initAutoDismissAlerts() {
    const alerts = document.querySelectorAll('.alert-dismissible');
    alerts.forEach(alert => {
        setTimeout(() => {
            const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
            if (bsAlert) bsAlert.close();
        }, 5000);
    });
}

/* ── Toast Notifications ────────────────────────────────────────── */
function showToast(message, type = 'info') {
    let container = document.getElementById('toastContainer');
    if (!container) {
        container = document.createElement('div');
        container.id = 'toastContainer';
        container.className = 'toast-container position-fixed top-0 end-0 p-3';
        container.style.zIndex = '9999';
        document.body.appendChild(container);
    }

    const toast = document.createElement('div');
    toast.className = `toast align-items-center text-bg-${type} border-0 show`;
    toast.setAttribute('role', 'alert');
    toast.setAttribute('aria-live', 'assertive');
    toast.setAttribute('aria-atomic', 'true');

    toast.innerHTML = `
        <div class="d-flex">
            <div class="toast-body d-flex align-items-center">
                <i class="${getToastIcon(type)} me-2 fs-5"></i>
                <span>${message}</span>
            </div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button>
        </div>
    `;

    container.appendChild(toast);
    const bsToast = new bootstrap.Toast(toast, { delay: 4000 });
    bsToast.show();

    toast.addEventListener('hidden.bs.toast', () => {
        toast.remove();
    });
}

function getToastIcon(type) {
    switch (type) {
        case 'success': return 'bi bi-check-circle-fill';
        case 'danger': return 'bi bi-exclamation-triangle-fill';
        case 'warning': return 'bi bi-exclamation-circle-fill';
        case 'info':
        default:
            return 'bi bi-info-circle-fill';
    }
}

/* ── Generic AJAX API Call Helper ────────────────────────────────── */
async function apiCall(url, method = 'GET', data = null, showLoader = true) {
    if (showLoader) showLoadingOverlay(true);

    const options = {
        method: method,
        headers: {
            'Accept': 'application/json',
        }
    };

    if (data) {
        if (data instanceof FormData) {
            options.body = data;
        } else {
            options.headers['Content-Type'] = 'application/json';
            options.body = JSON.stringify(data);
        }
    }

    try {
        const response = await fetch(url, options);
        const result = await response.json();
        if (showLoader) showLoadingOverlay(false);
        return { ok: response.ok, status: response.status, data: result };
    } catch (error) {
        if (showLoader) showLoadingOverlay(false);
        console.error('API Call Error:', error);
        return { ok: false, status: 500, error: error.message };
    }
}

/* ── Loading Overlay Controller ─────────────────────────────────── */
function showLoadingOverlay(show = true) {
    let overlay = document.getElementById('appLoadingOverlay');
    if (!overlay && show) {
        overlay = document.createElement('div');
        overlay.id = 'appLoadingOverlay';
        overlay.style.cssText = 'position:fixed;top:0;left:0;width:100%;height:100%;background:rgba(10,22,40,0.85);backdrop-filter:blur(5px);z-index:99999;display:flex;flex-direction:column;align-items:center;justify-content:center;color:#fff;transition:opacity 0.3s ease;';
        overlay.innerHTML = `
            <div class="spinner-border text-primary mb-3" style="width: 3rem; height: 3rem;" role="status"></div>
            <h5 class="fw-semibold text-light">GrowthPilot AI is processing...</h5>
            <p class="text-secondary small">Please wait a moment</p>
        `;
        document.body.appendChild(overlay);
    }

    if (overlay) {
        if (show) {
            overlay.style.display = 'flex';
            overlay.style.opacity = '1';
        } else {
            overlay.style.opacity = '0';
            setTimeout(() => { overlay.style.display = 'none'; }, 300);
        }
    }
}

/* ── Drag & Drop File Helper ─────────────────────────────────────── */
function initDragAndDrop(areaId, inputId, callback) {
    const area = document.getElementById(areaId);
    const input = document.getElementById(inputId);
    if (!area || !input) return;

    ['dragenter', 'dragover'].forEach(eventName => {
        area.addEventListener(eventName, (e) => {
            e.preventDefault();
            area.classList.add('drag-active');
        }, false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
        area.addEventListener(eventName, (e) => {
            e.preventDefault();
            area.classList.remove('drag-active');
        }, false);
    });

    area.addEventListener('drop', (e) => {
        const dt = e.dataTransfer;
        const files = dt.files;
        if (files.length) {
            input.files = files;
            if (callback) callback(files[0]);
        }
    });

    if (area.tagName.toLowerCase() !== 'label') {
        input.addEventListener('click', (e) => {
            e.stopPropagation();
        });

        area.addEventListener('click', (e) => {
            if (e.target !== input) {
                input.click();
            }
        });
    }

    input.addEventListener('change', (e) => {
        if (input.files.length) {
            if (callback) callback(input.files[0]);
        }
    });
}

/* ── Copy to Clipboard ───────────────────────────────────────────── */
function copyToClipboard(text, message = 'Copied to clipboard!') {
    navigator.clipboard.writeText(text).then(() => {
        showToast(message, 'success');
    }).catch(err => {
        showToast('Failed to copy text', 'danger');
    });
}
