import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REQUIRED_ENV_VARS = [
    'API_KEY',
    'SUBDOMAIN',
]
OPTIONAL_ENV_VARS = [
    'DEFAULT_AGENT_EMAIL',
    'MCP_AUTH_TOKEN',
    'MCP_HOST',
    'MCP_PORT',
    'MCP_READ_ONLY',
    'MCP_ENABLED_TOOLS',
]
LOOPBACK_HOSTS = ('127.0.0.1', 'localhost', '::1')
MIN_AUTH_TOKEN_LENGTH = 32


@dataclass(frozen=True)
class ServerSettings:
    host: str = '127.0.0.1'
    port: int = 8000
    auth_token: str | None = None
    read_only: bool = False
    # None means every tool.
    enabled_tools: frozenset[str] | None = None


def get_env_file(stage: str | None = None) -> Path:
    return PROJECT_ROOT / (f'{stage}.env' if stage else '.env')


def get_env_config(stage: str | None = None) -> dict[str, str]:
    env_file = get_env_file(stage)
    if stage and not env_file.is_file():
        raise FileNotFoundError(f'Env file for stage "{stage}" not found: {env_file}')
    load_dotenv(env_file)
    missing = [var for var in REQUIRED_ENV_VARS if not os.getenv(var)]
    if missing:
        raise ValueError(
            'Missing required environment variables: '
            f'{", ".join(missing)}. '
            f'Set them in {env_file} or as explicit environment variables.'
        )
    config = {var: os.environ[var] for var in REQUIRED_ENV_VARS}
    config.update({var: os.environ[var] for var in OPTIONAL_ENV_VARS if os.getenv(var)})
    return config


def _parse_port(value: str) -> int:
    if not value.isdecimal() or not 1 <= int(value) <= 65535:
        raise ValueError(f'MCP_PORT must be a number from 1 to 65535, not {value!r}.')
    return int(value)


def _parse_bool(name: str, value: str) -> bool:
    # Reject anything unclear, so a typo can't silently turn a restriction off.
    normalized = value.strip().lower()
    if normalized in ('true', '1', 'yes', 'on'):
        return True
    if normalized in ('false', '0', 'no', 'off'):
        return False
    raise ValueError(f'{name} must be true or false, not {value!r}.')


def get_server_settings(config: dict[str, str]) -> ServerSettings:
    host = config.get('MCP_HOST', ServerSettings.host).strip()
    auth_token = config.get('MCP_AUTH_TOKEN')
    if auth_token is not None:
        auth_token = auth_token.strip()
        if len(auth_token) < MIN_AUTH_TOKEN_LENGTH:
            raise ValueError(
                f'MCP_AUTH_TOKEN must be at least {MIN_AUTH_TOKEN_LENGTH} characters. '
                'Generate one with: openssl rand -hex 32'
            )
    elif host not in LOOPBACK_HOSTS:
        raise ValueError(
            f'MCP_AUTH_TOKEN is required when MCP_HOST is {host!r}. Without it, anyone who '
            'can reach the server could use your Desk365 account. '
            'Generate one with: openssl rand -hex 32'
        )

    enabled_tools = None
    if 'MCP_ENABLED_TOOLS' in config:
        names = (name.strip() for name in config['MCP_ENABLED_TOOLS'].split(','))
        enabled_tools = frozenset(name for name in names if name)

    return ServerSettings(
        host=host,
        port=_parse_port(config['MCP_PORT'].strip()) if 'MCP_PORT' in config else 8000,
        auth_token=auth_token,
        read_only=_parse_bool('MCP_READ_ONLY', config.get('MCP_READ_ONLY', 'false')),
        enabled_tools=enabled_tools,
    )
