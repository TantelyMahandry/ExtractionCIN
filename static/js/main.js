/**
 * CIN Extract - Main JavaScript
 */

document.addEventListener('DOMContentLoaded', function () {
    initNavigation();
    initUploadZones();
    initFlashMessages();
});

// Navigation toggle for mobile
function initNavigation() {
    const navToggle = document.getElementById('navToggle');
    const mobileNav = document.getElementById('mobileNav');

    if (navToggle && mobileNav) {
        navToggle.addEventListener('click', function () {
            mobileNav.classList.toggle('active');
        });
    }
}

// File upload zones with drag and drop
function initUploadZones() {
    document.querySelectorAll('.upload-zone').forEach(zone => {
        const input = zone.querySelector('input[type="file"]');
        const preview = zone.querySelector('.upload-preview');

        if (!input) return;

        zone.addEventListener('dragover', (e) => {
            e.preventDefault();
            zone.classList.add('dragover');
        });

        zone.addEventListener('dragleave', () => {
            zone.classList.remove('dragover');
        });

        zone.addEventListener('drop', (e) => {
            e.preventDefault();
            zone.classList.remove('dragover');
            if (e.dataTransfer.files.length > 0) {
                input.files = e.dataTransfer.files;
                handleFileSelect(input, zone, preview);
            }
        });

        input.addEventListener('change', () => {
            handleFileSelect(input, zone, preview);
        });
    });
}

function handleFileSelect(input, zone, preview) {
    const file = input.files[0];
    if (!file) {
        zone.classList.remove('has-file');
        if (preview) preview.innerHTML = '';
        return;
    }

    const allowedTypes = ['image/jpeg', 'image/png', 'image/gif', 'image/webp'];
    if (!allowedTypes.includes(file.type)) {
        alert('Type de fichier non autorisé.');
        input.value = '';
        return;
    }

    if (preview) {
        const reader = new FileReader();
        reader.onload = (e) => {
            preview.innerHTML = `<img src="${e.target.result}" alt="Preview">`;
            zone.classList.add('has-file');
        };
        reader.readAsDataURL(file);
    }
}

// Auto-dismiss flash messages
function initFlashMessages() {
    document.querySelectorAll('.flash-message').forEach(msg => {
        setTimeout(() => msg.remove(), 5000);
    });
}
