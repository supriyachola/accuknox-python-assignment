"""
AccuKnox Assignment - Task 2
Student Test Score Analysis & Visualization Pipeline
"""

import argparse
import logging
import sys
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


def create_session() -> requests.Session:
    """Create an HTTP session with exponential backoff retries."""
    session = requests.Session()
    retry_strategy = Retry(
        total=3,
        backoff_factor=0.5,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
    )
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


def get_nested_value(record: dict[str, Any], key_path: str) -> Any:
    """Safely retrieve values using dot-notation (e.g., 'student.profile.name')."""
    current: Any = record
    for part in key_path.split("."):
        if isinstance(current, dict) and part in current:
            current = current[part]
        else:
            return None
    return current


def fetch_students(url: str, data_key: str | None = None) -> list[dict[str, Any]]:
    """Fetch student records from a REST API endpoint."""
    logger.info("Fetching student data from %s", url)

    with create_session() as session:
        response = session.get(url, timeout=15)
        response.raise_for_status()
        payload = response.json()

    if isinstance(payload, list):
        records = payload
    elif isinstance(payload, dict):
        if data_key:
            records = get_nested_value(payload, data_key)
        else:
            # Auto-detect common wrapper keys
            records = next(
                (payload[k] for k in ("students", "users", "results", "data") if isinstance(payload.get(k), list)),
                None,
            )
        if not isinstance(records, list):
            raise ValueError("Could not locate a list of student records in the API response.")
    else:
        raise ValueError("Unexpected API response format; expected JSON object or array.")

    logger.info("Retrieved %d raw records.", len(records))
    return records


def clean_data(records: list[dict[str, Any]], name_key: str, score_key: str) -> pd.DataFrame:
    """Validate, deduplicate, and normalize student records into a DataFrame."""
    valid_records: list[dict[str, Any]] = []
    seen_names: set[str] = set()

    for idx, record in enumerate(records, start=1):
        if not isinstance(record, dict):
            logger.warning("Row %d skipped: expected JSON object.", idx)
            continue

        raw_name = get_nested_value(record, name_key)
        name = raw_name.strip() if isinstance(raw_name, str) else ""

        raw_score = get_nested_value(record, score_key)
        if isinstance(raw_score, bool) or raw_score is None:
            logger.warning("Row %d skipped (%s): missing or boolean score.", idx, name or "Unknown")
            continue

        try:
            score = float(raw_score)
        except (TypeError, ValueError):
            logger.warning("Row %d skipped (%s): non-numeric score '%s'.", idx, name or "Unknown", raw_score)
            continue

        if not name or not np.isfinite(score) or score < 0:
            logger.warning("Row %d skipped: invalid name or negative/non-finite score.", idx)
            continue

        normalized_key = name.casefold()
        if normalized_key in seen_names:
            logger.warning("Row %d skipped: duplicate student '%s'.", idx, name)
            continue

        seen_names.add(normalized_key)
        valid_records.append({"Student": name, "Score": round(score, 2)})

    if not valid_records:
        raise ValueError("No valid student records remained after validation.")

    return pd.DataFrame(valid_records).sort_values(by="Score", ascending=False).reset_index(drop=True)


def analyze_scores(df: pd.DataFrame) -> dict[str, float | int]:
    """Compute summary statistics and pass metrics."""
    scores = df["Score"]
    avg = float(scores.mean())
    above_avg_count = int((scores >= avg).sum())

    return {
        "total": len(df),
        "average": avg,
        "median": float(scores.median()),
        "highest": float(scores.max()),
        "lowest": float(scores.min()),
        "std_dev": float(scores.std(ddof=0)),
        "above_avg": above_avg_count,
    }


def display_results(df: pd.DataFrame, stats: dict[str, float | int]) -> None:
    """Print a clean, readable report to the console."""
    df_display = df.copy()
    df_display["Status"] = np.where(df_display["Score"] >= stats["average"], "Above Avg", "Below Avg")

    print("\n" + "=" * 54)
    print("             STUDENT TEST SCORE REPORT")
    print("=" * 54)
    print(df_display.to_string(index=False))
    print("-" * 54)
    print(f"Total Students       : {stats['total']}")
    print(f"Average Score        : {stats['average']:.2f}")
    print(f"Median Score         : {stats['median']:.2f}")
    print(f"Highest Score        : {stats['highest']:.2f}")
    print(f"Lowest Score         : {stats['lowest']:.2f}")
    print(f"Standard Deviation   : {stats['std_dev']:.2f}")
    print(f"At / Above Average   : {stats['above_avg']} / {stats['total']}")
    print("=" * 54 + "\n")


def create_visualization(df: pd.DataFrame, stats: dict[str, float | int], output_path: Path) -> None:
    """Generate a high-DPI bar chart highlighting scores relative to the class average."""
    avg = float(stats["average"])
    colors = ["#2E86AB" if score >= avg else "#E07A5F" for score in df["Score"]]

    fig, ax = plt.subplots(figsize=(11, 6))
    bars = ax.bar(df["Student"], df["Score"], color=colors, edgecolor="#222222", linewidth=0.8, alpha=0.9)

    ax.bar_label(bars, fmt="%.1f", padding=4, fontsize=9, fontweight="medium")

    ax.axhline(
        avg,
        color="#D62828",
        linestyle="--",
        linewidth=2,
        label=f"Class Average ({avg:.2f})",
    )

    # Custom legend entries for color coding
    from matplotlib.patches import Patch
    legend_elements = [
        ax.get_lines()[0],
        Patch(facecolor="#2E86AB", edgecolor="#222222", label="At / Above Average"),
        Patch(facecolor="#E07A5F", edgecolor="#222222", label="Below Average"),
    ]
    ax.legend(handles=legend_elements, frameon=True, loc="upper right")

    ax.set_title("Student Test Score Analysis", fontsize=15, fontweight="bold", pad=14)
    ax.set_xlabel("Student Name", fontsize=11, labelpad=10)
    ax.set_ylabel("Test Score", fontsize=11)

    upper_limit = max(100.0, float(df["Score"].max()) * 1.18)
    ax.set_ylim(0, upper_limit)
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.xticks(rotation=35, ha="right")
    plt.tight_layout()

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    logger.info("Visualization saved to '%s'", output_path)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fetch, analyze, and visualize student test scores.")
    parser.add_argument("--url", required=True, help="JSON API endpoint URL")
    parser.add_argument("--data-key", default=None, help="Optional dot-path to records list (e.g., 'data.students')")
    parser.add_argument("--name-key", default="name", help="Key or dot-path for student name (default: name)")
    parser.add_argument("--score-key", default="score", help="Key or dot-path for test score (default: score)")
    parser.add_argument("--output", type=Path, default=Path("scores_chart.png"), help="Output chart path")
    parser.add_argument("--csv-output", type=Path, default=Path("cleaned_student_scores.csv"), help="Output CSV path")
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    try:
        records = fetch_students(args.url, data_key=args.data_key)
        df = clean_data(records, args.name_key, args.score_key)
        stats = analyze_scores(df)

        display_results(df, stats)

        args.csv_output.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(args.csv_output, index=False)
        logger.info("Cleaned dataset saved to '%s'", args.csv_output)

        create_visualization(df, stats, args.output)
        return 0

    except requests.RequestException as err:
        logger.error("Network/API error: %s", err)
    except ValueError as err:
        logger.error("Data validation error: %s", err)
    except OSError as err:
        logger.error("File system error: %s", err)
    except Exception:
        logger.exception("Unexpected failure occurred.")

    return 1


if __name__ == "__main__":
    sys.exit(main())
