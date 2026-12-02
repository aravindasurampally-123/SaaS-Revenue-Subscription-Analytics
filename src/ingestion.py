"""Data ingestion helpers for loading raw SaaS CSV datasets.

All raw files under ``data/raw/`` are treated as immutable source inputs.
"""

from pathlib import Path
from typing import Dict
import pandas as pd

REQUIRED_FILES = {
    "customers": "customers.csv",
    "subscriptions": "subscriptions.csv",
    "subscription_events": "subscription_events.csv",
    "payments": "payments.csv",
    "marketing_spend": "marketing_spend.csv",
}


def load_raw_datasets(raw_dir: Path | str) -> Dict[str, pd.DataFrame]:
    """Load all five raw CSV datasets with parsed date columns.

    Parameters
    ----------
    raw_dir:
        Path to the ``data/raw`` directory.

    Returns
    -------
    dict[str, pd.DataFrame]
        Mapping of dataset name to raw DataFrame.
    """
    raw_path = Path(raw_dir)
    missing = [
        filename
        for filename in REQUIRED_FILES.values()
        if not (raw_path / filename).exists()
    ]
    if missing:
        raise FileNotFoundError(
            f"Missing required raw dataset(s) in {raw_path}: {', '.join(missing)}"
        )

    customers = pd.read_csv(raw_path / "customers.csv")
    customers["signup_date"] = pd.to_datetime(customers["signup_date"], errors="coerce")

    subscriptions = pd.read_csv(raw_path / "subscriptions.csv")
    subscriptions["start_date"] = pd.to_datetime(
        subscriptions["start_date"], errors="coerce"
    )
    subscriptions["end_date"] = pd.to_datetime(
        subscriptions["end_date"], errors="coerce"
    )

    events = pd.read_csv(raw_path / "subscription_events.csv")
    events["event_date"] = pd.to_datetime(events["event_date"], errors="coerce")

    payments = pd.read_csv(raw_path / "payments.csv")
    payments["payment_date"] = pd.to_datetime(
        payments["payment_date"], errors="coerce"
    )

    marketing_spend = pd.read_csv(raw_path / "marketing_spend.csv")
    marketing_spend["month"] = pd.to_datetime(
        marketing_spend["month"], errors="coerce"
    )

    return {
        "customers": customers,
        "subscriptions": subscriptions,
        "subscription_events": events,
        "payments": payments,
        "marketing_spend": marketing_spend,
    }
