from flask import Flask, render_template, request, jsonify, Response, send_file
from flask_cors import CORS
import threading
import time
import json
import queue
import uuid
from main import download_video

app = Flask(__name__)
CORS(app)

# Queue for download tasks
download_queue = queue.Queue()

# Store for all jobs: {job_id: {url, status, percent, eta, message}}
jobs = {}

def process_queue():
    while True:
        job_id = download_queue.get()
        if job_id is None:
            break
        
        url = jobs[job_id]['url']
        jobs[job_id]['status'] = 'downloading'
        jobs[job_id]['message'] = 'Starting download...'
        
        # Create a specific hook for this job
        def job_progress_hook(d):
            if d['status'] == 'downloading':
                try:
                    p = d.get('_percent_str', '0%')
                    # Try to calculate more precise percentage if bytes are available
                    if d.get('total_bytes') and d.get('downloaded_bytes'):
                        p = f"{(d['downloaded_bytes'] / d['total_bytes'] * 100):.1f}%"
                    elif d.get('total_bytes_estimate') and d.get('downloaded_bytes'):
                        p = f"{(d['downloaded_bytes'] / d['total_bytes_estimate'] * 100):.1f}%"
                    
                    # Remove ANSI codes just in case
                    import re
                    ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')
                    p = ansi_escape.sub('', p)
                    
                    jobs[job_id]['percent'] = p
                    jobs[job_id]['eta'] = d.get('_eta_str', 'Unknown')
                    jobs[job_id]['message'] = f"Downloading: {p}"
                except Exception:
                    pass
            elif d['status'] == 'finished':
                jobs[job_id]['percent'] = "100%"
                jobs[job_id]['message'] = "Processing/Merging..."



        try:
            success, message, filepath = download_video(url, progress_hook=job_progress_hook, output_path=jobs[job_id].get('download_path'))
            if success:
                jobs[job_id]['status'] = 'completed'
                jobs[job_id]['message'] = 'Done!'
                jobs[job_id]['percent'] = '100%'
                jobs[job_id]['filepath'] = filepath
            else:
                jobs[job_id]['status'] = 'error'
                jobs[job_id]['message'] = message
        except Exception as e:
            jobs[job_id]['status'] = 'error'
            jobs[job_id]['message'] = str(e)
            
        download_queue.task_done()

# Start worker thread
worker_thread = threading.Thread(target=process_queue, daemon=True)
worker_thread.start()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/queue', methods=['POST'])
def add_to_queue():
    data = request.json
    data = request.json
    urls = data.get('urls', [])
    download_path = (data.get('download_path') or '').strip() or None
    
    if isinstance(urls, str):
        urls = [urls]
        
    created_jobs = []
    
    for url in urls:
        if not url.strip():
            continue
            
        job_id = str(uuid.uuid4())
        jobs[job_id] = {
            'id': job_id,
            'url': url,
            'status': 'queued',
            'percent': '0%',
            'eta': '',
            'eta': '',
            'message': 'Queued',
            'download_path': download_path
        }
        download_queue.put(job_id)
        created_jobs.append(jobs[job_id])
    
    return jsonify({"message": "Added to queue", "jobs": created_jobs})

@app.route('/queue/clear', methods=['POST'])
def clear_queue():
    # Identify jobs to nuke (completed or error)
    to_remove = [jid for jid, job in jobs.items() if job['status'] in ['completed', 'error']]
    
    for jid in to_remove:
        del jobs[jid]
        
    return jsonify({"message": f"Cleared {len(to_remove)} jobs", "removed_count": len(to_remove)})

@app.route('/stream')
def stream():
    def event_stream():
        while True:
            # Send all jobs data every 0.1 seconds for smoother UI
            json_data = json.dumps(list(jobs.values()))
            yield f"data: {json_data}\n\n"
            time.sleep(0.1)
    
    return Response(event_stream(), mimetype="text/event-stream")



@app.route('/api/download')
def download_file():
    import base64
    import os
    
    path = request.args.get('path')
    if not path:
        return "No path provided", 400
        
    try:
        # Debug logging
        print(f"DEBUG: Received path param: {path}", flush=True)
        # Handle spaces that might have been + signs
        if ' ' in path:
            path = path.replace(' ', '+')
            
        decoded_path = base64.b64decode(path).decode('utf-8')
        
        # --- SECURITY FIX: Path Traversal Protection ---
        # Only allow downloads from the specific download directory
        # You can adjust this path if you change the default in main.py
        ALLOWED_BASE = os.path.abspath('/mnt/user/concert/YT_download')
        requested_path = os.path.abspath(decoded_path)
        
        # Check if the requested path starts with the allowed base path
        if not requested_path.startswith(ALLOWED_BASE):
            print(f"SECURITY ALERT: Blocked unauthorized access to: {requested_path}", flush=True)
            return "Security Error: You can only download files from the YT_download directory.", 403
        # -----------------------------------------------

        print(f"DEBUG: Decoded path: {decoded_path}", flush=True)
        
        if os.path.exists(decoded_path):
            path = decoded_path
        else:
            print(f"DEBUG: File does not exist at local path: {decoded_path}", flush=True)
    except Exception as e:
        print(f"DEBUG: Decode error: {e}", flush=True)
        pass
    
    # Check if file exists
    if not os.path.exists(path):
        return "File not found", 404
        
    # Security note: This allows downloading any file server behaves.
    return send_file(path, as_attachment=True)

if __name__ == '__main__':
    app.run(host='0.0.0.0', debug=False, port=5001)
