from decouple import config
from storages.backends.s3boto3 import S3Boto3Storage


class PublicMinIOStorage(S3Boto3Storage):
    """
    Storage customizado para MinIO que reescreve a URL presigned interna (ex: http://minio:9000/)
    para a rota pública atendida pelo Nginx (/s3/) ou para um domínio customizado definido em .env.
    """

    def url(self, name, parameters=None, expire=None, http_method=None):
        url = super().url(name, parameters=parameters, expire=expire, http_method=http_method)
        if not url:
            return url

        internal_endpoint = config('MINIO_ENDPOINT', default='http://minio:9000')
        public_url = config('MINIO_PUBLIC_URL', default='/s3/')

        if internal_endpoint and url.startswith(internal_endpoint):
            if public_url.startswith('/'):
                if not public_url.endswith('/'):
                    public_url += '/'
                return url.replace(internal_endpoint.rstrip('/') + '/', public_url, 1)
            else:
                return url.replace(internal_endpoint.rstrip('/'), public_url.rstrip('/'), 1)

        return url
