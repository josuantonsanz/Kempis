import json
from datetime import date

import pytest
import yaml

from imitatio.core.quota import QuotaExceeded, check_quota, quota_status

DAY = date(2026, 12, 28)


def _write_models(root, limit=10_000_000, ledger="logs/api_usage.jsonl"):
    (root / "config").mkdir(parents=True, exist_ok=True)
    (root / "config" / "models.yaml").write_text(
        yaml.safe_dump(
            {
                "providers": {
                    "openai": {
                        "quota": {
                            "window": "daily",
                            "unit": "tokens",
                            "limit": limit,
                            "enforcement": "hard",
                        }
                    }
                },
                "execution_policy": {"logging": {"usage_ledger": ledger}},
            }
        ),
        encoding="utf-8",
    )


def test_real_config_has_hard_daily_quota_of_10m(project_root):
    status = quota_status(project_root, "openai", day=DAY)
    assert status.limit == 10_000_000
    assert status.enforcement == "hard"
    assert status.window == "daily"
    assert status.unit == "tokens"


def test_quota_counts_only_requested_day_and_blocks_excess(tmp_path):
    _write_models(tmp_path, limit=100)
    check_quota(tmp_path, 60, day=DAY)  # sin consumo previo

    ledger = tmp_path / "logs" / "api_usage.jsonl"
    ledger.parent.mkdir(parents=True, exist_ok=True)
    entries = [
        {"date": "2026-12-28", "total_tokens": 70, "run_id": "run-1"},
        {"date": "2026-12-27", "total_tokens": 500, "run_id": "run-0"},
    ]
    ledger.write_text("\n".join(json.dumps(e) for e in entries) + "\n", encoding="utf-8")

    status = quota_status(tmp_path, "openai", day=DAY)
    assert status.used_today == 70
    assert status.remaining == 30
    check_quota(tmp_path, 30, day=DAY)
    with pytest.raises(QuotaExceeded):
        check_quota(tmp_path, 31, day=DAY)


def test_quota_blocks_when_already_exceeded(tmp_path):
    _write_models(tmp_path, limit=10)
    ledger = tmp_path / "logs" / "api_usage.jsonl"
    ledger.parent.mkdir(parents=True, exist_ok=True)
    ledger.write_text(
        json.dumps({"date": "2026-12-28", "total_tokens": 11}) + "\n", encoding="utf-8"
    )
    status = quota_status(tmp_path, "openai", day=DAY)
    assert status.exceeded and status.remaining == 0
    with pytest.raises(QuotaExceeded):
        check_quota(tmp_path, 0, day=DAY)
