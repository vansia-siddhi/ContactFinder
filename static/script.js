// ============================================
// DOM ELEMENTS
// ============================================
const form = document.getElementById('extractForm');
const urlInput = document.getElementById('profileUrl');
const extractBtn = document.getElementById('extractBtn');
const loading = document.getElementById('loading');
const results = document.getElementById('results');
const error = document.getElementById('error');
const errorMessage = document.getElementById('errorMessage');

// ============================================
// UTILITY FUNCTIONS (FIXED)
// ============================================

function hideResults() {
    if (results) {
        results.classList.add('hidden');
        results.style.display = 'none';
    }
}

function showResults() {
    if (results) {
        results.classList.remove('hidden');
        results.style.display = 'block';
    }
}

function hideError() {
    if (error) {
        error.classList.add('hidden');
        error.style.display = 'none';
    }
}

function showError(message) {
    console.error('Error:', message);
    if (errorMessage) {
        errorMessage.textContent = message;
    }
    if (error) {
        error.classList.remove('hidden');
        error.style.display = 'block';
    }
    if (results) {
        results.classList.add('hidden');
        results.style.display = 'none';
    }
}

function clearError() {
    hideError();
    if (urlInput) urlInput.focus();
}

// ============================================
// FORM SUBMISSION
// ============================================
form.addEventListener('submit', async (e) => {
    e.preventDefault();

    const url = urlInput.value.trim();
    if (!url) {
        showError('Please enter a valid URL');
        return;
    }

    // Validate URL
    try {
        new URL(url);
    } catch {
        showError('Please enter a valid URL (e.g., https://www.instagram.com/business/)');
        return;
    }

    // Show loading
    showLoading();
    hideResults();
    hideError();

    try {
        console.log('Sending request to:', url);

        const response = await fetch('/api/extract', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ url: url })
        });

        console.log('Response status:', response.status);

        const data = await response.json();
        console.log('Data received:', data);

        if (response.ok) {
            // Check if we got any data
            if (data.phone_numbers && data.phone_numbers.length === 0 &&
                data.emails && data.emails.length === 0 &&
                data.address === 'Not found') {
                showError('No contact information found on this website. Try a different URL.');
            } else {
                displayResults(data);
                showToast('Contacts extracted successfully!', 'success');
            }
        } else {
            showError(data.error || 'Could not extract contact information');
        }
    } catch (err) {
        console.error('Error:', err);
        showError('Network error. Please check your connection and try again.');
    } finally {
        hideLoading();
        extractBtn.disabled = false;
    }
});

// ============================================
// DISPLAY RESULTS
// ============================================
function displayResults(data) {
    console.log('Displaying results:', data);

    if (data.error) {
        showError(data.error);
        return;
    }

    // Business info
    const businessNameEl = document.getElementById('businessName');
    if (businessNameEl) {
        businessNameEl.textContent = data.business_name || 'Not found';
    }

    const websiteEl = document.getElementById('website');
    if (websiteEl) {
        if (data.website) {
            websiteEl.innerHTML = `<a href="${data.website}" target="_blank" style="color: #6C63FF; text-decoration: none;">${data.website}</a>`;
        } else {
            websiteEl.textContent = 'Not found';
        }
    }

    const sourceEl = document.getElementById('sourceUrl');
    if (sourceEl) {
        if (data.source_url) {
            sourceEl.innerHTML = `<a href="${data.source_url}" target="_blank" style="color: #6C63FF; text-decoration: none;">${data.source_url}</a>`;
        } else {
            sourceEl.textContent = 'Not found';
        }
    }

    // Contact details
    const phones = data.phone_numbers || [];
    const phonesEl = document.getElementById('phones');
    if (phonesEl) {
        phonesEl.textContent = phones.length > 0 ? phones.join(', ') : 'Not found';
    }

    const emails = data.emails || [];
    const emailsEl = document.getElementById('emails');
    if (emailsEl) {
        emailsEl.textContent = emails.length > 0 ? emails.join(', ') : 'Not found';
    }

    const addressEl = document.getElementById('address');
    if (addressEl) {
        addressEl.textContent = data.address || 'Not found';
    }

    // Set timestamp
    const timestampEl = document.getElementById('timestamp');
    if (timestampEl) {
        const timestamp = data.extracted_at || new Date().toISOString();
        timestampEl.textContent = `Extracted: ${new Date(timestamp).toLocaleString()}`;
    }

    // Show results
    showResults();

    // Animate results
    if (results) {
        results.style.animation = 'none';
        setTimeout(() => {
            results.style.animation = 'slideUp 0.6s cubic-bezier(0.4, 0, 0.2, 1)';
        }, 10);
    }
}

