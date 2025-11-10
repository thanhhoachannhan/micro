"""
MinIO Client

S3-compatible object storage client for file uploads.
"""

from minio import Minio
from minio.error import S3Error
from typing import BinaryIO, Optional
import io
from datetime import timedelta
import logging

logger = logging.getLogger(__name__)


class MinIOClient:
    """
    MinIO client for object storage
    
    Usage:
        client = MinIOClient(endpoint="localhost:9000")
        url = client.upload_file("bucket", "object.jpg", file_data, "image/jpeg")
    """
    
    def __init__(
        self,
        endpoint: str = "localhost:9000",
        access_key: str = "minioadmin",
        secret_key: str = "minioadmin123",
        secure: bool = False
    ):
        self.client = Minio(
            endpoint,
            access_key=access_key,
            secret_key=secret_key,
            secure=secure
        )
        self.endpoint = endpoint
        self._ensure_buckets()
    
    def _ensure_buckets(self):
        """Create default buckets if they don't exist"""
        buckets = [
            "product-images",
            "user-avatars",
            "review-photos",
            "documents",
            "exports"
        ]
        
        for bucket in buckets:
            try:
                if not self.client.bucket_exists(bucket):
                    self.client.make_bucket(bucket)
                    logger.info(f"Created bucket: {bucket}")
                    
                    # Set public read policy for image buckets
                    if "images" in bucket or "avatars" in bucket or "photos" in bucket:
                        self._set_public_policy(bucket)
            except S3Error as e:
                logger.error(f"Error creating bucket {bucket}: {e}")
    
    def _set_public_policy(self, bucket: str):
        """Set bucket policy for public read access"""
        policy = {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Effect": "Allow",
                    "Principal": {"AWS": "*"},
                    "Action": ["s3:GetObject"],
                    "Resource": [f"arn:aws:s3:::{bucket}/*"]
                }
            ]
        }
        
        import json
        try:
            self.client.set_bucket_policy(bucket, json.dumps(policy))
        except S3Error as e:
            logger.warning(f"Could not set public policy on {bucket}: {e}")
    
    def upload_file(
        self,
        bucket: str,
        object_name: str,
        file_data: BinaryIO,
        content_type: str = "application/octet-stream",
        metadata: Optional[dict] = None
    ) -> str:
        """Upload file to MinIO"""
        try:
            # Get file size
            file_data.seek(0, io.SEEK_END)
            file_size = file_data.tell()
            file_data.seek(0)
            
            # Upload
            self.client.put_object(
                bucket,
                object_name,
                file_data,
                file_size,
                content_type=content_type,
                metadata=metadata
            )
            
            # Generate URL
            protocol = "https" if self.client._base_url.is_ssl else "http"
            url = f"{protocol}://{self.endpoint}/{bucket}/{object_name}"
            logger.info(f"Uploaded file: {url}")
            
            return url
        except S3Error as e:
            logger.error(f"Error uploading file: {e}")
            raise Exception(f"Failed to upload file: {str(e)}")
    
    def upload_bytes(
        self,
        bucket: str,
        object_name: str,
        file_bytes: bytes,
        content_type: str = "application/octet-stream"
    ) -> str:
        """Upload bytes to MinIO"""
        return self.upload_file(
            bucket,
            object_name,
            io.BytesIO(file_bytes),
            content_type
        )
    
    def download_file(self, bucket: str, object_name: str) -> bytes:
        """Download file from MinIO"""
        try:
            response = self.client.get_object(bucket, object_name)
            data = response.read()
            response.close()
            response.release_conn()
            return data
        except S3Error as e:
            logger.error(f"Error downloading file: {e}")
            raise Exception(f"Failed to download file: {str(e)}")
    
    def delete_file(self, bucket: str, object_name: str):
        """Delete file from MinIO"""
        try:
            self.client.remove_object(bucket, object_name)
            logger.info(f"Deleted file: {bucket}/{object_name}")
        except S3Error as e:
            logger.error(f"Error deleting file: {e}")
            raise Exception(f"Failed to delete file: {str(e)}")
    
    def get_presigned_url(
        self,
        bucket: str,
        object_name: str,
        expires: timedelta = timedelta(hours=1)
    ) -> str:
        """Generate presigned URL for temporary access"""
        try:
            url = self.client.presigned_get_object(bucket, object_name, expires=expires)
            return url
        except S3Error as e:
            logger.error(f"Error generating presigned URL: {e}")
            raise Exception(f"Failed to generate URL: {str(e)}")


# Singleton instance
minio_client: Optional[MinIOClient] = None


def init_minio_client(
    endpoint: str = "localhost:9000",
    access_key: str = "minioadmin",
    secret_key: str = "minioadmin123",
    secure: bool = False
) -> MinIOClient:
    """Initialize global MinIO client"""
    global minio_client
    minio_client = MinIOClient(endpoint=endpoint, access_key=access_key, secret_key=secret_key, secure=secure)
    return minio_client
