from pydantic import BaseModel


class ImageUploadRet(BaseModel):
    result: bool = False
    key: str | None = None
