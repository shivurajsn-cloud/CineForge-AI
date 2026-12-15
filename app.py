from pathlib import Path
from fastapi.responses import FileResponse
from fastapi import FastAPI

app = FastAPI(title='CineForge AI', version='0.1.0')

@app.get('/')
def home():
    return {'app': 'CineForge AI', 'version': '0.1.0'}

@app.get('/api/health')
def health():
    return {'status': 'ok', 'generation_ready': False}

@app.get('/api/models')
def models():
    return [{'id': m, 'status': 'not_connected'} for m in ['wan-2.1', 'wan-2.2', 'framepack', 'ltx-video']]

@app.get('/studio', response_class=FileResponse)
def studio():
    return FileResponse(Path(__file__).resolve().parent / 'studio.html', media_type='text/html')

from comfy_client import connection_status

@app.get('/api/comfyui/health')
def comfyui_health():
    return connection_status()
