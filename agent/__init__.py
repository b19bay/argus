"""Argus: CoinGecko public API + Solana RPC, no API key."""

import os

__version__ = "0.1.0"


def load_dotenv():
    """Load KEY=VALUE lines from <repo>/.env into os.environ.

    Stdlib only, no dependency. Only sets variables that are not
    already present in the environment, skips blank lines and
    #-comments, and never prints or logs any value (the file may
    hold a real API key). Missing .env is fine: the agent runs
    keyless without it.
    """
    env_path = os.path.join(os.path.dirname(__file__), "..", ".env")
    try:
        with open(env_path, encoding="utf-8") as handle:
            lines = handle.readlines()
    except OSError:
        return
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip("\"'")
        if key and key not in os.environ:
            os.environ[key] = value


load_dotenv()
