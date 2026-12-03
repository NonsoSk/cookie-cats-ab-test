import pandas as pd
import pytest

from abtest import data


def _frame(**overrides):
    base = {
        "userid": [1, 2, 3, 4],
        "version": ["gate_30", "gate_40", "gate_30", "gate_40"],
        "sum_gamerounds": [0, 12, 40, 7],
        "retention_1": [False, True, True, False],
        "retention_7": [False, False, True, True],
    }
    base.update(overrides)
    return pd.DataFrame(base)


def test_validate_counts():
    report = data.validate(_frame())
    assert report.n_rows == 4
    assert report.n_control == 2
    assert report.n_treatment == 2
    assert report.n_zero_rounds == 1
    assert report.max_rounds == 40
    assert report.second_max_rounds == 12
    assert report.n_retained_d7_not_d1 == 1
    assert report.n_retained_zero_rounds == 0


def test_validate_rejects_duplicate_users():
    with pytest.raises(data.DataValidationError, match="duplicated"):
        data.validate(_frame(userid=[1, 1, 3, 4]))


def test_validate_rejects_missing_values():
    with pytest.raises(data.DataValidationError, match="missing"):
        data.validate(_frame(sum_gamerounds=[0, None, 40, 7]))


def test_validate_rejects_unknown_arm():
    with pytest.raises(data.DataValidationError, match="arm labels"):
        data.validate(_frame(version=["gate_30", "gate_50", "gate_30", "gate_40"]))


def test_validate_rejects_negative_rounds():
    with pytest.raises(data.DataValidationError, match="negative"):
        data.validate(_frame(sum_gamerounds=[0, -1, 40, 7]))


def test_load_raw_rejects_wrong_checksum(tmp_path):
    path = tmp_path / "cookie_cats.csv"
    _frame().to_csv(path, index=False)
    with pytest.raises(data.DataValidationError, match="SHA-256"):
        data.load_raw(path)


def test_load_raw_round_trip_without_checksum(tmp_path):
    path = tmp_path / "cookie_cats.csv"
    _frame().to_csv(path, index=False)
    df = data.load_raw(path, verify_checksum=False)
    assert len(df) == 4
