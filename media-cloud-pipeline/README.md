# Cloud-Based Media Data Pipeline

A beginner-friendly end-to-end data engineering project using **Python, Pandas, AWS S3, AWS Lambda, and Streamlit**.

It ingests media-consumption CSV data, validates and cleans it, creates summary metrics, stores the processed output in Amazon S3, and displays insights in a dashboard.

> **Cloud functionality is real, not mocked:** `src/s3_utils.py` uses `boto3` to upload and download files from S3. `lambda_function.py` can be deployed as an S3-triggered AWS Lambda function. You need your own AWS account and credentials to run the cloud parts.

## Architecture

```text
media_data.csv
     |
     v
Python ETL (Pandas) -----> processed_media_data.csv
     |                              |
     |                              v
     +--------------------------> Amazon S3
                                    ^
                                    |
                         S3 event notification
                                    |
                                    v
                              AWS Lambda
                         (processes uploaded CSV)
                                    |
                                    v
                         processed/ folder in S3

Streamlit Dashboard <---- local processed CSV or S3
```

## Features

- Extracts data from a CSV file.
- Cleans column names, removes duplicates, handles missing values, and validates records.
- Calculates total watch time, average watch time, and platform-level summaries.
- Uploads raw and processed CSV files to Amazon S3.
- Includes an AWS Lambda handler for automatic processing when a CSV is uploaded to S3.
- Displays metrics and charts in Streamlit.
- Works locally even before AWS is configured.

## Project structure

```text
media-cloud-pipeline/
├── data/
│   └── media_data.csv
├── src/
│   ├── __init__.py
│   ├── pipeline.py
│   └── s3_utils.py
├── lambda_function.py
├── dashboard.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## 1. Run locally

Use Python 3.10 or newer.

```bash
python -m venv .venv
```

Activate it:

**Windows**
```bash
.venv\Scripts\activate
```

**macOS/Linux**
```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the ETL pipeline:

```bash
python -m src.pipeline --input data/media_data.csv
```

This creates:
- `output/processed_media_data.csv`
- `output/platform_summary.csv`

Start the dashboard:

```bash
streamlit run dashboard.py
```

## 2. Connect AWS S3

### Create an S3 bucket

In the AWS Console:
1. Open **Amazon S3**.
2. Create a bucket with a globally unique name, for example `my-media-pipeline-12345`.
3. Keep **Block all public access** enabled.
4. Choose the AWS Region you will use.

### Configure credentials securely

Install and configure AWS CLI, then run:

```bash
aws configure
```

Enter your IAM access key, secret key, and region. Do not put credentials in this repository.

Copy `.env.example` to `.env` and set:

```env
AWS_REGION=ap-south-1
S3_BUCKET=your-unique-bucket-name
```

The code uses the standard AWS credential chain (AWS CLI profile, environment, or IAM role).

Upload the raw input and processed output:

```bash
python -m src.pipeline --input data/media_data.csv --upload-s3
```

The files are uploaded to:
- `raw/media_data.csv`
- `processed/processed_media_data.csv`
- `processed/platform_summary.csv`

## 3. View dashboard data from S3

Set `S3_BUCKET` in `.env`, then run:

```bash
streamlit run dashboard.py
```

Select **Amazon S3** in the dashboard's data source selector. The app downloads the processed CSV from the private bucket using your AWS credentials.

## 4. Deploy the Lambda function (optional cloud automation)

`lambda_function.py` is an AWS Lambda handler. It expects an S3 event for a new CSV under the `raw/` prefix. It downloads the object, runs the same ETL logic, and uploads the processed result under `processed/`.

### Lambda setup

1. Create an IAM role for Lambda with basic Lambda execution permissions and S3 read/write access to your bucket.
2. Create a Lambda function using Python 3.12.
3. Package the code and dependencies. For a simple deployment, use a Lambda layer for `pandas` and `numpy` built for the Lambda Python runtime and architecture, or use a Lambda container image. Pandas has native dependencies, so a normal Windows-built ZIP is not suitable.
4. Set Lambda environment variables:
   - `S3_BUCKET`: your bucket name
   - `AWS_REGION`: your bucket region
5. Add an S3 event notification for `ObjectCreated` events with prefix `raw/` and suffix `.csv`.
6. Upload `data/media_data.csv` to the bucket's `raw/` folder.

The Lambda function writes only to `processed/`, so its output does not retrigger the `raw/` event filter.

### Example IAM policy (scope it to your bucket)

Replace `YOUR_BUCKET_NAME` before attaching this policy to the Lambda role:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["s3:GetObject"],
      "Resource": "arn:aws:s3:::YOUR_BUCKET_NAME/raw/*"
    },
    {
      "Effect": "Allow",
      "Action": ["s3:PutObject"],
      "Resource": "arn:aws:s3:::YOUR_BUCKET_NAME/processed/*"
    }
  ]
}
```

## Data format

The sample CSV contains:

- `user_id`
- `platform`
- `watch_time_minutes`
- `event_date`

You can replace it with your own appropriately licensed dataset, keeping those column names.

## Security and cost notes

- Never commit AWS access keys, secret keys, `.env`, or private data.
- Keep the S3 bucket private and Block Public Access enabled.
- Use an IAM user/role with only the permissions needed.
- AWS may charge for S3 storage, requests, Lambda execution, and other services. Delete test resources when finished.
- This is a learning project, not a production-hardened pipeline.

## Interview explanation

"I built a cloud-based media data pipeline using Python, Pandas, and AWS S3. The pipeline reads media activity data, cleans and transforms it, and creates useful summaries such as watch time by platform. I added S3 integration to store raw and processed files in cloud storage, and included an AWS Lambda handler that can automatically process a CSV when it is uploaded to the raw folder. I also built a Streamlit dashboard to explore the processed results. This helped me practise ETL, cloud storage, event-driven processing, and data visualization."

Be clear about which AWS steps you personally deployed versus which are included as deployable code.
