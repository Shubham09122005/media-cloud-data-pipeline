"""Small Amazon S3 helper functions using boto3."""
import os
from pathlib import Path
import boto3
from dotenv import load_dotenv

load_dotenv()


def get_bucket() -> str:
    bucket = os.getenv("S3_BUCKET")
    if not bucket:
        raise RuntimeError("Set S3_BUCKET in your environment or .env file.")
    return bucket


def get_s3_client():
    region = os.getenv("AWS_REGION", "ap-south-1")
    # boto3 obtains credentials from the normal AWS credential chain.
    return boto3.client("s3", region_name=region)


def upload_file(local_path: str | Path, key: str, bucket: str | None = None):
    bucket = bucket or get_bucket()
    get_s3_client().upload_file(str(local_path), bucket, key)
    print(f"Uploaded {local_path} to s3://{bucket}/{key}")


def download_file(key: str, local_path: str | Path, bucket: str | None = None):
    bucket = bucket or get_bucket()
    local_path = Path(local_path)
    local_path.parent.mkdir(parents=True, exist_ok=True)
    get_s3_client().download_file(bucket, key, str(local_path))
    return local_path
