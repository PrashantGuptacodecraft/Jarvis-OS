import uvicorn
from jarvis.config import Settings
if __name__=='__main__':
    cfg=Settings()
    print(f'JARVIS dashboard: http://127.0.0.1:{cfg.port}')
    uvicorn.run('jarvis.main:app',host='127.0.0.1',port=cfg.port,log_level='info')
