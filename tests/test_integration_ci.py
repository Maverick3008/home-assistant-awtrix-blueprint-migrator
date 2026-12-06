"""Integration checks against the installed Home Assistant version."""
import importlib
import json
from pathlib import Path


def test_integration():
    root = Path("custom_components/awtrix_blueprint_migrator")
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["domain"] == root.name
    assert manifest["version"] and manifest["name"]
    for path in root.rglob("*.json"):
        json.loads(path.read_text(encoding="utf-8"))
    package = "custom_components." + root.name
    integration = importlib.import_module(package)
    assert callable(integration.async_setup_entry)
    if manifest.get("config_flow"):
        flow = importlib.import_module(package + ".config_flow")
        assert any(hasattr(cls, "async_step_user") for cls in vars(flow).values() if isinstance(cls, type))
    for platform in ("sensor", "binary_sensor", "switch", "button", "number", "select"):
        if (root / (platform + ".py")).is_file():
            importlib.import_module(package + "." + platform)


def test_app_names_are_safe_for_awtrix():
    from custom_components.awtrix_blueprint_migrator.migration import _normalize_app_name as normalize

    assert normalize(" Küche Süd! ") == "kuechesued"
    assert normalize("!?") == "awtrixapp"
    assert normalize("A" * 50) == "a" * 32
    assert normalize("PV_kW-1") == "pv_kw-1"
