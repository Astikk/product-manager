// Upload function
function uploadFile() {
    const fileInput = document.getElementById('fileInput');
    const progressBar = document.getElementById('progressBar');
    const status = document.getElementById('status');
    
    const formData = new FormData();
    formData.append('file', fileInput.files[0]);
    
    const eventSource = new EventSource('/api/products/upload');
    eventSource.onmessage = function(event) {
        const data = JSON.parse(event.data);
        progressBar.style.width = data.progress + '%';
        status.textContent = data.status;
        if (data.progress === 100) {
            eventSource.close();
            alert('Upload complete!');
        }
    };
    
    fetch('/api/products/upload', { method: 'POST', body: formData });
}

// Bulk delete with confirmation
function bulkDelete() {
    if (confirm('Are you sure? This cannot be undone.')) {
        fetch('/api/products/', { method: 'DELETE' })
            .then(response => response.json())
            .then(data => alert(data.message));
    }
}

// Add more JS for CRUD and webhooks as needed
