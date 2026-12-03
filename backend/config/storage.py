from functools import cached_property

from django.conf import settings
from storages.backends.s3boto3 import S3Boto3Storage


class MinioStorage(S3Boto3Storage):
    """S3-Storage, der intern mit MinIO spricht, Download-Links aber für die öffentliche Domain signiert."""

    @cached_property
    def _public_storage(self):
        public_endpoint = getattr(settings, 'AWS_S3_PUBLIC_ENDPOINT_URL', '')
        if not public_endpoint or public_endpoint == self.endpoint_url:
            return None
        return S3Boto3Storage(endpoint_url=public_endpoint)

    def url(self, name, parameters=None, expire=None, http_method=None):
        if self._public_storage is not None:
            return self._public_storage.url(name, parameters, expire, http_method)
        return super().url(name, parameters, expire, http_method)
