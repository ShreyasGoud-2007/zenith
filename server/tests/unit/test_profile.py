"""Unit tests for the read-only DuckDB data profiler."""

import hashlib
from pathlib import Path

from cli.profile import profile_raw_data


def test_profile_reads_csv_fixture_and_writes_all_fields(tmp_path: Path) -> None:
    """Profiler computes all required statistics from a CSV fixture without mutating raw files."""
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    csv_path = raw_dir / "sample_sales_stock.csv"
    csv_content = (
        "date,store_id,sku_id,units_sold,on_hand,on_promo,unit_price,category,store_format\n"
        "2026-01-01,S1,SKU1,4,10,1,49.5,Dairy,Urban\n"
        "2026-01-02,S1,SKU1,0,10,0,49.5,Dairy,Urban\n"
        "2026-01-02,S1,SKU1,0,10,0,49.5,Dairy,Urban\n"
        "2026-01-03,S2,SKU2,-1,0,0,19.0,Snacks,Express\n"
    )
    csv_path.write_bytes(csv_content.encode("utf-8"))
    expected_sha = hashlib.sha256(csv_path.read_bytes()).hexdigest()

    output_path = tmp_path / "reports" / "data_profile.md"
    result_path = profile_raw_data(raw_dir, output_path)

    assert result_path == output_path
    text = output_path.read_text(encoding="utf-8")
    assert "VERIFIED" in text
    assert "sample_sales_stock.csv" in text
    assert expected_sha in text
    assert "**Row count:** 4" in text
    assert "**Date range:** 2026-01-01 to 2026-01-03" in text
    assert "**Stores:** 2" in text
    assert "**SKUs:** 2" in text
    assert "**Zero-sale rows:** 2" in text
    assert "**Duplicate key rows:** 1" in text
    assert "`units_sold`: 1" in text
    assert "**Share of rows with stock = 0:** 25.0000%" in text
    assert "**Promotion coverage:** 25.0000%" in text
    assert "**Price column present:** Yes" in text
    assert "**Category column present:** Yes" in text
    assert "**Location/shelf column present:** No" in text
    assert "`store_format` (2)" in text
    assert csv_path.read_text(encoding="utf-8") == csv_content


def test_profile_handles_empty_raw_dir_provisionally(tmp_path: Path) -> None:
    """Profiler writes a PROVISIONAL report when data/raw/ contains no data files."""
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    (raw_dir / ".gitkeep").write_text("", encoding="utf-8")

    output_path = tmp_path / "reports" / "data_profile.md"
    profile_raw_data(raw_dir, output_path, tmp_path / "missing_problem_statement.md")

    text = output_path.read_text(encoding="utf-8")
    assert "PROVISIONAL" in text
    assert "UNKNOWN" in text
    assert "800 SKUs" in text


def test_profile_detects_on_hand_eod_as_stock_col(tmp_path: Path) -> None:
    """Profiler recognises `on_hand_eod` as the stock column and computes stock distribution."""
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    csv_path = raw_dir / "sales_with_eod.csv"
    csv_path.write_text(
        "date,store_id,sku_id,units_sold,on_hand_eod,on_promo\n"
        "2026-01-01,S1,SKU1,3,0,0\n"
        "2026-01-02,S1,SKU1,1,5,1\n"
        "2026-01-03,S1,SKU2,0,12,0\n",
        encoding="utf-8",
    )

    output_path = tmp_path / "reports" / "data_profile.md"
    profile_raw_data(raw_dir, output_path)

    text = output_path.read_text(encoding="utf-8")
    assert "**Stock distribution:**" in text
    assert "UNKNOWN (no stock column detected)" not in text
