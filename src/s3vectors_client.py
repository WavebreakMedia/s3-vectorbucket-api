import boto3
from .config import settings

_client = None


def get_s3vectors_client():
    global _client
    if _client is None:
        _client = boto3.client("s3vectors", region_name=settings.aws_region)
    return _client
