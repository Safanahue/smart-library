document.addEventListener('DOMContentLoaded', function() {
    // Initialize theme toggle
    initializeThemeToggle();
    
    // Initialize bookmark buttons
    initializeBookmarkButtons();
    
    // Initialize search autocomplete (if not already initialized in page-specific script)
    const searchInput = document.getElementById('dashboardSearch');
    const suggestionsBox = document.getElementById('searchSuggestions');

    if (searchInput && suggestionsBox && !searchInput.dataset.initialized) {
        searchInput.dataset.initialized = 'true';
        let debounceTimeout = null;

        searchInput.addEventListener('input', function() {
            const query = this.value.trim();
            if (debounceTimeout) clearTimeout(debounceTimeout);

            if (query.length === 0) {
                suggestionsBox.innerHTML = '';
                suggestionsBox.style.display = 'none';
                return;
            }

            // Show loading indicator
            suggestionsBox.innerHTML = '<div class="list-group-item"><i class="bi bi-hourglass-split me-2"></i>Searching...</div>';
            suggestionsBox.style.display = 'block';

            debounceTimeout = setTimeout(() => {
                fetch(`/api/search?q=${encodeURIComponent(query)}`)
                    .then(response => {
                        if (!response.ok) throw new Error('Search failed');
                        return response.json();
                    })
                    .then(data => {
                        suggestionsBox.innerHTML = '';
                        if (data.length === 0) {
                            suggestionsBox.innerHTML = '<div class="list-group-item text-muted"><i class="bi bi-search me-2"></i>No results found</div>';
                            suggestionsBox.style.display = 'block';
                            return;
                        }
                        data.forEach(item => {
                            const suggestion = document.createElement('a');
                            suggestion.href = `/books/${item.id}`;
                            suggestion.className = 'list-group-item list-group-item-action d-flex justify-content-between align-items-center';
                            
                            const textContent = document.createElement('div');
                            textContent.innerHTML = `<strong>${item.title}</strong><br><small class="text-muted">${item.author}</small>`;
                            
                            const scoreBadge = document.createElement('span');
                            scoreBadge.className = 'badge bg-primary rounded-pill';
                            scoreBadge.textContent = `${Math.round(item.score * 100)}% match`;
                            
                            suggestion.appendChild(textContent);
                            suggestion.appendChild(scoreBadge);
                            suggestionsBox.appendChild(suggestion);
                        });
                        suggestionsBox.style.display = 'block';
                    })
                    .catch(error => {
                        console.error('Search error:', error);
                        suggestionsBox.innerHTML = '<div class="list-group-item text-danger"><i class="bi bi-exclamation-triangle me-2"></i>Search error. Please try again.</div>';
                    });
            }, 300);
        });

        document.addEventListener('click', function(e) {
            if (!suggestionsBox.contains(e.target) && e.target !== searchInput) {
                suggestionsBox.style.display = 'none';
            }
        });

        // Focus on search input when pressing '/'
        document.addEventListener('keydown', function(e) {
            if (e.key === '/' && document.activeElement !== searchInput && document.activeElement.tagName !== 'INPUT') {
                e.preventDefault();
                searchInput.focus();
            }
        });
    }
});

// Initialize theme toggle functionality
function initializeThemeToggle() {
    const themeToggle = document.getElementById('themeToggle');
    if (!themeToggle) return;

    // Check if we're on a dashboard page (authenticated user pages)
    const isDashboardPage = isDashboard();
    
    if (isDashboardPage) {
        // Load saved theme from localStorage or default to light for dashboard
        const savedTheme = localStorage.getItem('dashboardTheme') || 'light';
        applyDashboardTheme(savedTheme);

        // Add click event listener for dashboard theme toggle
        themeToggle.addEventListener('click', function() {
            const currentTheme = document.body.getAttribute('data-theme') || 'light';
            const newTheme = currentTheme === 'dark' ? 'light' : 'dark';

            applyDashboardTheme(newTheme);
            localStorage.setItem('dashboardTheme', newTheme);
        });
    } else {
        // For public pages (home, login, register), always use Ocean Blue theme
        applyOceanBlueTheme();
        // Hide the toggle button on public pages
        themeToggle.style.display = 'none';
    }
}

// Check if current page is a dashboard page
function isDashboard() {
    // Check if user is authenticated by looking for dashboard elements
    const sidebar = document.querySelector('.sidebar');
    const dashboardContent = document.querySelector('main.col-md-9, main.col-lg-9');
    const adminPanel = document.querySelector('.admin-panel');
    
    return !!(sidebar || dashboardContent || adminPanel);
}

// Apply theme for dashboard pages (supports light/dark toggle)
function applyDashboardTheme(theme) {
    const themeToggle = document.getElementById('themeToggle');
    
    // Remove ocean blue theme classes if they exist
    document.body.classList.remove('ocean-blue-theme');

    if (theme === 'dark') {
        document.body.setAttribute('data-theme', 'dark');
        if (themeToggle) {
            themeToggle.innerHTML = '<i class="bi bi-sun"></i>';
            themeToggle.title = 'Switch to Light Mode';
        }
    } else {
        document.body.setAttribute('data-theme', 'light');
        if (themeToggle) {
            themeToggle.innerHTML = '<i class="bi bi-moon"></i>';
            themeToggle.title = 'Switch to Dark Mode';
        }
    }
}

