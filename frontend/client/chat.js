// Client Chat JavaScript

const API_BASE = '/api';
let sessionId = null;
let isEscalated = false;
let selectedRating = 0;

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    // Generate or retrieve session ID
    sessionId = localStorage.getItem('chat_session_id');
    if (!sessionId) {
        sessionId = generateSessionId();
        localStorage.setItem('chat_session_id', sessionId);
    }

    // Load existing chat history
    loadChatHistory();

    // Setup event listeners
    setupChatInput();
    setupQuickActions();
    setupEscalate();
    setupFeedback();
    setupNewChat();
});

// Session Management
function generateSessionId() {
    return 'session_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
}

// Chat History
async function loadChatHistory() {
    try {
        const response = await fetch(`${API_BASE}/client/chat/history?session_id=${sessionId}`);
        if (response.ok) {
            const messages = await response.json();
            if (messages.length > 0) {
                document.getElementById('welcome-screen').classList.add('hidden');
                messages.forEach(msg => {
                    addMessage(msg.content, msg.role, false);
                });
                scrollToBottom();
            }
        }
    } catch (error) {
        console.error('Error loading chat history:', error);
    }
}

// Chat Input
function setupChatInput() {
    const input = document.getElementById('chat-input');
    const sendBtn = document.getElementById('send-btn');

    // Auto-resize textarea
    input.addEventListener('input', () => {
        input.style.height = 'auto';
        input.style.height = Math.min(input.scrollHeight, 150) + 'px';
    });

    // Send on Enter (Shift+Enter for new line)
    input.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });

    sendBtn.addEventListener('click', sendMessage);
}

