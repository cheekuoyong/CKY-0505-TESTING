import os
import yaml
from pathlib import Path


def load_config(path: str = "config.yaml") -> dict:
    config_path = Path(path)
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")
    with open(config_path) as f:
        config = yaml.safe_load(f)

    # Override with env vars if set
    x_cfg = config.setdefault("api_keys", {}).setdefault("x", {})
    if os.getenv("X_BEARER_TOKEN"):
        x_cfg["bearer_token"] = os.getenv("X_BEARER_TOKEN")
    if os.getenv("X_API_KEY"):
        x_cfg["api_key"] = os.getenv("X_API_KEY")

    ig_cfg = config["api_keys"].setdefault("instagram", {})
    if os.getenv("IG_USERNAME"):
        ig_cfg["username"] = os.getenv("IG_USERNAME")
    if os.getenv("IG_PASSWORD"):
        ig_cfg["password"] = os.getenv("IG_PASSWORD")
    if os.getenv("IG_ACCESS_TOKEN"):
        ig_cfg["access_token"] = os.getenv("IG_ACCESS_TOKEN")

    th_cfg = config["api_keys"].setdefault("threads", {})
    if os.getenv("THREADS_ACCESS_TOKEN"):
        th_cfg["access_token"] = os.getenv("THREADS_ACCESS_TOKEN")

    return config
