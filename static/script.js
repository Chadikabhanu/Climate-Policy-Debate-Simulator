// DOM Elements
const debateForm = document.getElementById('debate-form');
const topicInput = document.getElementById('topic');
const roundsSelect = document.getElementById('rounds');
const startBtn = document.getElementById('start-btn');
const clearBtn = document.getElementById('clear-btn');
const errorContainer = document.getElementById('error-container');
const loadingContainer = document.getElementById('loading-container');
const transcriptContainer = document.getElementById('transcript-container');

// Event Listeners
debateForm.addEventListener('submit', handleStartDebate);
clearBtn.addEventListener('click', handleClear);

async function handleStartDebate(e) {
    e.preventDefault();

    const topic = topicInput.value.trim();
    const rounds = parseInt(roundsSelect.value);

    if (!topic) {
        showError('Please enter a debate topic');
        return;
    }

    // Disable form
    startBtn.disabled = true;
    errorContainer.innerHTML = '';
    transcriptContainer.innerHTML = '';

    // Show loading
    showLoading();

    try {
        const response = await fetch('/debate/start', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                topic: topic,
                rounds: rounds
            })
        });

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data = await response.json();
        displayTranscript(data.messages);
    } catch (error) {
        showError(`Error starting debate: ${error.message}`);
    } finally {
        hideLoading();
        startBtn.disabled = false;
    }
}

function handleClear() {
    topicInput.value = '';
    roundsSelect.value = '2';
    errorContainer.innerHTML = '';
    transcriptContainer.innerHTML = '';
}

function showError(message) {
    errorContainer.innerHTML = `<div class="error-message">${escapeHtml(message)}</div>`;
}

function showLoading() {
    loadingContainer.innerHTML = `
        <div class="loading">
            <span class="spinner"></span>
            Debate in progress... Please wait
        </div>
    `;
}

function hideLoading() {
    loadingContainer.innerHTML = '';
}

function displayTranscript(messages) {
    let html = '<div class="transcript-section">';
    html += '<div class="transcript-title">📋 Debate Transcript</div>';
    html += '<div class="messages">';

    messages.forEach((msg) => {
        const countryClass = msg.agent.toLowerCase();
        const stanceClass = `stance-${msg.stance}`;
        const timestamp = new Date(msg.timestamp).toLocaleTimeString();

        html += `
            <div class="message ${countryClass}">
                <div class="message-header">
                    <span>
                        <span class="agent-name">${escapeHtml(msg.agent)}</span>
                        <span class="round-badge">Round ${msg.round}</span>
                        <span class="stance-badge ${stanceClass}">${escapeHtml(msg.stance.toUpperCase())}</span>
                    </span>
                </div>
                <div class="message-content">${escapeHtml(msg.message)}</div>
                <div class="message-timestamp">${escapeHtml(timestamp)}</div>
            </div>
        `;
    });

    html += '</div></div>';
    transcriptContainer.innerHTML = html;
}

function escapeHtml(text) {
    const map = {
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#039;'
    };
    return text.replace(/[&<>"']/g, m => map[m]);
}

// Initialize
document.addEventListener('DOMContentLoaded', function() {
    console.log('AI Debate Simulator loaded successfully');
});
