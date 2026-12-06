"""Setup, duplicate guard and backup isolation."""
import asyncio
from pathlib import Path
from unittest.mock import patch
from custom_components.awtrix_blueprint_migrator.config_flow import (
    ConfigFlow, _user_schema, CONF_TARGET_AWTRIX_DEVICE, CONF_NAME_PREFIX, DEFAULT_NAME_PREFIX,
)
from custom_components.awtrix_blueprint_migrator.migration import _create_backup


def test_setup():
    flow = ConfigFlow()
    target = "a" * 32
    with patch.object(flow, "_async_current_entries", return_value=[]) as current, \
         patch.object(flow, "async_show_form", side_effect=lambda **kw: kw), \
         patch.object(flow, "async_create_entry", side_effect=lambda **kw: kw), \
         patch.object(flow, "async_abort", side_effect=lambda **kw: kw):
        form = asyncio.run(flow.async_step_user())
        data = form["data_schema"]({CONF_TARGET_AWTRIX_DEVICE: target})
        assert data[CONF_NAME_PREFIX] == DEFAULT_NAME_PREFIX
        assert _user_schema(target)({}) == data
        assert asyncio.run(flow.async_step_user(data))["data"] == data
        current.return_value = [object()]
        assert asyncio.run(flow.async_step_user())["reason"] == "single_instance_allowed"


def test_two_backups_in_one_second(tmp_path):
    source = tmp_path / "automations.yaml"
    with patch("custom_components.awtrix_blueprint_migrator.migration.datetime") as clock:
        clock.now.return_value.strftime.return_value = "20261206_130000"
        source.write_text("first")
        first = Path(_create_backup(str(source), str(tmp_path)))
        source.write_text("second")
        second = Path(_create_backup(str(source), str(tmp_path)))
    assert first.read_text() == "first"
    assert second.read_text() == "second"
