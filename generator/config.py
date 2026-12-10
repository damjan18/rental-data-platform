from pathlib import Path

import yaml

CONFIG_PATH = Path(__file__).parent / "config.yaml"
SHARE_GROUPS = ["channels", "unit_types", "guest_countries"]


def load_config(path=CONFIG_PATH):
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    validate(cfg)
    return cfg


def _check_total(name, total):
    if abs(total - 1.0) > 0.001:
        raise ValueError(f"{name} sums to {total:.3f}, expected 1.0")


def validate(cfg):
    for group in SHARE_GROUPS:
        _check_total(group, sum(v["share"] for v in cfg[group].values()))
    _check_total("owners.package_mix", sum(cfg["owners"]["package_mix"].values()))

    units_by_owner = sum(int(k) * v for k, v in cfg["owners"]["units_per_owner"].items())
    units_by_area = sum(n["units"] for n in cfg["neighborhoods"].values())
    if units_by_owner != units_by_area:
        raise ValueError(f"owners have {units_by_owner} units, neighborhoods have {units_by_area}")

    if len(cfg["seasonality"]) != 12:
        raise ValueError("seasonality must have 12 values")