/* ============================================
   Smart Waste Detection - Main JavaScript
   ============================================ */

// Wait for DOM to be ready
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

// Initialize application
function initializeApp() {
    initFlashMessages();
    initUploadAreas();
    initTooltips();
    initAnimations();
}

// ============================================
// Flash Messages
// ============================================
function initFlashMessages() {
    const flashMessages = document.querySelectorAll('.flash-message');
    flashMessages.forEach(function(msg) {
        setTimeout(function() {
            const alert = bootstrap.Alert.getOrCreateInstance(msg);
            alert.close();
        }, 5000);
    });
}

function showFlashMessage(message, type = 'success') {
    const container = document.querySelector('.flash-messages') || createFlashContainer();
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show flash-message`;
    alertDiv.setAttribute('role', 'alert');
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
    `;
    container.appendChild(alertDiv);
    
    setTimeout(function() {
        const alert = bootstrap.Alert.getOrCreateInstance(alertDiv);
        alert.close();
    }, 5000);
}

function createFlashContainer() {
    const container = document.createElement('div');
    container.className = 'flash-messages';
    document.body.appendChild(container);
    return container;
}

// ============================================
// Upload Areas
// ============================================
function initUploadAreas() {
    const uploadAreas = document.querySelectorAll('.upload-area');
    
    uploadAreas.forEach(function(area) {
        if (area.dataset.customUpload === 'true') return;
        const input = area.querySelector('input[type="file"]');
        if (!input) return;
        
        // Click to upload
        area.addEventListener('click', function(e) {
            if (e.target.closest('.remove-btn')) return;
            input.click();
        });
        
        // Drag and drop
        area.addEventListener('dragover', function(e) {
            e.preventDefault();
            area.classList.add('dragover');
        });
        
        area.addEventListener('dragleave', function(e) {
            e.preventDefault();
            area.classList.remove('dragover');
        });
        
        area.addEventListener('drop', function(e) {
            e.preventDefault();
            area.classList.remove('dragover');
            
            const files = e.dataTransfer.files;
            if (files.length > 0) {
                input.files = files;
                handleFileSelect(input, area);
            }
        });
        
        // File input change
        input.addEventListener('change', function() {
            handleFileSelect(input, area);
        });
    });
}


function isAcceptedFile(file, acceptRules) {
    const fileName = file.name.toLowerCase();
    const fileExt = fileName.includes('.') ? '.' + fileName.split('.').pop() : '';
    const mimeType = (file.type || '').toLowerCase();

    return acceptRules.some(function(rule) {
        if (rule === '*/*') return true;
        if (rule.endsWith('/*')) {
            const prefix = rule.slice(0, -1);
            return mimeType.startsWith(prefix);
        }
        if (rule.startsWith('.')) {
            return fileExt === rule;
        }
        return mimeType === rule;
    });
}

