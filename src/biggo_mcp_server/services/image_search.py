import asyncio
from io import BytesIO
from logging import getLogger
from pathlib import Path

from aiohttp import ClientError, ClientSession, FormData
from PIL import Image, ImageOps

from ..lib.http import open_url
from ..lib.utils import generate_short_url
from ..types.api_ret.image_search import ImageUploadRet
from ..types.api_ret.product_search import ProductSearchAPIRet
from ..types.setting import BigGoMCPSetting, Domains

logger = getLogger(__name__)

MAX_IMAGE_BYTES = 20 * 1024 * 1024
MAX_IMAGE_SIDE = 2000
MAX_PRODUCTS = 30


def prepare_image(data: bytes) -> bytes:
    """Convert to a JPEG that only has the picture

    Photos contain metadata like the GPS location, it must not be uploaded.
    """
    try:
        with Image.open(BytesIO(data), formats=("PNG", "JPEG", "WEBP")) as source:
            # The orientation is metadata too, apply it before it's gone
            image = ImageOps.exif_transpose(source).convert("RGBA")
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as e:
        raise ValueError("The image must be a valid PNG, JPEG or WebP") from e

    image.thumbnail((MAX_IMAGE_SIDE, MAX_IMAGE_SIDE))

    # Paste in a new image, so nothing is carried over from the source
    clean = Image.new("RGB", image.size, "white")
    clean.paste(image, mask=image.getchannel("A"))

    output = BytesIO()
    clean.save(output, "JPEG", quality=90)
    return output.getvalue()


class ImageSearchService:
    def __init__(self, setting: BigGoMCPSetting):
        self._setting = setting

    async def _download(self, url: str) -> bytes:
        try:
            async with open_url(
                url, public_only=self._setting.is_remote, timeout=30
            ) as resp:
                if resp.status >= 400:
                    raise ValueError(f"Can't download the image: {resp.status}")

                data = bytearray()
                async for chunk in resp.content.iter_chunked(64 * 1024):
                    data += chunk
                    if len(data) > MAX_IMAGE_BYTES:
                        break
                return bytes(data)
        except (ClientError, asyncio.TimeoutError) as e:
            raise ValueError(f"Can't download the image: {e!r}") from e

    def _read_file(self, path: str) -> bytes:
        # The client may be on another machine, don't let it read our files
        if self._setting.is_remote:
            raise ValueError("Only image URLs are supported when the server is remote")

        file = Path(path).expanduser()
        if not file.is_file():
            raise ValueError(f"Image file not found: {path}")

        with file.open("rb") as f:
            return f.read(MAX_IMAGE_BYTES + 1)

    async def _load_image(self, image: str) -> bytes:
        if image.lower().startswith(("http://", "https://")):
            data = await self._download(image)
        else:
            data = self._read_file(image)

        if len(data) > MAX_IMAGE_BYTES:
            raise ValueError("The image must not be larger than 20 MB")
        return await asyncio.to_thread(prepare_image, data)

    async def search(self, image: str) -> ProductSearchAPIRet:
        data = await self._load_image(image)

        async with ClientSession() as session:
            form = FormData()
            form.add_field("method", "upload_image")
            form.add_field("image", data, filename="image.jpg")
            async with session.post(
                "https://biggo.com.tw/api/v1/spa/app/imagesearch", data=form
            ) as resp:
                if resp.status >= 400:
                    raise ValueError(f"image upload api error: {await resp.text()}")
                upload = ImageUploadRet.model_validate(await resp.json())

            if not upload.key:
                raise ValueError("image upload api error: no image key")

            # BigGo only has image search for Taiwan
            body = {
                "image_id": upload.key,
                "is_orientation": False,
                "v": 4,
                "m": "all",
                "offline_filter": True,
                "region": "tw",
            }
            async with session.post(
                "https://api.biggo.com/api/v1/search/similar_image", json=body
            ) as resp:
                if resp.status >= 400:
                    raise ValueError(f"image search api error: {await resp.text()}")
                ret = ProductSearchAPIRet.model_validate(await resp.json())

        ret.list = ret.list[:MAX_PRODUCTS]
        ret.set_product_urls(Domains.TW)

        if self._setting.short_url_endpoint is not None and ret.list:
            url_map = await generate_short_url(
                list(ret.get_all_urls()), self._setting.short_url_endpoint
            )
            ret.replace_urls(url_map)

        return ret
