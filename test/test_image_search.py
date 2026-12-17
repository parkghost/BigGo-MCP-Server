from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image

from biggo_mcp_server.services.image_search import ImageSearchService, prepare_image
from biggo_mcp_server.types.setting import BigGoMCPSetting


@pytest.fixture(autouse=True)
def no_upload(monkeypatch: pytest.MonkeyPatch):
    """Nothing in this file may reach the network"""

    def fail(*args: object, **kwargs: object):
        raise AssertionError("must be rejected before any request")

    monkeypatch.setattr("biggo_mcp_server.services.image_search.ClientSession", fail)


@pytest.mark.asyncio
async def test_file_that_is_not_an_image_is_not_uploaded(tmp_path: Path):
    file = tmp_path / "secret.png"
    file.write_text("API_KEY=secret")

    with pytest.raises(ValueError, match="valid PNG, JPEG or WebP"):
        await ImageSearchService(BigGoMCPSetting()).search(str(file))


@pytest.mark.asyncio
async def test_sse_clients_cannot_read_server_files(tmp_path: Path):
    file = tmp_path / "image.png"
    file.write_bytes(b"\x89PNG\r\n\x1a\n")

    with pytest.raises(ValueError, match="Only image URLs"):
        await ImageSearchService(BigGoMCPSetting(server_type="sse")).search(str(file))


def test_photo_metadata_is_removed_and_photo_is_upright():
    exif = Image.Exif()
    exif[0x0112] = 6  # orientation, rotated by 90 degrees
    exif[0x010F] = "SECRET-CAMERA"
    exif.get_ifd(0x8825)[2] = (25.0, 2.0, 3.0)  # GPS latitude
    photo = BytesIO()
    Image.new("RGB", (40, 20)).save(photo, "JPEG", exif=exif, comment=b"SECRET-COMMENT")
    assert b"SECRET-CAMERA" in photo.getvalue()

    result = prepare_image(photo.getvalue())

    assert b"SECRET" not in result
    image = Image.open(BytesIO(result))
    assert not image.getexif()
    assert image.size == (20, 40)


def test_transparent_background_becomes_white():
    png = BytesIO()
    Image.new("RGBA", (8, 8), (0, 0, 0, 0)).save(png, "PNG")

    image = Image.open(BytesIO(prepare_image(png.getvalue())))

    assert image.getpixel((4, 4)) == (255, 255, 255)
