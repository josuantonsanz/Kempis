import json
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

import pytest
import yaml

from imitatio.core.quota import (
    QuotaExceeded,
    check_quota,
    local_date_at,
    quota_status,
    record_usage,
)

DAY = date(2026, 12, 28)
MADRID = ZoneInfo("Europe/Madrid")


def _write_models(
    root,
    limit=10_000_000,
    ledger="logs/api_usage.jsonl",
    timezone_name="UTC",
    includes=("input", "output"),
):
    (root / "config").mkdir(parents=True, exist_ok=True)
    (root / "config" / "models.yaml").write_text(
        yaml.safe_dump(
            {
                "providers": {
                    "openai": {
                        "quota": {
                            "window": "daily",
                            "unit": "tokens",
                            "includes": list(includes),
                            "limit": limit,
                            "enforcement": "hard",
                            "reset_local_time": "24:00",
                            "timezone": timezone_name,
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
    # Respuestas del responsable a Q-06 (2026-12-28)
    assert status.timezone == "Europe/Madrid"
    assert status.includes == ("input", "output")


def test_real_config_today_is_computed_in_madrid_timezone(project_root):
    # 2026-12-20 23:30 UTC = 2026-12-21 00:30 en Madrid -> ya es el día siguiente.
    # Se elige una fecha histórica sin consumo para que la prueba no dependa del
    # libro real de gasto acumulado durante el desarrollo del proyecto.
    instant = datetime(2026, 12, 20, 23, 30, tzinfo=timezone.utc)
    status = quota_status(project_root, "openai", now=instant)
    assert local_date_at(instant, MADRID) == date(2026, 12, 21)
    assert status.used_today == 0  # sin consumo en esa fecha


def test_local_date_resets_at_madrid_midnight():
    before = datetime(2026, 12, 28, 22, 59, tzinfo=timezone.utc)  # 23:59 Madrid
    after = datetime(2026, 12, 28, 23, 0, tzinfo=timezone.utc)    # 00:00 Madrid
    assert local_date_at(before, MADRID) == date(2026, 12, 28)
    assert local_date_at(after, MADRID) == date(2026, 12, 29)


def test_record_usage_counts_input_plus_output_in_configured_timezone(tmp_path):
    _write_models(tmp_path, limit=1_000, timezone_name="Europe/Madrid")
    # 23:30 UTC del día 28 = 00:30 del día 29 en Madrid
    instant = datetime(2026, 12, 28, 23, 30, tzinfo=timezone.utc)
    entry = record_usage(
        tmp_path,
        model="gpt-5.6-terra",
        input_tokens=120,
        output_tokens=30,
        run_id="run-test",
        now=instant,
    )
    assert entry["date"] == "2026-12-29"
    assert entry["total_tokens"] == 150
    assert entry["timezone"] == "Europe/Madrid"

    # Consumo del día 28 (hora de Madrid) no incluye la entrada del día 29
    assert quota_status(tmp_path, day=date(2026, 12, 28)).used_today == 0
    status = quota_status(tmp_path, day=date(2026, 12, 29))
    assert status.used_today == 150
    assert status.remaining == 850
    check_quota(tmp_path, 850, day=date(2026, 12, 29))
    with pytest.raises(QuotaExceeded):
        check_quota(tmp_path, 851, day=date(2026, 12, 29))


def test_record_usage_rejects_negative_tokens(tmp_path):
    _write_models(tmp_path)
    with pytest.raises(ValueError):
        record_usage(
            tmp_path,
            model="gpt-5.6-terra",
            input_tokens=-1,
            output_tokens=10,
            run_id="run-test",
        )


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
