from decouple import config
from storages.backends.s3boto3 import S3Boto3Storage


class PublicStorage(S3Boto3Storage):
    """
    Storage customizado para S3 (RustFS / MinIO) que reescreve a URL presigned interna
    (ex: http://rustfs:9000/ ou http://minio:9000/) para a rota pública atendida pelo
    Nginx (/s3/) ou para um domínio customizado definido em .env.
    """

    def url(self, name, parameters=None, expire=None, http_method=None):
        url = super().url(name, parameters=parameters, expire=expire, http_method=http_method)
        if not url:
            return url

        internal_endpoint = config(
            'S3_STORAGE_ENDPOINT',
            default=config('STORAGE_ENDPOINT', default=config('MINIO_ENDPOINT', default='http://rustfs:9000'))
        )
        public_url = config(
            'S3_STORAGE_PUBLIC_URL',
            default=config('STORAGE_PUBLIC_URL', default=config('MINIO_PUBLIC_URL', default='/s3/'))
        )

        candidates = [internal_endpoint, 'http://rustfs:9000', 'http://minio:9000']
        for ep in candidates:
            if ep and url.startswith(ep):
                if public_url.startswith('/'):
                    if not public_url.endswith('/'):
                        public_url += '/'
                    return url.replace(ep.rstrip('/') + '/', public_url, 1)
                else:
                    return url.replace(ep.rstrip('/'), public_url.rstrip('/'), 1)

        return url


# Alias retrocompatível
PublicMinIOStorage = PublicStorage
