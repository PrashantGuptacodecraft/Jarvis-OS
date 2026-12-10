"""Opt-in native rendering check. Run as a module from the repository root."""
import os
from pathlib import Path
import tempfile
import time


def main():
    import webview
    with tempfile.TemporaryDirectory() as root:
        os.environ.update(JARVIS_PROVIDER='local', JARVIS_DATA_DIR=root+'/data',
                          JARVIS_WORKSPACE=root+'/workspace')
        from desktop import desktop_server
        from jarvis.config import Settings
        with desktop_server(Settings()) as url:
            window = webview.create_window('JARVIS desktop acceptance', url, hidden=True)
            result = []
            def inspect():
                try:
                    for _ in range(60):
                        if window.evaluate_js("Boolean(document.getElementById('objective'))"):
                            break
                        time.sleep(.2)
                    window.evaluate_js("""
                        document.getElementById('objective').value = 'create folder approved';
                        document.getElementById('mission-form').requestSubmit();
                    """)
                    for _ in range(60):
                        if window.evaluate_js("Boolean(document.querySelector('.approval'))"):
                            break
                        time.sleep(.2)
                    target = Path(root, 'workspace', 'approved')
                    assert not target.exists()
                    window.evaluate_js("document.querySelector('.approval .primary').click()")
                    for _ in range(60):
                        if target.is_dir():
                            break
                        time.sleep(.2)
                    result.append(target.is_dir())
                finally:
                    window.destroy()
            webview.start(inspect, gui='edgechromium', private_mode=True)
            assert result == [True], 'Native mission and approval did not finish'
    print('WebView2 rendered the dashboard, submitted a mission and approved a verified folder creation.')


if __name__ == '__main__':
    main()
