
"""Unit and integration tests for scores.py."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from scores import (
    analyze_scores,
    clean_data,
    create_visualization,
    fetch_students,
    get_nested_value,
    main,
)


# ---------------------------------------------------------
# 1. Nested Key Extraction Tests
# ---------------------------------------------------------

def test_get_nested_value_resolves_flat_and_deep_paths():
    record = {
        "name": "Aarav",
        "profile": {
            "details": {"full_name": "Aarav Sharma"}
        },
        "scores": {"math": 92.5},
    }

    assert get_nested_value(record, "name") == "Aarav"
    assert get_nested_value(record, "profile.details.full_name") == "Aarav Sharma"
    assert get_nested_value(record, "scores.math") == 92.5
    assert get_nested_value(record, "profile.missing.key") is None


# ---------------------------------------------------------
# 2. Data Cleaning and Validation Tests
# ---------------------------------------------------------

def test_clean_data_filters_invalid_and_duplicate_records():
    raw_records = [
        {"name": "  Priya  ", "score": 88},
        {"name": "priya", "score": 95},
        {"name": "Rohan", "score": "91.5"},
        {"name": None, "score": 80},
        {"name": "Ananya", "score": True},
        {"name": "Kabir", "score": -10},
        {"name": "Meera", "score": float("nan")},
        {"name": "Vikram", "score": "invalid"},
        "not-a-dict",
    ]

    df = clean_data(
        raw_records,
        name_key="name",
        score_key="score",
    )

    assert len(df) == 2
    assert list(df["Student"]) == ["Rohan", "Priya"]
    assert list(df["Score"]) == [91.5, 88.0]


def test_clean_data_supports_nested_fields():
    raw_records = [
        {"student": {"name": "Neha"}, "exam": {"score": 76}},
        {"student": {"name": "Dev"}, "exam": {"score": 84}},
    ]

    df = clean_data(
        raw_records,
        name_key="student.name",
        score_key="exam.score",
    )

    assert list(df["Student"]) == ["Dev", "Neha"]
    assert list(df["Score"]) == [84.0, 76.0]


def test_clean_data_raises_when_no_valid_records_remain():
    raw_records = [
        {"name": "", "score": None},
        {"name": "Test", "score": -5},
    ]

    with pytest.raises(ValueError, match="No valid student records"):
        clean_data(raw_records, "name", "score")


# ---------------------------------------------------------
# 3. Statistical Analysis Tests
# ---------------------------------------------------------

def test_analyze_scores_computes_accurate_metrics():
    df = clean_data(
        [
            {"name": "S1", "score": 60},
            {"name": "S2", "score": 80},
            {"name": "S3", "score": 100},
        ],
        name_key="name",
        score_key="score",
    )

    stats = analyze_scores(df)

    assert stats["total"] == 3
    assert stats["average"] == pytest.approx(80.0)
    assert stats["median"] == pytest.approx(80.0)
    assert stats["highest"] == pytest.approx(100.0)
    assert stats["lowest"] == pytest.approx(60.0)
    assert stats["std_dev"] == pytest.approx(16.3299, rel=1e-3)
    assert stats["above_avg"] == 2


# ---------------------------------------------------------
# 4. API Fetching Tests (Mocked Network)
# ---------------------------------------------------------

@patch("scores.create_session")
def test_fetch_students_auto_detects_wrapper_key(mock_create_session):
    mock_session = MagicMock()
    mock_response = MagicMock()

    mock_response.json.return_value = {
        "status": "ok",
        "students": [
            {"name": "Aarav", "score": 90}
        ],
    }

    mock_session.get.return_value = mock_response
    mock_create_session.return_value.__enter__.return_value = mock_session

    records = fetch_students("https://example.com")

    assert len(records) == 1
    assert records[0]["name"] == "Aarav"
    assert records[0]["score"] == 90

    mock_session.get.assert_called_once_with(
        "https://example.com",
        timeout=15,
    )


@patch("scores.create_session")
def test_fetch_students_supports_custom_nested_data_key(mock_create_session):
    mock_session = MagicMock()
    mock_response = MagicMock()

    mock_response.json.return_value = {
        "payload": {
            "roster": [
                {"name": "Diya", "score": 94}
            ]
        }
    }

    mock_session.get.return_value = mock_response
    mock_create_session.return_value.__enter__.return_value = mock_session

    records = fetch_students(
        "https://example.com",
        data_key="payload.roster",
    )

    assert len(records) == 1
    assert records[0]["name"] == "Diya"


# ---------------------------------------------------------
# 5. Visualization Test
# ---------------------------------------------------------

def test_create_visualization_writes_non_empty_png(tmp_path: Path):
    df = clean_data(
        [
            {"name": "Aarav", "score": 92},
            {"name": "Diya", "score": 74},
        ],
        name_key="name",
        score_key="score",
    )

    stats = analyze_scores(df)
    chart_file = tmp_path / "charts" / "output.png"

    create_visualization(df, stats, chart_file)

    assert chart_file.exists()
    assert chart_file.stat().st_size > 0


# ---------------------------------------------------------
# 6. End-to-End CLI Integration Test
# ---------------------------------------------------------

@patch("scores.fetch_students")
def test_end_to_end_cli_execution(
    mock_fetch,
    tmp_path: Path,
    monkeypatch,
):
    mock_fetch.return_value = [
        {"name": "Aarav", "score": 85},
        {"name": "Diya", "score": 95},
    ]

    chart_out = tmp_path / "chart.png"
    csv_out = tmp_path / "cleaned.csv"

    monkeypatch.setattr(
        "sys.argv",
        [
            "scores.py",
            "--url",
            "https://example.com",
            "--output",
            str(chart_out),
            "--csv-output",
            str(csv_out),
        ],
    )

    exit_code = main()

    assert exit_code == 0
    assert chart_out.exists()
    assert chart_out.stat().st_size > 0
    assert csv_out.exists()

    result_df = pd.read_csv(csv_out)

    assert len(result_df) == 2
    assert list(result_df["Student"]) == ["Diya", "Aarav"]
    assert list(result_df["Score"]) == [95.0, 85.0]
