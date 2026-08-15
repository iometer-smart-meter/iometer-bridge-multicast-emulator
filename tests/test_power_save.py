from iometer_emulator.energy_store import MeterEnergy
from iometer_emulator.power_save import PowerSaveGate, FORCE_SEND_INTERVAL_SECONDS


def test_first_sample_always_sends():
    gate = PowerSaveGate()
    assert gate.should_send(100.0, MeterEnergy(), now=0.0) is True


def test_small_change_does_not_send():
    gate = PowerSaveGate()
    gate.record_sent(100.0, MeterEnergy(in_wh=10.0), now=0.0)
    assert gate.should_send(105.0, MeterEnergy(in_wh=10.0), now=1.0) is False


def test_power_change_above_threshold_sends():
    gate = PowerSaveGate()
    gate.record_sent(100.0, MeterEnergy(in_wh=10.0), now=0.0)
    assert gate.should_send(111.0, MeterEnergy(in_wh=10.0), now=1.0) is True


def test_energy_change_above_threshold_sends():
    gate = PowerSaveGate()
    gate.record_sent(100.0, MeterEnergy(in_wh=10.0), now=0.0)
    assert gate.should_send(100.0, MeterEnergy(in_wh=111.0), now=1.0) is True


def test_forced_send_after_15_minutes():
    gate = PowerSaveGate()
    gate.record_sent(100.0, MeterEnergy(in_wh=10.0), now=0.0)
    assert gate.should_send(100.0, MeterEnergy(in_wh=10.0), now=FORCE_SEND_INTERVAL_SECONDS) is True
