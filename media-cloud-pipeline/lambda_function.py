"""AWS Lambda: process CSV objects uploaded to the S3 raw/ prefix.

Configure the S3 event notification with prefix 'raw/' and suffix '.csv'.
The Lambda execution role needs GetObject on raw/* and PutObject on processed/*.
"""
import os
import urllib.parse
from pathlib import Path
import boto3
import pandas as pd
from src.pipeline import transform_data

s3 = boto3.client("s3")


def lambda_handler(event, context):
    bucket_from_env = os.getenv("S3_BUCKET")

    results = []
    for record in event.get("Records", []):
        bucket = bucket_from_env or record["s3"]["bucket"]["name"]
        key = urllib.parse.unquote_plus(record["s3"]["object"]["key"])

        # Ignore anything outside raw/ and avoid processing non-CSV objects.
        if not key.startswith("raw/") or not key.lower().endswith(".csv"):
            continue

        local_input = Path("/tmp/input.csv")
        local_clean = Path("/tmp/processed_media_data.csv")
        local_summary = Path("/tmp/platform_summary.csv")

        s3.download_file(bucket, key, str(local_input))
        cleaned, summary = transform_data(local_input)
        cleaned.to_csv(local_clean, index=False)
        summary.to_csv(local_summary, index=False)

        stem = Path(key).stem
        s3.upload_file(str(local_clean), bucket, f"processed/{stem}_cleaned.csv")
        s3.upload_file(str(local_summary), bucket, f"processed/{stem}_summary.csv")

        results.append({"source": f"s3://{bucket}/{key}", "rows_processed": len(cleaned)})

    return {"statusCode": 200, "processed": results}
