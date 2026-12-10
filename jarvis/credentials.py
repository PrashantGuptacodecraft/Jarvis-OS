"""Opt-in, current-user Windows Credential Manager storage."""
from getpass import getpass

TARGET = 'JARVIS-OS/Gemini'


def read_gemini_key():
    import pywintypes
    import win32cred
    try:
        item = win32cred.CredRead(TARGET, win32cred.CRED_TYPE_GENERIC)
    except pywintypes.error as exc:
        if exc.winerror == 1168:
            return ''
        raise RuntimeError('Windows Credential Manager is unavailable') from None
    return item['CredentialBlob'].decode('utf-16-le')


def main():
    import win32cred
    key = getpass('Gemini API key for this Windows user: ').strip()
    if not key:
        raise SystemExit('An API key is required.')
    win32cred.CredWrite({'Type': win32cred.CRED_TYPE_GENERIC, 'TargetName': TARGET,
                         'CredentialBlob': key.encode('utf-16-le'),
                         'Persist': win32cred.CRED_PERSIST_LOCAL_MACHINE})
    print('Saved. Set JARVIS_KEY_STORE=windows in .env and restart JARVIS.')


if __name__ == '__main__':
    main()
