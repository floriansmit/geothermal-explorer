import json
from pathlib import Path

import numpy as np

from decode3d.processing import first_pass


ROOT = Path(__file__).resolve().parents[1]


def test_reservoir_contract_and_depth_sign(tmp_path, monkeypatch):
    config = json.loads((ROOT / "config" / "reservoirs.json").read_text())
    spec = next(item for item in config["reservoirs"] if item["id"] == "gassum")
    (tmp_path / spec["top_horizon"]).write_text("550000 6270000 -1800\n")
    (tmp_path / spec["base_horizon"]).write_text("550000 6270000 -1900\n")
    monkeypatch.setattr(first_pass, "SOURCE", tmp_path)

    ds = first_pass.build_dataset(
        spec, config, np.array([550000.0]), np.array([6270000.0])
    )
    assert ds.top_depth.item() > 0
    assert ds.base_depth.item() >= ds.top_depth.item()
    assert ds.thickness_mean.item() >= 0
    assert "Pressure Space Gassum sand calibration" in ds.attrs["property_source"]


def test_gassum_uses_pressure_space_depth_and_permeability_trends():
    config = json.loads((ROOT / "config" / "reservoirs.json").read_text())
    spec = next(item for item in config["reservoirs"] if item["id"] == "gassum")
    depths = np.array([[1500.0, 2000.0, 2500.0]])
    x = np.array([[0.0, 1000.0, 2000.0]])
    y = np.zeros_like(x)

    porosity, _, permeability, _ = first_pass._property_fields(spec, depths, x, y, [])

    expected_porosity = np.clip(
        0.38608518 - 0.0000796026 * depths,
        0.12,
        0.30,
    )
    expected_permeability = np.clip(
        10.0 ** (-0.24105203 + 11.54564195 * expected_porosity),
        10.0,
        2000.0,
    )
    np.testing.assert_allclose(porosity, expected_porosity)
    np.testing.assert_allclose(permeability, expected_permeability)
    assert np.all(np.diff(porosity[0]) < 0)
    assert np.all(np.diff(permeability[0]) < 0)
