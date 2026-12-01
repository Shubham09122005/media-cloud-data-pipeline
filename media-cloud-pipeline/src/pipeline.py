"""ETL pipeline for media-consumption CSV data."""
from __future__ import annotations

import argparse
from pathlib import Path
import pandas as pd

REQUIRED_COLUMNS = {"user_id", "platform", "watch_time_minutes", "event_date"}


def transform_data(input_path: str | Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Read, validate, clean, and summarize the media dataset."""
    df = pd.read_csv(input_path)
    df.columns = [str(col).strip().lower().replace(" ", "_") for col in df.columns]

    missing_columns = REQUIRED_COLUMNS - set(df.columns)
    if missing_columns:
        raise ValueError(f"CSV is missing required columns: {sorted(missing_columns)}")

    df = df.drop_duplicates().copy()
    df["platform"] = df["platform"].astype("string").str.strip()
    df["watch_time_minutes"] = pd.to_numeric(
        df["watch_time_minutes"], errors="coerce"
    )
    df["event_date"] = pd.to_datetime(df["event_date"], errors="coerce")

    df = df.dropna(subset=["user_id", "platform", "watch_time_minutes", "event_date"])
    df = df[df["watch_time_minutes"] >= 0].copy()
    df["user_id"] = df["user_id"].astype(str)
    df["platform"] = df["platform"].str.title()
    df["event_date"] = df["event_date"].dt.strftime("%Y-%m-%d")

    if df.empty:
        raise ValueError("No valid rows remain after cleaning the input CSV.")

    summary = (
        df.groupby("platform", as_index=False)
        .agg(
            total_watch_time_minutes=("watch_time_minutes", "sum"),
            average_watch_time_minutes=("watch_time_minutes", "mean"),
            total_sessions=("user_id", "count"),
            unique_users=("user_id", "nunique"),
        )
        .sort_values("total_watch_time_minutes", ascending=False)
    )
    return df, summary


def run_pipeline(input_path: str | Path, output_dir: str | Path = "output"):
    cleaned, summary = transform_data(input_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    cleaned_path = output_dir / "processed_media_data.csv"
    summary_path = output_dir / "platform_summary.csv"
    cleaned.to_csv(cleaned_path, index=False)
    summary.to_csv(summary_path, index=False)

    print(f"Processed {len(cleaned)} valid rows.")
    print(f"Cleaned data: {cleaned_path}")
    print(f"Platform summary: {summary_path}")
    return cleaned_path, summary_path


def main():
    parser = argparse.ArgumentParser(description="Run the media data ETL pipeline.")
    parser.add_argument("--input", default="data/media_data.csv", help="Input CSV path")
    parser.add_argument("--output-dir", default="output", help="Output directory")
    parser.add_argument("--upload-s3", action="store_true", help="Upload outputs to S3")
    args = parser.parse_args()

    cleaned_path, summary_path = run_pipeline(args.input, args.output_dir)
    if args.upload_s3:
        from src.s3_utils import upload_file
        upload_file(args.input, "raw/media_data.csv")
        upload_file(cleaned_path, "processed/processed_media_data.csv")
        upload_file(summary_path, "processed/platform_summary.csv")


if __name__ == "__main__":
    main()
