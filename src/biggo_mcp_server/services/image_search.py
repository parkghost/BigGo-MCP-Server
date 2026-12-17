import asyncio
from logging import getLogger
from pathlib import Path

from aiohttp import ClientError, ClientSession, ClientTimeout, FormData

from ..lib.utils import generate_short_url
from ..types.api_ret.image_search import ImageUploadRet
from ..types.api_ret.product_search import ProductSearchAPIRet
from ..types.setting import BigGoMCPSetting, Domains

logger = getLogger(__name__)

MAX_IMAGE_BYTES = 20 * 1024 * 1024
MAX_PRODUCTS = 30


def is_supported_image(data: bytes) -> bool:
    """PNG, JPEG or WebP, judged by content and not by file name"""
    return (
        data.startswith(b"\x89PNG\r\n\x1a\n")
        or data.startswith(b"\xff\xd8\xff")
        or (data[:4] == b"RIFF" and data[8:12] == b"WEBP")
    )


class ImageSearchService:
    def __init__(self, setting: BigGoMCPSetting):
        self._setting = setting

    async def _download(self, url: str) -> bytes:
        try:
            async with ClientSession(timeout=ClientTimeout(total=30)) as session:
                async with session.get(url) as resp:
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
        # With SSE the client may be on another machine, don't let it read our files
        if self._setting.server_type != "stdio":
            raise ValueError("Only image URLs are supported when using SSE")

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

        if not is_supported_image(data):
            raise ValueError("The image must be a PNG, JPEG or WebP")
        if len(data) > MAX_IMAGE_BYTES:
            raise ValueError("The image must not be larger than 20 MB")
        return data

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
        ret.generate_r_link(Domains.TW)

        if self._setting.short_url_endpoint is not None and ret.list:
            url_map = await generate_short_url(
                list(ret.get_all_urls()), self._setting.short_url_endpoint
            )
            ret.replace_urls(url_map)

        return ret
