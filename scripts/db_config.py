"""Database connection settings shared by the data scripts.

Credentials are never hard-coded: they are read from environment variables
(AIS_DB_USER / AIS_DB_PASSWORD) or from config/local.env, which is ignored
by git.  See config/local.env.example for the expected format.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_DIR = os.path.join(ROOT, 'config')


def _read_env_file(path):
    values = {}
    if not os.path.exists(path):
        return values
    with open(path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            key, value = line.split('=', 1)
            values.setdefault(key.strip(), value.strip())
    return values


def load_env():
    values = {}
    for name in ('local.env', 'local.env.example'):
        for k, v in _read_env_file(os.path.join(CONFIG_DIR, name)).items():
            values.setdefault(k, v)
    return values


def db_user():
    return os.environ.get('AIS_DB_USER') or load_env().get('AIS_DB_USER', 'ais_app')


def db_password():
    return os.environ.get('AIS_DB_PASSWORD') or load_env().get('AIS_DB_PASSWORD', '')


def mysql_exe():
    """Path of the mysql client; override with AIS_MYSQL_BIN if installed elsewhere."""
    return os.environ.get('AIS_MYSQL_BIN') or r'C:\AISDB\mysql\bin\mysql.exe'


def mysql_env():
    """Environment for child mysql processes, with MYSQL_PWD injected."""
    env = dict(os.environ)
    password = db_password()
    if password:
        env['MYSQL_PWD'] = password
    return env
