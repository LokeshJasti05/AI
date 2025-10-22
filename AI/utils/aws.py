import boto3
from SFCPL_APIS_dj.env_settings import InvoiceS3Config
import io
from uuid import uuid4
import logging
import requests
import os

logger = logging.getLogger(__name__)

class S3Client:
    def __init__(self):
        self.s3_client = boto3.client(
            "s3",
            region_name=InvoiceS3Config.REGION,
            aws_access_key_id=InvoiceS3Config.ACCESS_KEY,
            aws_secret_access_key=InvoiceS3Config.SECRET_KEY,
        )
    
    def get_presigned_url(self, file_obj, folder_name: str = "") -> str:
        """Upload the given file-like object to S3 and return a 7-day presigned URL.
        
        - file_obj: Django UploadedFile-like object (supports .read(), .name, optional .content_type)
        - folder_name: optional subfolder/prefix in the bucket (no leading/trailing slash required)
        """
        try:
            # Read content
            try:
                file_obj.seek(0)
            except Exception:
                pass
            content = file_obj.read()
            if not content:
                raise ValueError("Uploaded file is empty")

            # Build object key
            prefix = (folder_name or "").strip("/")
            unique_name = f"{uuid4()}_{getattr(file_obj, 'name', 'upload')}"
            s3_key = f"{prefix}/{unique_name}" if prefix else unique_name

            # Upload
            self.s3_client.upload_fileobj(
                io.BytesIO(content),
                InvoiceS3Config.BUCKET_NAME,
                s3_key,
                ExtraArgs={
                    "ContentType": getattr(file_obj, "content_type", "application/octet-stream")
                }
            )
            logger.info(f"Uploaded file to S3 bucket={InvoiceS3Config.BUCKET_NAME} key={s3_key}")

            # Presigned URL valid for 3600*24*7*30 seconds (7 days)
            url = self.s3_client.generate_presigned_url(
                "get_object",
                Params={"Bucket": InvoiceS3Config.BUCKET_NAME, "Key": s3_key},
                ExpiresIn=3600*24*7*30,
            )
            logger.info(f"Generated presigned URL (1h) for key={s3_key}")
            l=url.split("?")
            url=l[0]
            logger.info(f"url: {url}")
            return url
            
        except Exception as e:
            logger.error(f"Error in get_presigned_url: {str(e)}")
            # Re-raise the exception to be caught by the calling function
            raise Exception(f"S3 upload failed: {str(e)}")

    def get_presigned_url_from_local(self, file_path: str, folder_name: str = "") -> str:
        """Upload a local file to S3 and return its S3 URL.
        
        - file_path: Path to the local file to upload
        - folder_name: optional subfolder/prefix in the bucket (no leading/trailing slash required)
        - Returns: S3 URL (without query parameters)
        """
        try:
            # Read the local file
            with open(file_path, 'rb') as f:
                content = f.read()
            
            if not content:
                raise ValueError("Local file is empty")
            
            # Extract filename from path
            filename = os.path.basename(file_path)
            
            # Build object key
            prefix = (folder_name or "").strip("/")
            unique_name = f"{uuid4()}_{filename}"
            s3_key = f"{prefix}/{unique_name}" if prefix else unique_name
            
            # Determine content type based on file extension
            content_type = "application/octet-stream"
            if filename.endswith('.pdf'):
                content_type = "application/pdf"
            elif filename.endswith(('.png', '.jpg', '.jpeg')):
                content_type = f"image/{filename.split('.')[-1]}"
            
            # Upload
            self.s3_client.upload_fileobj(
                io.BytesIO(content),
                InvoiceS3Config.BUCKET_NAME,
                s3_key,
                ExtraArgs={"ContentType": content_type}
            )
            logger.info(f"Uploaded local file {file_path} to S3 bucket={InvoiceS3Config.BUCKET_NAME} key={s3_key}")
            
            # Generate presigned URL and extract base URL
            presigned_url = self.s3_client.generate_presigned_url(
                "get_object",
                Params={"Bucket": InvoiceS3Config.BUCKET_NAME, "Key": s3_key},
                ExpiresIn=3600*24*7*30,
            )
            
            # Extract base URL (remove query parameters)
            s3_url = presigned_url.split("?")[0]
            logger.info(f"Generated S3 URL for local file: {s3_url}")
            return s3_url
            
        except FileNotFoundError:
            logger.error(f"Local file not found: {file_path}")
            raise ValueError(f"File not found: {file_path}")
        except Exception as e:
            logger.error(f"Failed to upload local file {file_path} to S3: {e}")
            raise ValueError(f"Failed to upload file to S3: {e}")

    def download_from_presigned_url(self, presigned_url: str) -> bytes:
        """Download data from a presigned URL and return it as bytes suitable for Django BinaryField.
        
        - presigned_url: The presigned URL to download from
        - Returns: bytes object that can be stored in Django's BinaryField (like pdf_data field)
        """
        try:
            response = requests.get(presigned_url, timeout=30)
            response.raise_for_status()  # Raise an exception for bad status codes
            
            binary_data = response.content
            logger.info(f"Downloaded {len(binary_data)} bytes from presigned URL")
            return binary_data
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to download from presigned URL: {e}")
            raise ValueError(f"Failed to download data from presigned URL: {e}")
        except Exception as e:
            logger.error(f"Unexpected error downloading from presigned URL: {e}")
            raise ValueError(f"Unexpected error downloading data: {e}")
    
    def save_binary_to_file(self, binary_data: bytes, file_path: str) -> None:
        """convert binary data into a file on the local filesystem.
        
        - binary_data: The binary data to save
        - file_path: Path where the file should be saved
        """
        try:
            with open(file_path, 'wb') as f:
                f.write(binary_data)
            logger.info(f"Saved {len(binary_data)} bytes to file: {file_path}")
        except Exception as e:
            logger.error(f"Failed to save binary data to file {file_path}: {e}")
            raise ValueError(f"Failed to save file: {e}")
    
    def binary_to_file_object(self, binary_data: bytes) -> io.BytesIO:
        """Convert binary data to a file-like object.
        
        - binary_data: The binary data to convert
        - Returns: io.BytesIO object that behaves like a file
        """
        return io.BytesIO(binary_data)