async function sendMessage() {
    const input = document.getElementById('chat-input');
    const message = input.value.trim();

    if (!message || isEscalated) return;

    // Hide welcome screen
    document.getElementById('welcome-screen').classList.add('hidden');

    // Add user message
    addMessage(message, 'user');
    input.value = '';
    input.style.height = 'auto';

    // Show typing indicator
    showTypingIndicator();

    try {
        const response = await fetch(`${API_BASE}/client/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                session_id: sessionId,
                message: message
            })
        });

        hideTypingIndicator();

        if (response.ok) {
            const data = await response.json();
            addMessage(data.response, 'assistant');

            if (data.escalated) {
                handleEscalation();
            }

            if (data.ask_feedback) {
                setTimeout(() => showFeedbackModal(), 1000);
            }
        } else {
            addMessage('Sorry, I encountered an error. Please try again.', 'assistant');
        }
    } catch (error) {
        hideTypingIndicator();
        addMessage('Connection error. Please check your internet and try again.', 'assistant');
    }
}

// Message Display
function addMessage(content, role, animate = true) {
    const container = document.getElementById('chat-messages');
    const messageEl = document.createElement('div');
    messageEl.className = `message message-${role}`;

    if (!animate) {
        messageEl.style.animation = 'none';
    }

    // Format content (handle basic markdown)
    const formattedContent = formatMessage(content);

    const time = new Date().toLocaleTimeString('en-US', {
        hour: '2-digit',
        minute: '2-digit'
    });

    messageEl.innerHTML = `
        <div class="message-content">${formattedContent}</div>
        <div class="message-time">${time}</div>
    `;

    container.appendChild(messageEl);
    scrollToBottom();
}

function formatMessage(content) {
    // Basic markdown formatting
    return content
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.*?)\*/g, '<em>$1</em>')
        .replace(/\n- /g, '\n• ')
        .replace(/\n/g, '<br>')
        .replace(/• (.*?)(<br>|$)/g, '<li>$1</li>')
        .replace(/(<li>.*<\/li>)+/g, '<ul>$&</ul>');
}

function scrollToBottom() {
    const container = document.getElementById('chat-messages');
    container.scrollTop = container.scrollHeight;
}

// Typing Indicator
function showTypingIndicator() {
    const container = document.getElementById('chat-messages');
    const indicator = document.createElement('div');
    indicator.id = 'typing-indicator';
    indicator.className = 'typing-indicator';
    indicator.innerHTML = `
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
    `;
    container.appendChild(indicator);
    scrollToBottom();
}

function hideTypingIndicator() {
    const indicator = document.getElementById('typing-indicator');
    if (indicator) indicator.remove();
}

// Quick Actions
function setupQuickActions() {
    document.querySelectorAll('.quick-action').forEach(btn => {
        btn.addEventListener('click', () => {
            const question = btn.dataset.question;
            document.getElementById('chat-input').value = question;
            sendMessage();
        });
    });
}

// Escalation
function setupEscalate() {
    document.getElementById('escalate-btn').addEventListener('click', async () => {
        if (isEscalated) return;

        try {
            const response = await fetch(`${API_BASE}/client/escalate`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    session_id: sessionId,
                    reason: 'Customer requested human support'
                })
            });

            if (response.ok) {
                handleEscalation();
                addMessage('Your conversation has been escalated to our support team. Someone will contact you shortly.', 'assistant');
            }
        } catch (error) {
            console.error('Error escalating:', error);
        }
    });
}

function handleEscalation() {
    isEscalated = true;
    document.getElementById('escalation-banner').classList.remove('hidden');
    document.getElementById('chat-input').disabled = true;
    document.getElementById('chat-input').placeholder = 'Chat escalated to human support...';
    document.getElementById('send-btn').disabled = true;
    document.getElementById('escalate-btn').disabled = true;
}

// Feedback
function setupFeedback() {
    const modal = document.getElementById('feedback-modal');
    const stars = document.querySelectorAll('.star');
    const submitBtn = document.getElementById('submit-feedback-btn');
    const skipBtn = document.getElementById('skip-feedback-btn');

    // Star selection
    stars.forEach(star => {
        star.addEventListener('click', () => {
            selectedRating = parseInt(star.dataset.rating);
            stars.forEach(s => {
                s.classList.toggle('active', parseInt(s.dataset.rating) <= selectedRating);
            });
        });

        star.addEventListener('mouseenter', () => {
            const rating = parseInt(star.dataset.rating);
            stars.forEach(s => {
                s.style.color = parseInt(s.dataset.rating) <= rating ? 'var(--accent)' : 'var(--border)';
            });
        });

        star.addEventListener('mouseleave', () => {
            stars.forEach(s => {
                s.style.color = s.classList.contains('active') ? 'var(--accent)' : 'var(--border)';
            });
        });
    });

    // Submit feedback
    submitBtn.addEventListener('click', async () => {
        if (selectedRating === 0) {
            alert('Please select a rating');
            return;
        }

        const comment = document.getElementById('feedback-comment').value;

        try {
            await fetch(`${API_BASE}/client/feedback`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    session_id: sessionId,
                    rating: selectedRating,
                    comment: comment || null
                })
            });

            hideFeedbackModal();
            addMessage('Thank you for your feedback! We appreciate you taking the time to help us improve.', 'assistant');
        } catch (error) {
            console.error('Error submitting feedback:', error);
        }
    });

    // Skip feedback
    skipBtn.addEventListener('click', hideFeedbackModal);
}

function showFeedbackModal() {
    document.getElementById('feedback-modal').classList.remove('hidden');
}

function hideFeedbackModal() {
    document.getElementById('feedback-modal').classList.add('hidden');
    selectedRating = 0;
    document.querySelectorAll('.star').forEach(s => s.classList.remove('active'));
    document.getElementById('feedback-comment').value = '';
}

// New Chat
function setupNewChat() {
    document.getElementById('new-chat-btn').addEventListener('click', async () => {
        // End current session
        try {
            await fetch(`${API_BASE}/client/end-session?session_id=${sessionId}`, {
                method: 'POST'
            });
        } catch (error) {
            console.error('Error ending session:', error);
        }

        // Reset state
        sessionId = generateSessionId();
        localStorage.setItem('chat_session_id', sessionId);
        isEscalated = false;

        // Reset UI
        document.getElementById('chat-messages').innerHTML = `
            <div class="welcome-message" id="welcome-screen">
                <div class="welcome-icon">👋</div>
                <h2 class="welcome-title">Hello! How can I help you today?</h2>
                <p class="welcome-subtitle">
                    I'm here to answer your questions and help with any issues.
                </p>
                <div class="quick-actions">
                    <button class="quick-action" data-question="What are your business hours?">
                        ⏰ Business Hours
                    </button>
                    <button class="quick-action" data-question="How do I reset my password?">
                        🔐 Reset Password
                    </button>
                    <button class="quick-action" data-question="What is your return policy?">
                        📦 Return Policy
                    </button>
                    <button class="quick-action" data-question="How can I contact support?">
                        📞 Contact Support
                    </button>
                </div>
            </div>
        `;

        document.getElementById('escalation-banner').classList.add('hidden');
        document.getElementById('chat-input').disabled = false;
        document.getElementById('chat-input').placeholder = 'Type your message...';
        document.getElementById('send-btn').disabled = false;
        document.getElementById('escalate-btn').disabled = false;

        // Re-setup quick actions
        setupQuickActions();
    });
}
