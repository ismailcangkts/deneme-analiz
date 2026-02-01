import os
import boto3
from botocore.exceptions import ClientError
from django.conf import settings

class MinioClient:
    def __init__(self):
        self.endpoint = os.environ.get('MINIO_ENDPOINT', 'http://localhost:9000')
        self.access_key = os.environ.get('MINIO_ACCESS_KEY', 'minioadmin')
        self.secret_key = os.environ.get('MINIO_SECRET_KEY', 'minioadmin')
        self.bucket_name = os.environ.get('MINIO_BUCKET_NAME', 'exam-images')
        self.use_ssl = os.environ.get('USE_SSL', 'False') == 'True'
        self.region = 'us-east-1' # Default for MinIO

        self.s3 = boto3.client(
            's3',
            endpoint_url=self.endpoint,
            aws_access_key_id=self.access_key,
            aws_secret_access_key=self.secret_key,
            region_name=self.region,
            verify=self.use_ssl
        )
        
        self._ensure_bucket()

    def _ensure_bucket(self):
        try:
            self.s3.head_bucket(Bucket=self.bucket_name)
        except ClientError:
            try:
                self.s3.create_bucket(Bucket=self.bucket_name)
            except Exception as e:
                print(f"Warning: Could not create bucket: {e}")
        except Exception as e:
            print(f"Warning: Could not connect to MinIO: {e}")

    def upload_file(self, file_obj, object_name):
        """
        Uploads a file object to MinIO and returns the URL.
        """
        try:
            content_type = getattr(file_obj, 'content_type', None)
            if not content_type:
                import mimetypes
                content_type, _ = mimetypes.guess_type(object_name)
                if not content_type:
                    content_type = 'application/octet-stream'

            self.s3.upload_fileobj(
                file_obj,
                self.bucket_name,
                object_name,
                ExtraArgs={'ContentType': content_type}
            )
            
            # Construct URL
            # For localhost/dev usage, we might return the full URL.
            # If behind a proxy or specific setup, this might change.
            protocol = 'https' if self.use_ssl else 'http'
            # Assuming endpoint includes port if needed
            if 'localhost' in self.endpoint or '127.0.0.1' in self.endpoint:
                 # Clean endpoint from protocol if present for manual construction if needed, 
                 # but usually endpoint_url is passed as http://localhost:9000
                 base_url = self.endpoint
            else:
                 base_url = f"{protocol}://{self.endpoint}"
            
            return f"{base_url}/{self.bucket_name}/{object_name}"
            
        except Exception as e:
            print(f"Upload failed: {e}")
            raise e

minio_client = MinioClient()
