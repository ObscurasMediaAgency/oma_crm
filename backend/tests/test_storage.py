from urllib.parse import urlparse

from django.test import override_settings

from config.storage import MinioStorage

S3_SETTINGS = dict(
    AWS_ACCESS_KEY_ID='test',
    AWS_SECRET_ACCESS_KEY='test-secret',
    AWS_STORAGE_BUCKET_NAME='oma-crm-media',
    AWS_S3_ENDPOINT_URL='http://minio:9000',
    AWS_S3_REGION_NAME='eu-central-1',
    AWS_S3_SIGNATURE_VERSION='s3v4',
    AWS_S3_ADDRESSING_STYLE='path',
    AWS_QUERYSTRING_AUTH=True,
)


@override_settings(**S3_SETTINGS, AWS_S3_PUBLIC_ENDPOINT_URL='https://crm.example.de')
def test_signed_url_uses_public_endpoint():
    url = urlparse(MinioStorage().url('leads/1/angebot.pdf'))

    assert (url.scheme, url.netloc) == ('https', 'crm.example.de')
    assert url.path == '/oma-crm-media/leads/1/angebot.pdf'
    assert 'X-Amz-Signature=' in url.query


@override_settings(**S3_SETTINGS, AWS_S3_PUBLIC_ENDPOINT_URL='')
def test_signed_url_falls_back_to_internal_endpoint():
    url = urlparse(MinioStorage().url('leads/1/angebot.pdf'))

    assert url.netloc == 'minio:9000'
