"""Streamlit dashboard for local or Amazon S3 processed data."""
from pathlib import Path
import os
import pandas as pd
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
st.set_page_config(page_title="Media Data Pipeline", page_icon="📊", layout="wide")
st.title("📊 Media Data Analysis Dashboard")
st.caption("Explore cleaned media-consumption data from a local file or a private Amazon S3 bucket.")

source = st.sidebar.radio("Data source", ["Local file", "Amazon S3"])
data = None

if source == "Local file":
    path = Path("output/processed_media_data.csv")
    if not path.exists():
        st.info("No processed file found yet. Run: `python -m src.pipeline --input data/media_data.csv`")
    else:
        data = pd.read_csv(path)
else:
    bucket = os.getenv("S3_BUCKET")
    if not bucket:
        st.warning("Set S3_BUCKET in your .env file to read from S3.")
    else:
        key = st.sidebar.text_input("S3 object key", "processed/processed_media_data.csv")
        if st.sidebar.button("Load from S3"):
            try:
                import boto3
                local_path = Path("output/from_s3.csv")
                local_path.parent.mkdir(parents=True, exist_ok=True)
                boto3.client(
                    "s3", region_name=os.getenv("AWS_REGION", "ap-south-1")
                ).download_file(bucket, key, str(local_path))
                st.session_state["s3_data_path"] = str(local_path)
                st.success("Data downloaded from your S3 bucket.")
            except Exception as exc:
                st.error(f"Could not load from S3: {exc}")
        saved_path = st.session_state.get("s3_data_path")
        if saved_path and Path(saved_path).exists():
            data = pd.read_csv(saved_path)

if data is not None and not data.empty:
    data["watch_time_minutes"] = pd.to_numeric(data["watch_time_minutes"], errors="coerce")
    data = data.dropna(subset=["watch_time_minutes", "platform"])
    total_watch = data["watch_time_minutes"].sum()
    avg_watch = data["watch_time_minutes"].mean()
    unique_users = data["user_id"].nunique()

    c1, c2, c3 = st.columns(3)
    c1.metric("Total watch time", f"{total_watch:,.0f} min")
    c2.metric("Average session", f"{avg_watch:,.1f} min")
    c3.metric("Unique users", f"{unique_users:,}")

    platform = (
        data.groupby("platform", as_index=False)["watch_time_minutes"]
        .sum()
        .sort_values("watch_time_minutes", ascending=False)
    )
    st.subheader("Watch time by platform")
    st.bar_chart(platform.set_index("platform"))
    st.subheader("Processed records")
    st.dataframe(data, use_container_width=True)
    st.download_button(
        "Download processed CSV",
        data.to_csv(index=False).encode("utf-8"),
        file_name="processed_media_data.csv",
        mime="text/csv",
    )
elif data is not None:
    st.warning("The selected dataset is empty.")
