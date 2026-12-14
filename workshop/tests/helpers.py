from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image


def sample_image():
    content = BytesIO()
    Image.new("RGB", (36, 24), "#c59b67").save(content, "PNG")
    return SimpleUploadedFile("mau.png", content.getvalue(), content_type="image/png")
