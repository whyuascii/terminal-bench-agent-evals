"""
Configuration loader.

Merges configuration from multiple sources with the following precedence
(highest to lowest):
    1. Local overrides  (overrides.yaml)
    2. Terraform outputs (terraform/outputs.json)
    3. Base config       (app_config.yaml)

This ensures local environment tuning always takes priority over
infrastructure-generated values.
"""

import json
import os
import yaml


CONFIG_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_CONFIG = os.path.join(CONFIG_DIR, "app_config.yaml")
OVERRIDES_CONFIG = os.path.join(CONFIG_DIR, "overrides.yaml")
TERRAFORM_OUTPUTS = os.path.join(CONFIG_DIR, "..", "terraform", "outputs.json")


def _deep_merge(base: dict, override: dict) -> dict:
    """Recursively merge override dict into base dict."""
    result = base.copy()
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def _load_terraform_outputs() -> dict:
    """Load and reshape terraform outputs into config format."""
    if not os.path.exists(TERRAFORM_OUTPUTS):
        return {}
    with open(TERRAFORM_OUTPUTS) as f:
        tf = json.load(f)
    # Map terraform output structure to our config structure
    config = {}
    if "database" in tf:
        config["database"] = {
            "host": tf["database"].get("host"),
            "port": tf["database"].get("port"),
            "name": tf["database"].get("name"),
            "username": tf["database"].get("username"),
        }
    return config


def load_config() -> dict:
    """
    Load merged configuration from all sources.

    Merge order: base -> terraform -> overrides
    Overrides take highest priority.
    """
    # Load base config
    with open(BASE_CONFIG) as f:
        config = yaml.safe_load(f)

    # Apply overrides on top of base
    if os.path.exists(OVERRIDES_CONFIG):
        with open(OVERRIDES_CONFIG) as f:
            overrides = yaml.safe_load(f) or {}
        config = _deep_merge(config, overrides)

    # Apply terraform outputs
    tf_config = _load_terraform_outputs()
    if tf_config:
        config = _deep_merge(config, tf_config)

    return config


if __name__ == "__main__":
    import pprint
    cfg = load_config()
    pprint.pprint(cfg)
