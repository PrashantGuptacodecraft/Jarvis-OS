import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
if not (ROOT / 'AGENTS.md').is_file():
    ROOT = Path(os.getenv('LOCALAPPDATA') or Path.home()) / 'JARVIS-OS'
load_dotenv(ROOT / '.env')

class Settings:
    def __init__(self):
        self.root = ROOT
        self.data = Path(os.getenv('JARVIS_DATA_DIR', str(ROOT / 'data'))).resolve()
        self.workspace = Path(os.getenv('JARVIS_WORKSPACE', str(ROOT / 'workspace'))).resolve()
        self.provider = os.getenv('JARVIS_PROVIDER', 'local').lower()
        if os.getenv('JARVIS_CONFIG_VERSION', '1') != '1':
            raise ValueError('Unsupported JARVIS_CONFIG_VERSION')
        if self.provider == 'gemini':
            self.model = os.getenv('JARVIS_MODEL') or 'gemini-4-hydrogen'
            self.base_url = 'https://generativelanguage.googleapis.com/v1beta/openai'
            self.api_key = os.getenv('GEMINI_API_KEY', '').strip()
            if os.getenv('JARVIS_KEY_STORE') == 'windows':
                from .credentials import read_gemini_key
                self.api_key = read_gemini_key()
        else:
            self.model = os.getenv('JARVIS_MODEL', 'qwen3:8b' if self.provider == 'ollama' else 'gpt-4.1-mini')
            self.base_url = os.getenv('JARVIS_BASE_URL', 'http://127.0.0.1:11434/v1' if self.provider == 'ollama' else 'https://api.openai.com/v1').rstrip('/')
            self.api_key = os.getenv('JARVIS_API_KEY') or (os.getenv('OPENAI_API_KEY', '') if self.provider != 'ollama' else 'ollama')
        self.vision_model = os.getenv('JARVIS_VISION_MODEL', '')
        self.brave_key = os.getenv('BRAVE_SEARCH_API_KEY', '')
        self.max_steps = max(1, min(20, int(os.getenv('JARVIS_MAX_STEPS', '8'))))
        self.port = int(os.getenv('JARVIS_PORT', '8765'))
        self.data.mkdir(parents=True, exist_ok=True)
        self.workspace.mkdir(parents=True, exist_ok=True)