function handleFileSelect(input, area) {
    const file = input.files[0];
    if (!file) return;
    
    const previewArea = area.querySelector('.preview-area') || createPreviewArea(area);
    const uploadContent = area.querySelector('.upload-content');
    
    // Validate file. Supports both exact extensions (.jpg) and MIME wildcards (image/*, video/*).
    const acceptRules = input.accept ? input.accept.split(',').map(t => t.trim().toLowerCase()).filter(Boolean) : [];
    if (acceptRules.length > 0 && !isAcceptedFile(file, acceptRules)) {
        showFlashMessage('Invalid file type. Please select a valid file.', 'danger');
        input.value = '';
        return;
    }
    
    // Check file size (max 100MB)
    const maxSize = 100 * 1024 * 1024;
    if (file.size > maxSize) {
        showFlashMessage('File is too large. Maximum size is 100MB.', 'danger');
        input.value = '';
        return;
    }
    
    // Show preview
    if (file.type.startsWith('image/')) {
        const reader = new FileReader();
        reader.onload = function(e) {
            previewArea.innerHTML = `
                <div class="position-relative d-inline-block">
                    <img src="${e.target.result}" alt="Preview" class="img-fluid rounded">
                    <button type="button" class="btn btn-danger btn-sm remove-btn" onclick="removeFile(this)">
                        <i class="fas fa-times"></i>
                    </button>
                </div>
            `;
            previewArea.style.display = 'block';
            if (uploadContent) uploadContent.style.display = 'none';
        };
        reader.readAsDataURL(file);
    } else if (file.type.startsWith('video/')) {
        const url = URL.createObjectURL(file);
        previewArea.innerHTML = `
            <div class="position-relative d-inline-block">
                <video src="${url}" controls class="img-fluid rounded" style="max-height: 300px;"></video>
                <button type="button" class="btn btn-danger btn-sm remove-btn" onclick="removeFile(this)">
                    <i class="fas fa-times"></i>
                </button>
            </div>
        `;
        previewArea.style.display = 'block';
        if (uploadContent) uploadContent.style.display = 'none';
    } else {
        previewArea.innerHTML = `
            <div class="d-flex align-items-center justify-content-center gap-3 p-3 bg-light rounded">
                <i class="fas fa-file fa-2x text-primary"></i>
                <div>
                    <strong>${file.name}</strong>
                    <br>
                    <small class="text-muted">${formatFileSize(file.size)}</small>
                </div>
                <button type="button" class="btn btn-danger btn-sm" onclick="removeFile(this)">
                    <i class="fas fa-times"></i>
                </button>
            </div>
        `;
        previewArea.style.display = 'block';
        if (uploadContent) uploadContent.style.display = 'none';
    }
}

function createPreviewArea(container) {
    const preview = document.createElement('div');
    preview.className = 'preview-area mt-3';
    preview.style.display = 'none';
    container.appendChild(preview);
    return preview;
}

function removeFile(btn) {
    const previewArea = btn.closest('.preview-area');
    const uploadArea = btn.closest('.upload-area');
    const input = uploadArea.querySelector('input[type="file"]');
    const uploadContent = uploadArea.querySelector('.upload-content');
    
    if (input) input.value = '';
    if (previewArea) {
        previewArea.innerHTML = '';
        previewArea.style.display = 'none';
    }
    if (uploadContent) uploadContent.style.display = 'block';
}

function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

// ============================================
// Tooltips
// ============================================
function initTooltips() {
    const tooltipTriggerList = document.querySelectorAll('[data-bs-toggle="tooltip"]');
    tooltipTriggerList.forEach(function(tooltipTriggerEl) {
        new bootstrap.Tooltip(tooltipTriggerEl);
    });
}

// ============================================
// Animations
// ============================================
function initAnimations() {
    // Intersection Observer for fade-in animations
    const observerOptions = {
        threshold: 0.1,
        rootMargin: '0px 0px -50px 0px'
    };
    
    const observer = new IntersectionObserver(function(entries) {
        entries.forEach(function(entry) {
            if (entry.isIntersecting) {
                entry.target.classList.add('animate-fade-in');
                observer.unobserve(entry.target);
            }
        });
    }, observerOptions);
    
    // Observe elements with animation class
    document.querySelectorAll('.animate-on-scroll').forEach(function(el) {
        observer.observe(el);
    });
}

// ============================================
// Utility Functions
// ============================================

// Format date
function formatDate(dateString) {
    const date = new Date(dateString);
    const options = { year: 'numeric', month: 'short', day: 'numeric' };
    return date.toLocaleDateString('en-US', options);
}

// Format datetime
function formatDateTime(dateString) {
    const date = new Date(dateString);
    const options = { 
        year: 'numeric', 
        month: 'short', 
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    };
    return date.toLocaleDateString('en-US', options);
}

// Confirm delete
function confirmDelete(message = 'Are you sure you want to delete this item?') {
    return confirm(message);
}

// Loading state
function showLoading(element, text = 'Loading...') {
    element.disabled = true;
    element.dataset.originalText = element.innerHTML;
    element.innerHTML = `<i class="fas fa-spinner fa-spin me-2"></i>${text}`;
}

function hideLoading(element) {
    element.disabled = false;
    element.innerHTML = element.dataset.originalText || element.innerHTML;
}

// ============================================
// Camera Functions (for stream page)
// ============================================
let cameraStream = null;

