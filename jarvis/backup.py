"""Create a consistent, exclusive-create SQLite backup at a user-selected path."""
import argparse
from contextlib import closing
from pathlib import Path
import sqlite3

from .config import Settings


def backup_database(source, destination):
    with closing(sqlite3.connect(source.as_uri() + '?mode=ro', uri=True)) as src:
        with destination.open('xb'):
            pass
        try:
            with closing(sqlite3.connect(destination)) as dst:
                src.backup(dst)
                if dst.execute('PRAGMA integrity_check').fetchone() != ('ok',):
                    raise ValueError('Backup integrity check failed')
        except BaseException:
            destination.unlink()
            raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    backup_database(Settings().data / 'jarvis.sqlite3', parser.parse_args().destination)
