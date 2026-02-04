// Boss Dashboard JavaScript

const API_BASE = '/api';
let authToken = null;
let currentEscalationId = null;

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    // Check for existing token
    authToken = localStorage.getItem('boss_token');
    if (authToken) {
        showDashboard();
    }

    // Setup event listeners
    setupLoginForm();
    setupNavigation();
    setupFileUpload();
    setupResolveForm();
    setupEscalationFilters();
});

// Authentication
function setupLoginForm() {
    document.getElementById('login-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const username = document.getElementById('username').value;
        const password = document.getElementById('password').value;
        const errorEl = document.getElementById('login-error');

        try {
            const response = await fetch(`${API_BASE}/boss/login`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username, password })
            });

            if (response.ok) {
                const data = await response.json();
                authToken = data.token;
                localStorage.setItem('boss_token', authToken);
                showDashboard();
            } else {
                errorEl.textContent = 'Invalid credentials';
                errorEl.style.display = 'block';
            }
        } catch (error) {
            errorEl.textContent = 'Connection error. Please try again.';
            errorEl.style.display = 'block';
        }
    });

    document.getElementById('logout-btn').addEventListener('click', () => {
        localStorage.removeItem('boss_token');
        authToken = null;
        document.getElementById('dashboard-screen').classList.add('hidden');
        document.getElementById('login-screen').classList.remove('hidden');
    });
}

function showDashboard() {
    document.getElementById('login-screen').classList.add('hidden');
    document.getElementById('dashboard-screen').classList.remove('hidden');
    loadAnalytics();
    loadDocuments();
}

// Navigation
function setupNavigation() {
    document.querySelectorAll('.sidebar-nav a').forEach(link => {
        link.addEventListener('click', (e) => {
            e.preventDefault();
            const tab = link.dataset.tab;

            // Update active states
            document.querySelectorAll('.sidebar-nav a').forEach(l => l.classList.remove('active'));
            link.classList.add('active');

            document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
            document.getElementById(`tab-${tab}`).classList.add('active');

            // Load data for tab
            if (tab === 'overview') loadAnalytics();
            else if (tab === 'documents') loadDocuments();
            else if (tab === 'escalations') loadEscalations();
            else if (tab === 'feedback') loadFeedback();
        });
    });
}

// API Helper
async function apiRequest(endpoint, options = {}) {
    const headers = {
        'Content-Type': 'application/json',
        ...options.headers
    };

    if (authToken) {
        headers['Authorization'] = `Bearer ${authToken}`;
    }

    const response = await fetch(`${API_BASE}${endpoint}`, {
        ...options,
        headers
    });

    if (response.status === 401) {
        localStorage.removeItem('boss_token');
        location.reload();
        return null;
    }

    return response;
}

// Analytics
async function loadAnalytics() {
    try {
        const response = await apiRequest('/boss/analytics');
        if (response && response.ok) {
            const data = await response.json();

            document.getElementById('stat-docs').textContent = data.documents.total;
            document.getElementById('stat-chunks').textContent = data.documents.total_chunks;
            document.getElementById('stat-conversations').textContent = data.conversations.total;
            document.getElementById('stat-escalations').textContent = data.escalations.pending;
            document.getElementById('stat-rating').textContent =
                data.feedback.average_rating > 0 ? data.feedback.average_rating.toFixed(1) : '-';
            document.getElementById('stat-satisfaction').textContent =
                data.feedback.satisfaction_rate > 0 ? `${data.feedback.satisfaction_rate}%` : '-';
        }
    } catch (error) {
        console.error('Error loading analytics:', error);
    }
}

// Documents
function setupFileUpload() {
    const uploadZone = document.getElementById('upload-zone');
    const fileInput = document.getElementById('file-input');

    uploadZone.addEventListener('click', () => fileInput.click());

    uploadZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadZone.classList.add('dragover');
    });

    uploadZone.addEventListener('dragleave', () => {
        uploadZone.classList.remove('dragover');
    });

    uploadZone.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadZone.classList.remove('dragover');
        const files = e.dataTransfer.files;
        if (files.length > 0) uploadFile(files[0]);
    });

    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            uploadFile(e.target.files[0]);
        }
    });
}