async function startCamera(videoElementId = 'cameraFeed') {
    try {
        const video = document.getElementById(videoElementId);
        if (!video) return;
        
        cameraStream = await navigator.mediaDevices.getUserMedia({
            video: { 
                width: { ideal: 1280 },
                height: { ideal: 720 },
                facingMode: 'environment'
            },
            audio: false
        });
        
        video.srcObject = cameraStream;
        return true;
    } catch (error) {
        console.error('Error accessing camera:', error);
        showFlashMessage('Cannot access camera. Please check permissions.', 'danger');
        return false;
    }
}

function stopCamera(videoElementId = 'cameraFeed') {
    const video = document.getElementById(videoElementId);
    if (video && video.srcObject) {
        const tracks = video.srcObject.getTracks();
        tracks.forEach(track => track.stop());
        video.srcObject = null;
    }
    cameraStream = null;
}

// ============================================
// Table Functions
// ============================================
function sortTable(tableId, columnIndex, type = 'string') {
    const table = document.getElementById(tableId);
    if (!table) return;
    
    const tbody = table.querySelector('tbody');
    const rows = Array.from(tbody.querySelectorAll('tr'));
    
    rows.sort(function(a, b) {
        let aVal = a.cells[columnIndex].textContent.trim();
        let bVal = b.cells[columnIndex].textContent.trim();
        
        if (type === 'number') {
            aVal = parseFloat(aVal) || 0;
            bVal = parseFloat(bVal) || 0;
            return aVal - bVal;
        } else if (type === 'date') {
            aVal = new Date(aVal);
            bVal = new Date(bVal);
            return aVal - bVal;
        }
        
        return aVal.localeCompare(bVal);
    });
    
    rows.forEach(function(row) {
        tbody.appendChild(row);
    });
}

// ============================================
// Export Functions
// ============================================
function exportToCSV(tableId, filename = 'export.csv') {
    const table = document.getElementById(tableId);
    if (!table) return;
    
    const rows = table.querySelectorAll('tr');
    const csv = [];
    
    rows.forEach(function(row) {
        const cols = row.querySelectorAll('td, th');
        const rowData = [];
        cols.forEach(function(col) {
            rowData.push('"' + col.textContent.trim().replace(/"/g, '""') + '"');
        });
        csv.push(rowData.join(','));
    });
    
    const csvContent = csv.join('\n');
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = filename;
    link.click();
}

// ============================================
// Print Functions
// ============================================
function printElement(elementId) {
    const element = document.getElementById(elementId);
    if (!element) return;
    
    const printWindow = window.open('', '_blank');
    printWindow.document.write(`
        <html>
        <head>
            <title>Print</title>
            <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
            <style>
                body { padding: 20px; }
                @media print {
                    body { padding: 0; }
                }
            </style>
        </head>
        <body>
            ${element.innerHTML}
        </body>
        </html>
    `);
    printWindow.document.close();
    printWindow.print();
}

// ============================================
// Notification Functions
// ============================================
function requestNotificationPermission() {
    if ('Notification' in window) {
        Notification.requestPermission();
    }
}

function showNotification(title, body, icon = '/static/images/icon.png') {
    if ('Notification' in window && Notification.permission === 'granted') {
        new Notification(title, { body: body, icon: icon });
    }
}

// ============================================
// Keyboard Shortcuts
// ============================================
document.addEventListener('keydown', function(e) {
    // Ctrl/Cmd + S to save (prevent default)
    if ((e.ctrlKey || e.metaKey) && e.key === 's') {
        const form = document.querySelector('form');
        if (form) {
            e.preventDefault();
            form.submit();
        }
    }
    
    // Escape to close modals
    if (e.key === 'Escape') {
        const modals = document.querySelectorAll('.modal.show');
        modals.forEach(function(modal) {
            const bsModal = bootstrap.Modal.getInstance(modal);
            if (bsModal) bsModal.hide();
        });
    }
});

// ============================================
// Console Welcome Message
// ============================================
console.log('%c Smart Waste Detection System ', 'background: #10b981; color: white; font-size: 20px; padding: 10px; border-radius: 5px;');
console.log('%c Built with Flask & YOLO ', 'background: #3b82f6; color: white; font-size: 14px; padding: 5px; border-radius: 3px;');