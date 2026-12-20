import base64
import binascii
import uuid

from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import serializers

MIME_EXTENSIONS = {
    'image/jpeg': 'jpg',
    'image/jpg': 'jpg',
    'image/png': 'png',
    'image/gif': 'gif',
    'image/webp': 'webp',
}


class Base64ImageField(serializers.ImageField):
    """Поле изображения, принимающее картинку в формате base64."""

    def to_internal_value(self, data):
        if isinstance(data, str):
            if not data.strip():
                raise serializers.ValidationError('Обязательное поле.')

            mime = 'image/png'
            encoded = data
            if data.startswith('data:'):
                try:
                    header, encoded = data.split(',', 1)
                except ValueError:
                    raise serializers.ValidationError(
                        'Некорректный формат изображения.'
                    )
                if ';base64' not in header:
                    raise serializers.ValidationError(
                        'Некорректный формат изображения.'
                    )
                mime = header[5:].split(';')[0].strip().lower() or mime

            extension = MIME_EXTENSIONS.get(mime, 'png')
            try:
                decoded = base64.b64decode(encoded, validate=True)
            except (ValueError, TypeError, binascii.Error):
                raise serializers.ValidationError(
                    'Некорректное base64-изображение.'
                )
            if not decoded:
                raise serializers.ValidationError('Пустое изображение.')

            filename = f'{uuid.uuid4().hex}.{extension}'
            data = SimpleUploadedFile(
                filename,
                decoded,
                content_type=mime,
            )
        elif data is None:
            raise serializers.ValidationError('Обязательное поле.')

        return super().to_internal_value(data)
