import pytest

from iometer_emulator.commands import CommandError, CommandProcessor, QuitRequested
from iometer_emulator.config import EmulatorConfig


def test_set_power():
    config = EmulatorConfig()
    proc = CommandProcessor(config)
    proc.process("set power=-250")
    assert config.power_w == -250.0


def test_set_meter_type_invalid_raises():
    config = EmulatorConfig()
    proc = CommandProcessor(config)
    with pytest.raises(CommandError):
        proc.process("set meter_type=weird")


def test_powersave_rejected_with_15min_interval():
    config = EmulatorConfig(reading_interval="15min")
    proc = CommandProcessor(config)
    with pytest.raises(ValueError):
        proc.process("powersave on")
    assert config.power_save_enabled is False


def test_fault_core_bridge_lost():
    config = EmulatorConfig()
    proc = CommandProcessor(config)
    proc.process("fault core_bridge=lost")
    assert config.core_bridge_connected is False
    assert config.readings_flowing is False


def test_fault_pin_missing_degrades_but_does_not_stop_readings():
    config = EmulatorConfig()
    proc = CommandProcessor(config)
    proc.process("fault pin=missing")
    assert config.readings_flowing is True
    assert config.full_resolution is False


def test_fault_attachment_detached_stops_readings():
    config = EmulatorConfig()
    proc = CommandProcessor(config)
    proc.process("fault attachment=detached")
    assert config.readings_flowing is False


def test_quit_raises():
    config = EmulatorConfig()
    proc = CommandProcessor(config)
    with pytest.raises(QuitRequested):
        proc.process("quit")


def test_blank_and_comment_lines_are_noop():
    config = EmulatorConfig()
    proc = CommandProcessor(config)
    assert proc.process("") == ""
    assert proc.process("   ") == ""
    assert proc.process("# a comment") == ""
