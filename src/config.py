"""Read a YAML config. All experiment parameters live in configs/*.yaml; code takes them from here."""
import yaml


def load_config(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)
