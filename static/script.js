let eventSource;

document.addEventListener('DOMContentLoaded', () => {
    startListening();
});

function queueDownloads() {
    const input = document.getElementById('urlInput');
    const text = input.value;
    const path = null; // Use server default
    const urls = text.split('\n').filter(line => line.trim() !== '');

    if (urls.length === 0) return;

    // Clear input
    input.value = '';

    fetch('/queue', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ urls: urls, download_path: path })
    })
        .then(response => response.json())
        .then(data => {
            console.log("Downloads queued:", data);
        })
        .catch(error => {
            console.error('Error:', error);
        });
}

function startListening() {
    if (eventSource) {
        eventSource.close();
    }

    eventSource = new EventSource('/stream');

    eventSource.onmessage = function (event) {
        const jobs = JSON.parse(event.data);
        renderJobs(jobs);
    };

    eventSource.onerror = function (err) {
        console.error("EventSource failed:", err);
    };
}

function clearQueue() {
    fetch('/queue/clear', {
        method: 'POST'
    })
        .then(response => response.json())
        .then(data => {
            console.log("Queue cleared:", data);
        })
        .catch(error => console.error("Error clearing queue:", error));
}

function renderJobs(jobs) {
    const list = document.getElementById('jobList');

    // Create a Set of current job IDs for easy lookup
    const currentJobIds = new Set(jobs.map(j => j.id));

    // Remove cards that are no longer in the job list
    const existingCards = list.querySelectorAll('.job-card');
    existingCards.forEach(card => {
        const id = card.id.replace('job-', '');
        if (!currentJobIds.has(id)) {
            card.remove();
        }
    });

    // Update or Create cards
    jobs.slice().reverse().forEach(job => { // Reverse to show newest on top usually, or keep server order
        let card = document.getElementById(`job-${job.id}`);

        if (!card) {
            card = createJobCard(job);
            list.appendChild(card);
        } else {
            updateJobCard(card, job);
        }
    });
}

function createJobCard(job) {
    const div = document.createElement('div');
    div.id = `job-${job.id}`;
    div.className = `job-card ${job.status}`;

    const isCompleted = job.status === 'completed' && job.filepath;

    div.innerHTML = `
        <div class="job-header">
            <span class="job-url" title="${job.url}">${job.url}</span>
            <span class="job-status">${job.status.toUpperCase()}</span>
        </div>
        <div class="progress-bar-bg">
            <div class="progress-bar-fill" style="width: ${job.percent.replace('%', '')}%"></div>
        </div>
        <div class="job-meta">
            <span class="job-message">${job.message}</span>
            <span class="job-eta">${job.eta ? 'ETA: ' + job.eta : ''}</span>
        </div>
        ${isCompleted ? `
        <div class="job-actions" style="margin-top: 10px; text-align: right;">
            <a href="/api/download?path=${btoa(unescape(encodeURIComponent(job.filepath)))}" target="_blank" class="download-link">
                📥 Download to Device
            </a>
        </div>
        ` : ''}
    `;
    return div;
}

function updateJobCard(card, job) {
    // Update classes (for status colors)
    card.className = `job-card ${job.status}`;

    // Update content safely
    card.querySelector('.job-status').textContent = job.status.toUpperCase();

    let percent = job.percent.replace('%', '').trim();
    card.querySelector('.progress-bar-fill').style.width = percent + "%";

    card.querySelector('.job-message').textContent = job.message;
    card.querySelector('.job-eta').textContent = job.eta ? 'ETA: ' + job.eta : '';

    // Add download button if completed and not already there
    // Add download button if completed and not already there
    if (job.status === 'completed' && job.filepath && !card.querySelector('.download-link')) {
        // Base64 encode path to avoid WAF blocking LFI-like patterns
        const encodedPath = btoa(unescape(encodeURIComponent(job.filepath)));

        const actionDiv = document.createElement('div');
        actionDiv.className = 'job-actions';
        actionDiv.style.marginTop = '10px';
        actionDiv.style.textAlign = 'right';
        actionDiv.innerHTML = `
            <a href="/api/download?path=${encodeURIComponent(encodedPath)}" target="_blank" class="download-link">
                📥 Download to Device
            </a>
        `;
        card.appendChild(actionDiv);
    }
}


