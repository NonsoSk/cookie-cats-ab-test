"""Loading and validation of the raw experiment file."""

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass
from pathlib import Path

import pandas as pd

RAW_SHA256 = "5ab54d761fbddcd50de7b88e4eaf7837cba4569474f50c043a4d17ee342c46bd"

CONTROL = "gate_30"
TREATMENT = "gate_40"

EXPECTED_COLUMNS = {
    "userid": "int64",
    "version": "object",
    "sum_gamerounds": "int64",
    "retention_1": "bool",
    "retention_7": "bool",
}


class DataValidationError(ValueError):
    pass


@dataclass(frozen=True)
class ValidationReport:
    n_rows: int
    n_missing: int
    n_duplicate_users: int
    n_control: int
    n_treatment: int
    n_zero_rounds: int
    n_negative_rounds: int
    max_rounds: int
    second_max_rounds: int
    n_retained_d7_not_d1: int
    n_retained_zero_rounds: int

    def to_dict(self) -> dict:
        return asdict(self)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_raw(path: Path, verify_checksum: bool = True) -> pd.DataFrame:
    """Read the raw file, checking integrity and schema."""
    path = Path(path)
    if verify_checksum and sha256(path) != RAW_SHA256:
        raise DataValidationError(f"{path} does not match the recorded SHA-256.")

    df = pd.read_csv(path)
    if list(df.columns) != list(EXPECTED_COLUMNS):
        raise DataValidationError(f"Unexpected columns: {list(df.columns)}")
    for column, kind in EXPECTED_COLUMNS.items():
        actual = df[column].dtype
        is_text = kind == "object" and (
            pd.api.types.is_object_dtype(actual) or pd.api.types.is_string_dtype(actual)
        )
        if not is_text and str(actual) != kind:
            raise DataValidationError(f"Column {column!r} has dtype {actual}, expected {kind}.")
    return df


def validate(df: pd.DataFrame) -> ValidationReport:
    """Run the structural checks from the analysis plan.

    Raises on conditions that would invalidate the analysis. Conditions that only
    need to be reported are returned in the report.
    """
    n_missing = int(df.isna().sum().sum())
    if n_missing:
        raise DataValidationError(f"{n_missing} missing values.")

    n_duplicates = int(df["userid"].duplicated().sum())
    if n_duplicates:
        raise DataValidationError(f"{n_duplicates} duplicated userid values.")

    arms = set(df["version"].unique())
    if arms != {CONTROL, TREATMENT}:
        raise DataValidationError(f"Unexpected arm labels: {sorted(arms)}")

    rounds = df["sum_gamerounds"]
    n_negative = int((rounds < 0).sum())
    if n_negative:
        raise DataValidationError(f"{n_negative} negative values in sum_gamerounds.")

    top_two = rounds.nlargest(2).tolist()
    return ValidationReport(
        n_rows=len(df),
        n_missing=n_missing,
        n_duplicate_users=n_duplicates,
        n_control=int((df["version"] == CONTROL).sum()),
        n_treatment=int((df["version"] == TREATMENT).sum()),
        n_zero_rounds=int((rounds == 0).sum()),
        n_negative_rounds=n_negative,
        max_rounds=int(top_two[0]),
        second_max_rounds=int(top_two[1]),
        n_retained_d7_not_d1=int((df["retention_7"] & ~df["retention_1"]).sum()),
        n_retained_zero_rounds=int(((rounds == 0) & (df["retention_1"] | df["retention_7"])).sum()),
    )
