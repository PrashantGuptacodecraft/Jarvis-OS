"""Windows WebView2 shell for the existing JARVIS dashboard."""
import secrets
import socket
import threading
import time
from contextlib import contextmanager

import uvicorn

from jarvis.config import Settings
from jarvis.main import create_app


@contextmanager
def desktop_server(cfg):
    token = secrets.token_urlsafe(32)
    with socket.socket() as listener:
        listener.bind(('127.0.0.1', 0))
        cfg.port = listener.getsockname()[1]
        app = create_app(cfg, launch_token=token)
        server = uvicorn.Server(uvicorn.Config(app, access_log=False, log_level='warning'))
        worker = threading.Thread(target=server.run, kwargs={'sockets': [listener]})
        worker.start()
        try:
            deadline = time.monotonic() + 15
            while not server.started:
                if not worker.is_alive() or time.monotonic() >= deadline:
                    raise RuntimeError('Desktop service could not start. Check for another JARVIS instance.')
                time.sleep(.025)
            yield f'http://127.0.0.1:{cfg.port}/#session={token}'
        finally:
            server.should_exit = True
            worker.join()


def main():
    import webview
    with desktop_server(Settings()) as url:
        webview.settings['ALLOW_FILE_URLS'] = False
        webview.create_window('JARVIS', url, width=1180, height=800, min_size=(400, 480))
        webview.start(gui='edgechromium', private_mode=True)


if __name__ == '__main__':
    main()
