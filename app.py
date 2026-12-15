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
