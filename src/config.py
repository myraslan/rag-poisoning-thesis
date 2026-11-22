"""Read a YAML config. All experiment parameters live in configs/*.yaml; code takes them from here."""
import yaml


def load_config(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_run_config(path):
    """A final-protocol config, optionally with `base: <file>`: the base file is read first and every top-level key
    of `path` REPLACES the base's key of the same name (one level, no deep merge, no chains). Returns (cfg, files):
    the merged config (with `base` kept as a record) and the list of files read, base first."""
    cfg = load_config(path)
    files = [str(path)]
    if "base" in cfg:
        base = load_config(cfg["base"])
        if "base" in base:
            raise ValueError("a base config cannot have a base itself")
        base.update(cfg)
        files.insert(0, str(cfg["base"]))
        cfg = base
    return cfg, files
