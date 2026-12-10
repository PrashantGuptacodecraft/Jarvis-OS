"""One scheduler and recovery owner per data directory."""
import os
from contextlib import contextmanager


@contextmanager
def instance_lock(directory):
    with (directory / '.instance.lock').open('a+b') as handle:
        handle.seek(0)
        try:
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise RuntimeError('JARVIS data directory is already in use or unavailable') from exc
        yield