// Apply Ocean Blue theme for public pages (home, login, register)
function applyOceanBlueTheme() {
    document.body.setAttribute('data-theme', 'ocean-blue');
    document.body.classList.add('ocean-blue-theme');
}

// Initialize bookmark functionality
function initializeBookmarkButtons() {
    const bookmarkButtons = document.querySelectorAll('.bookmark-btn');

    bookmarkButtons.forEach(button => {
        button.addEventListener('click', function(e) {
            e.preventDefault();
            e.stopPropagation();

            const bookId = this.dataset.bookId;
            toggleBookmark(bookId, this);
        });
    });
}

// Toggle bookmark status
function toggleBookmark(bookId, button) {
    fetch(`/api/user/bookmark/${bookId}`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.bookmarked) {
            button.innerHTML = '<i class="bi bi-bookmark-fill"></i>';
            button.classList.remove('btn-outline-primary');
            button.classList.add('btn-primary');
        } else {
            button.innerHTML = '<i class="bi bi-bookmark"></i>';
            button.classList.remove('btn-primary');
            button.classList.add('btn-outline-primary');
        }
    })
    .catch(error => {
        console.error('Bookmark error:', error);
        alert('Failed to update bookmark. Please try again.');
    });
}

// Upload form submission for admin manage_books.html - removed to avoid duplicate submission

// Extra UI behaviors and live features

document.addEventListener('DOMContentLoaded', function() {
    // Category filter navigation on books page
    const categorySelect = document.getElementById('categorySelect');
    if (categorySelect) {
        categorySelect.addEventListener('change', function() {
            const target = this.value;
            if (target) window.location.href = target;
        });
    }

    // AJAX review submission on book detail page
    const reviewForm = document.getElementById('reviewForm');
    if (reviewForm) {
        reviewForm.addEventListener('submit', function(e) {
            e.preventDefault();
            const bookId = reviewForm.getAttribute('data-book-id');
            const formData = new FormData(reviewForm);
            fetch(`/api/books/${bookId}/review`, {
                method: 'POST',
                body: formData
            })
            .then(res => res.json())
            .then(data => {
                if (data.error) throw new Error(data.error);
                // Update average rating badge if present
                const avgBadge = document.querySelector('.card-header .badge.bg-primary');
                if (avgBadge && data.average_rating != null) {
                    avgBadge.textContent = `Average: ${data.average_rating}`;
                }
                showToastGlobal('Review saved successfully', 'success');
            })
            .catch(err => {
                console.error('Review error:', err);
                showToastGlobal(err.message || 'Failed to submit review', 'danger');
            });
        });
    }

    // Socket.IO live notifications (new books, announcements)
    if (typeof io !== 'undefined') {
        try {
            const socket = io();
            socket.on('announcement', payload => {
                const title = payload.title || 'Announcement';
                const msg = payload.message || '';
                showToastGlobal(`${title}: ${msg}`, 'info');
            });
            socket.on('new_book', payload => {
                const title = payload.title || 'New Book';
                const cat = payload.category ? ` • ${payload.category}` : '';
                showToastGlobal(`New book uploaded: ${title}${cat}`, 'success');
            });
        } catch (e) {
            console.warn('Socket initialization failed:', e);
        }
    }
});

// Fallback: ensure Bootstrap modals open even if data API fails
// Opens the target modal programmatically when a trigger with data attributes is clicked
document.addEventListener('click', function(e) {
    const trigger = e.target.closest('[data-bs-toggle="modal"][data-bs-target]');
    if (!trigger) return;
    const targetSel = trigger.getAttribute('data-bs-target');
    if (!targetSel) return;
    const modalEl = document.querySelector(targetSel);
    if (!modalEl) return;
    if (typeof bootstrap !== 'undefined' && bootstrap.Modal) {
        let modal = bootstrap.Modal.getInstance(modalEl);
        if (!modal) modal = new bootstrap.Modal(modalEl);
        try {
            modal.show();
            e.preventDefault();
        } catch (err) {
            console.warn('Programmatic modal show failed:', err);
        }
    }
});

// Specific handler for upload modal button
document.addEventListener('DOMContentLoaded', function() {
    const uploadBtn = document.querySelector('[data-bs-target="#uploadModal"]');
    if (uploadBtn) {
        uploadBtn.addEventListener('click', function(e) {
            e.preventDefault();
            const modalEl = document.getElementById('uploadModal');
            if (modalEl && typeof bootstrap !== 'undefined' && bootstrap.Modal) {
                const modal = bootstrap.Modal.getInstance(modalEl) || new bootstrap.Modal(modalEl);
                modal.show();
            }
        });
    }
});

function showToastGlobal(message, type = 'info') {
    const container = document.getElementById('toastContainer');
    if (!container) {
        // Fallback if container missing
        alert(message);
        return;
    }
    const variant = (type === 'danger') ? 'danger' : (type === 'success') ? 'success' : (type === 'warning') ? 'warning' : 'primary';
    const toastEl = document.createElement('div');
    toastEl.className = `toast align-items-center text-bg-${variant} border-0`;
    toastEl.setAttribute('role', 'alert');
    toastEl.setAttribute('aria-live', 'assertive');
    toastEl.setAttribute('aria-atomic', 'true');
    toastEl.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">${message}</div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button>
        </div>
    `;
    container.appendChild(toastEl);
    const toast = new bootstrap.Toast(toastEl, { delay: 4000 });
    toast.show();
    toastEl.addEventListener('hidden.bs.toast', () => toastEl.remove());
}