async function uploadFile(file) {
    const progressEl = document.getElementById('upload-progress');
    progressEl.classList.remove('hidden');

    const formData = new FormData();
    formData.append('file', file);

    try {
        const response = await fetch(`${API_BASE}/boss/documents/upload`, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${authToken}`
            },
            body: formData
        });

        if (response.ok) {
            const data = await response.json();
            showToast(`Document uploaded! Created ${data.chunks_created} knowledge chunks.`, 'success');
            loadDocuments();
        } else {
            const error = await response.json();
            showToast(error.detail || 'Upload failed', 'error');
        }
    } catch (error) {
        showToast('Upload failed. Please try again.', 'error');
    }

    progressEl.classList.add('hidden');
}

async function loadDocuments() {
    try {
        const response = await apiRequest('/boss/documents');
        if (response && response.ok) {
            const docs = await response.json();
            renderDocuments(docs);
        }
    } catch (error) {
        console.error('Error loading documents:', error);
    }
}

function renderDocuments(docs) {
    const container = document.getElementById('doc-list');

    if (docs.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-icon">📄</div>
                <p>No documents uploaded yet</p>
            </div>
        `;
        return;
    }

    container.innerHTML = docs.map(doc => `
        <div class="doc-item">
            <div class="doc-info">
                <span class="doc-icon">${getFileIcon(doc.file_type)}</span>
                <div>
                    <div class="doc-name">${doc.original_name}</div>
                    <div class="doc-meta">
                        ${formatFileSize(doc.file_size)} • ${doc.chunk_count} chunks • 
                        ${formatDate(doc.uploaded_at)}
                    </div>
                </div>
            </div>
            <button class="btn btn-danger" onclick="deleteDocument(${doc.id})">Delete</button>
        </div>
    `).join('');
}

async function deleteDocument(id) {
    if (!confirm('Are you sure you want to delete this document?')) return;

    try {
        const response = await apiRequest(`/boss/documents/${id}`, { method: 'DELETE' });
        if (response && response.ok) {
            showToast('Document deleted', 'success');
            loadDocuments();
        }
    } catch (error) {
        showToast('Failed to delete document', 'error');
    }
}

// Escalations
function setupEscalationFilters() {
    document.querySelectorAll('#tab-escalations .tab').forEach(tab => {
        tab.addEventListener('click', () => {
            document.querySelectorAll('#tab-escalations .tab').forEach(t => t.classList.remove('active'));
            tab.classList.add('active');
            loadEscalations(tab.dataset.filter);
        });
    });
}

async function loadEscalations(status = 'pending') {
    try {
        const url = status === 'all' ? '/boss/escalations' : `/boss/escalations?status=${status}`;
        const response = await apiRequest(url);
        if (response && response.ok) {
            const escalations = await response.json();
            renderEscalations(escalations);
        }
    } catch (error) {
        console.error('Error loading escalations:', error);
    }
}

function renderEscalations(escalations) {
    const container = document.getElementById('escalation-list');

    if (escalations.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-icon">✅</div>
                <p>No escalations to show</p>
            </div>
        `;
        return;
    }

    container.innerHTML = escalations.map(esc => `
        <div class="escalation-card">
            <div class="escalation-header">
                <div>
                    <span class="badge badge-${getPriorityClass(esc.priority)}">${esc.priority}</span>
                    <span class="badge badge-${getStatusClass(esc.status)}">${esc.status}</span>
                </div>
                <div class="text-muted" style="font-size: 0.85rem;">${formatDate(esc.created_at)}</div>
            </div>
            <div class="escalation-reason">${esc.reason}</div>
            ${esc.status === 'pending' ? `
                <button class="btn btn-success" onclick="openResolveModal(${esc.id})">Resolve</button>
            ` : ''}
            ${esc.resolution_notes ? `
                <div class="feedback-comment"><strong>Resolution:</strong> ${esc.resolution_notes}</div>
            ` : ''}
        </div>
    `).join('');
}

function openResolveModal(id) {
    currentEscalationId = id;
    document.getElementById('resolve-modal').classList.remove('hidden');
}

function closeResolveModal() {
    currentEscalationId = null;
    document.getElementById('resolve-modal').classList.add('hidden');
    document.getElementById('resolution-notes').value = '';
}

function setupResolveForm() {
    document.getElementById('resolve-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const notes = document.getElementById('resolution-notes').value;

        try {
            const response = await apiRequest(`/boss/escalations/${currentEscalationId}/resolve`, {
                method: 'POST',
                body: JSON.stringify({ resolution_notes: notes })
            });

            if (response && response.ok) {
                showToast('Escalation resolved!', 'success');
                closeResolveModal();
                loadEscalations();
            }
        } catch (error) {
            showToast('Failed to resolve escalation', 'error');
        }
    });
}

// Feedback
async function loadFeedback() {
    try {
        const response = await apiRequest('/boss/feedback');
        if (response && response.ok) {
            const data = await response.json();
            renderFeedback(data.recent);
        }
    } catch (error) {
        console.error('Error loading feedback:', error);
    }
}

function renderFeedback(feedbackList) {
    const container = document.getElementById('feedback-list');

    if (feedbackList.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-icon">⭐</div>
                <p>No feedback received yet</p>
            </div>
        `;
        return;
    }

    container.innerHTML = feedbackList.map(fb => `
        <div class="card" style="margin-bottom: 1rem;">
            <div class="flex justify-between items-center">
                <div class="stars">${'★'.repeat(fb.rating)}${'☆'.repeat(5 - fb.rating)}</div>
                <div class="text-muted" style="font-size: 0.85rem;">${formatDate(fb.created_at)}</div>
            </div>
            ${fb.comment ? `<div class="feedback-comment">${fb.comment}</div>` : ''}
        </div>
    `).join('');
}

// Utilities
function getFileIcon(type) {
    const icons = { pdf: '📕', txt: '📝', docx: '📘', doc: '📘' };
    return icons[type] || '📄';
}

function formatFileSize(bytes) {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
}

function formatDate(dateStr) {
    return new Date(dateStr).toLocaleDateString('en-US', {
        month: 'short', day: 'numeric', year: 'numeric', hour: '2-digit', minute: '2-digit'
    });
}

function getPriorityClass(priority) {
    const classes = { urgent: 'danger', high: 'warning', normal: 'primary', low: 'success' };
    return classes[priority] || 'primary';
}

function getStatusClass(status) {
    const classes = { pending: 'warning', in_progress: 'primary', resolved: 'success' };
    return classes[status] || 'primary';
}

function showToast(message, type = 'success') {
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.textContent = message;
    document.body.appendChild(toast);

    setTimeout(() => toast.remove(), 3000);
}
