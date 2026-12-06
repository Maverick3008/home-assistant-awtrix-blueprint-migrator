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


def test_action_lifecycle():
    from types import SimpleNamespace
    from unittest.mock import Mock, AsyncMock
    import pytest
    from homeassistant.config_entries import ConfigEntryState
    from homeassistant.exceptions import ServiceValidationError
    from custom_components import awtrix_blueprint_migrator as app

    async def run():
        hass = Mock()
        hass.config_entries.async_entries.return_value = []
        with patch.object(app, "_build_migrate_schema", return_value=None), \
             patch.object(app.migration, "async_migrate", new_callable=AsyncMock) as migrate, \
             patch.object(app.migration, "async_notify_result", new_callable=AsyncMock):
            assert await app.async_setup(hass, {})
            handle = hass.services.async_register.call_args.args[2]
            call = SimpleNamespace(data={app.CONF_AUTOMATIONS: ["automation.test"],
                app.CONF_DRY_RUN: True, app.CONF_DISABLE_ORIGINALS: False,
                app.CONF_SKIP_EXISTING: True})
            with pytest.raises(ServiceValidationError):
                await handle(call)
            migrate.assert_not_awaited()
            entry = SimpleNamespace(state=ConfigEntryState.LOADED,
                data={app.CONF_TARGET_AWTRIX_DEVICE: "new"}, runtime_data=asyncio.Lock())
            hass.config_entries.async_entries.return_value = [entry]
            await handle(call)
            assert migrate.await_args.kwargs["target_awtrix_device"] == "new"
            async with entry.runtime_data:
                assert not await app.async_unload_entry(hass, entry)
            assert await app.async_unload_entry(hass, entry)
            hass.services.async_register.assert_called_once()
    asyncio.run(run())
