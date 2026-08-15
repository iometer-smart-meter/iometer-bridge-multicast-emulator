from iometer_emulator.config import EmulatorConfig, METER_TYPE_SINGLE, METER_TYPE_THREE
from iometer_emulator.energy_store import MeterEnergy
from iometer_emulator.meter import (
    OBIS_ENERGY_IN_TOTAL,
    OBIS_ENERGY_OUT_TOTAL,
    OBIS_POWER_L1,
    OBIS_POWER_L2,
    OBIS_POWER_L3,
    OBIS_POWER_NET,
    build_reading_message,
)


def _obis_values(message):
    return {r["obis"]: r["value"] for r in message["meter"]["reading"]["registers"]}


def test_single_phase_reading_has_net_power_and_energy_in():
    config = EmulatorConfig(meter_type=METER_TYPE_SINGLE, power_w=500.0)
    energy = MeterEnergy(in_wh=100.0, out_wh=0.0)
    message = build_reading_message(config, energy)

    assert message["__typename"] == "iometer.reading.v1"
    assert message["meter"]["number"] == config.meter_number
    values = _obis_values(message)
    assert values[OBIS_POWER_NET] == 500.0
    assert values[OBIS_ENERGY_IN_TOTAL] == 100
    assert OBIS_ENERGY_OUT_TOTAL not in values
    assert OBIS_POWER_L1 not in values


def test_energy_out_included_once_export_has_occurred():
    config = EmulatorConfig(power_w=-200.0)
    energy = MeterEnergy(in_wh=0.0, out_wh=50.0)
    values = _obis_values(build_reading_message(config, energy))
    assert values[OBIS_ENERGY_OUT_TOTAL] == 50


def test_three_phase_reading_includes_per_phase_power():
    config = EmulatorConfig(meter_type=METER_TYPE_THREE, power_w=300.0)
    energy = MeterEnergy()
    values = _obis_values(build_reading_message(config, energy))
    assert values[OBIS_POWER_L1] == 100.0
    assert values[OBIS_POWER_L2] == 100.0
    assert values[OBIS_POWER_L3] == 100.0


def test_missing_pin_omits_power_and_degrades_energy_resolution():
    config = EmulatorConfig(power_w=500.0, pin_status="missing")
    energy = MeterEnergy(in_wh=1234.0, out_wh=0.0)
    values = _obis_values(build_reading_message(config, energy))
    assert OBIS_POWER_NET not in values
    assert values[OBIS_ENERGY_IN_TOTAL] == 1000


def test_pending_pin_also_degrades_reading():
    config = EmulatorConfig(power_w=500.0, pin_status="pending")
    energy = MeterEnergy(in_wh=1234.0, out_wh=0.0)
    values = _obis_values(build_reading_message(config, energy))
    assert OBIS_POWER_NET not in values
    assert values[OBIS_ENERGY_IN_TOTAL] == 1000


def test_missing_pin_omits_phase_power_for_three_phase():
    config = EmulatorConfig(meter_type=METER_TYPE_THREE, power_w=300.0, pin_status="missing")
    energy = MeterEnergy()
    values = _obis_values(build_reading_message(config, energy))
    assert OBIS_POWER_L1 not in values
    assert OBIS_POWER_L2 not in values
    assert OBIS_POWER_L3 not in values


def test_entered_pin_keeps_full_resolution():
    config = EmulatorConfig(power_w=500.0, pin_status="entered")
    energy = MeterEnergy(in_wh=1234.0, out_wh=0.0)
    values = _obis_values(build_reading_message(config, energy))
    assert values[OBIS_POWER_NET] == 500.0
    assert values[OBIS_ENERGY_IN_TOTAL] == 1234