// ============================================
// LOADING STATES
// ============================================
function showLoading() {
    if (loading) {
        loading.classList.remove('hidden');
        loading.style.display = 'block';
    }
    if (extractBtn) {
        extractBtn.disabled = true;
        extractBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Processing...';
    }

    // Simulate step progression for better UX
    const steps = document.querySelectorAll('.step');
    let currentStep = 0;

    // Reset steps
    steps.forEach(step => {
        step.classList.remove('active', 'completed');
    });

    // Show first step
    if (steps.length > 0) {
        steps[0].classList.add('active');
    }

    // Progress through steps
    const progressInterval = setInterval(() => {
        if (currentStep < steps.length) {
            steps[currentStep].classList.remove('active');
            steps[currentStep].classList.add('completed');
            currentStep++;
            if (currentStep < steps.length) {
                steps[currentStep].classList.add('active');
            }
        } else {
            clearInterval(progressInterval);
        }
    }, 2000);

    // Store interval to clear later
    window.progressInterval = progressInterval;
}

function hideLoading() {
    if (loading) {
        loading.classList.add('hidden');
        loading.style.display = 'none';
    }
    if (extractBtn) {
        extractBtn.innerHTML = '<i class="fas fa-search"></i> Extract Contacts';
    }

    if (window.progressInterval) {
        clearInterval(window.progressInterval);
    }
}

// ============================================
// COPY RESULTS
// ============================================
function copyResults() {
    const businessName = document.getElementById('businessName')?.textContent || 'N/A';
    const website = document.getElementById('website')?.textContent || 'N/A';
    const phones = document.getElementById('phones')?.textContent || 'N/A';
    const emails = document.getElementById('emails')?.textContent || 'N/A';
    const address = document.getElementById('address')?.textContent || 'N/A';

    const text = `
Business Contact Information
============================
Business: ${businessName}
Website: ${website}
Phone: ${phones}
Email: ${emails}
Address: ${address}
    `.trim();

    navigator.clipboard.writeText(text).then(() => {
        showToast('Copied to clipboard!', 'success');
    }).catch(() => {
        // Fallback
        const textarea = document.createElement('textarea');
        textarea.value = text;
        document.body.appendChild(textarea);
        textarea.select();
        document.execCommand('copy');
        document.body.removeChild(textarea);
        showToast('Copied to clipboard!', 'success');
    });
}

// ============================================
// EXPORT JSON
// ============================================
function exportJSON() {
    const data = {
        business_name: document.getElementById('businessName')?.textContent || 'N/A',
        website: document.getElementById('website')?.textContent || 'N/A',
        phones: document.getElementById('phones')?.textContent.split(',').map(p => p.trim()).filter(p => p !== 'Not found') || [],
        emails: document.getElementById('emails')?.textContent.split(',').map(e => e.trim()).filter(e => e !== 'Not found') || [],
        address: document.getElementById('address')?.textContent || 'N/A',
        extracted_at: document.getElementById('timestamp')?.textContent.replace('Extracted: ', '') || new Date().toISOString()
    };

    const json = JSON.stringify(data, null, 2);
    const blob = new Blob([json], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `contact_${data.business_name.toLowerCase().replace(/\s+/g, '_')}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);

    showToast('JSON exported successfully!', 'success');
}

// ============================================
// CLEAR RESULTS
// ============================================
function clearResults() {
    hideResults();
    if (urlInput) {
        urlInput.value = '';
        urlInput.focus();
    }
    hideError();
}

// ============================================
// TOAST NOTIFICATIONS
// ============================================
function showToast(message, type = 'success') {
    // Remove existing toast
    const existing = document.querySelector('.toast');
    if (existing) existing.remove();

    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `
        <i class="fas ${type === 'success' ? 'fa-check-circle' : 'fa-exclamation-circle'}"></i>
        ${message}
    `;
    document.body.appendChild(toast);

    // Auto dismiss after 3 seconds
    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transform = 'translateX(100px)';
        setTimeout(() => toast.remove(), 500);
    }, 3000);
}

// ============================================
// KEYBOARD SHORTCUTS
// ============================================
document.addEventListener('keydown', (e) => {
    // Ctrl+Enter to submit
    if (e.ctrlKey && e.key === 'Enter') {
        form.dispatchEvent(new Event('submit'));
    }

    // Escape to clear
    if (e.key === 'Escape') {
        clearResults();
        clearError();
    }
});

// ============================================
// AUTO-FOCUS
// ============================================
document.addEventListener('DOMContentLoaded', () => {
    if (urlInput) urlInput.focus();
    console.log('ContactFinder AI loaded successfully!');
    console.log('✅ All functions are ready');
});

// ============================================
// VALIDATION ON INPUT
// ============================================
if (urlInput) {
    urlInput.addEventListener('input', () => {
        const url = urlInput.value.trim();
        if (url && !url.startsWith('http://') && !url.startsWith('https://')) {
            urlInput.style.borderColor = 'rgba(255, 101, 132, 0.5)';
        } else {
            urlInput.style.borderColor = '';
        }
    });
}
