from iometer_emulator.config import EmulatorConfig


def test_limit_interval_ignored_without_power_save():
    config = EmulatorConfig(reading_interval="realtime", limit_reading_interval="10s")
    assert config.power_save_enabled is False
    assert config.sample_period_seconds == 1


def test_limit_interval_applied_with_power_save():
    config = EmulatorConfig(
        reading_interval="realtime", limit_reading_interval="10s", power_save_enabled=True
    )
    assert config.sample_period_seconds == 10


def test_limit_interval_3s_applied_with_power_save():
    config = EmulatorConfig(
        reading_interval="realtime", limit_reading_interval="3s", power_save_enabled=True
    )
    assert config.sample_period_seconds == 3


def test_1min_interval_ignores_limit_interval_regardless_of_power_save():
    config = EmulatorConfig(
        reading_interval="1min", limit_reading_interval="10s", power_save_enabled=True
    )
    assert config.sample_period_seconds == 60
