import tempfile

from iometer_emulator.energy_store import EnergyStore


def test_import_accumulates_in_wh():
    with tempfile.TemporaryDirectory() as tmp:
        store = EnergyStore(tmp)
        energy = store.accumulate("METER1", power_w=3600.0, elapsed_seconds=1.0)
        assert energy.in_wh == 1.0
        assert energy.out_wh == 0.0


def test_export_accumulates_out_wh():
    with tempfile.TemporaryDirectory() as tmp:
        store = EnergyStore(tmp)
        energy = store.accumulate("METER1", power_w=-3600.0, elapsed_seconds=1.0)
        assert energy.out_wh == 1.0
        assert energy.in_wh == 0.0


def test_persists_across_instances():
    with tempfile.TemporaryDirectory() as tmp:
        store1 = EnergyStore(tmp)
        store1.accumulate("METER1", power_w=3600.0, elapsed_seconds=2.0)

        store2 = EnergyStore(tmp)
        energy = store2.get("METER1")
        assert energy.in_wh == 2.0


def test_meters_are_independent():
    with tempfile.TemporaryDirectory() as tmp:
        store = EnergyStore(tmp)
        store.accumulate("METER1", power_w=3600.0, elapsed_seconds=1.0)
        store.accumulate("METER2", power_w=-3600.0, elapsed_seconds=1.0)
        assert store.get("METER1").in_wh == 1.0
        assert store.get("METER1").out_wh == 0.0
        assert store.get("METER2").in_wh == 0.0
        assert store.get("METER2").out_wh == 1.0
