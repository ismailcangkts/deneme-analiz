import os
import boto3
from botocore.client import Config
from dotenv import load_dotenv

# Load .env
load_dotenv('.env')

# Config
MINIO_ENDPOINT = os.getenv('MINIO_ENDPOINT', 'http://localhost:9000')
ACCESS_KEY = os.getenv('MINIO_ACCESS_KEY', 'minioadmin')
SECRET_KEY = os.getenv('MINIO_SECRET_KEY', 'minioadmin')
BUCKET_NAME = os.getenv('MINIO_BUCKET_NAME', 'exam-images')

def create_bucket():
    print(f"Connecting to MinIO at {MINIO_ENDPOINT}...")
    s3 = boto3.resource('s3',
                        endpoint_url=MINIO_ENDPOINT,
                        aws_access_key_id=ACCESS_KEY,
                        aws_secret_access_key=SECRET_KEY,
                        config=Config(signature_version='s3v4'),
                        region_name='us-east-1')

    try:
        if s3.Bucket(BUCKET_NAME).creation_date:
            print(f"✅ Bucket '{BUCKET_NAME}' already exists.")
        else:
            print(f"⚠️ Bucket '{BUCKET_NAME}' does not exist. Creating...")
            s3.create_bucket(Bucket=BUCKET_NAME)
            print(f"✅ Bucket '{BUCKET_NAME}' created successfully.")
            
        # Set policy to public read (useful for images)
        bucket_policy = {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Effect": "Allow",
                    "Principal": {"AWS": ["*"]},
                    "Action": ["s3:GetBucketLocation", "s3:ListBucket"],
                    "Resource": [f"arn:aws:s3:::{BUCKET_NAME}"]
                },
                {
                    "Effect": "Allow",
                    "Principal": {"AWS": ["*"]},
                    "Action": ["s3:GetObject"],
                    "Resource": [f"arn:aws:s3:::{BUCKET_NAME}/*"]
                }
            ]
        }
        import json
        s3_client = boto3.client('s3',
                                endpoint_url=MINIO_ENDPOINT,
                                aws_access_key_id=ACCESS_KEY,
                                aws_secret_access_key=SECRET_KEY,
                                config=Config(signature_version='s3v4'),
                                region_name='us-east-1')
        
        s3_client.put_bucket_policy(Bucket=BUCKET_NAME, Policy=json.dumps(bucket_policy))
        print(f"✅ Public read policy applied to '{BUCKET_NAME}'.")

    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    create_bucket()
