from enum import Enum
from typing import Any, Literal
from typing_extensions import Self
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import SecretStr, field_validator, model_validator


LOCAL_HOSTS = ("127.0.0.1", "localhost", "::1")
MIN_ACCESS_TOKEN_LENGTH = 32


class GraphLanguage(str, Enum):
    TW = "tw"
    EN = "en"


class LogLevel(str, Enum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class Regions(str, Enum):
    ID = "ID"
    VN = "VN"
    TH = "TH"
    PH = "PH"
    MY = "MY"
    US = "US"
    TW = "TW"
    HK = "HK"
    JP = "JP"
    SG = "SG"


REGION_NAMES: dict[Regions, str] = {
    Regions.ID: "Indonesia",
    Regions.VN: "Vietnam",
    Regions.TH: "Thailand",
    Regions.PH: "the Philippines",
    Regions.MY: "Malaysia",
    Regions.US: "the United States",
    Regions.TW: "Taiwan",
    Regions.HK: "Hong Kong",
    Regions.JP: "Japan",
    Regions.SG: "Singapore",
}


class Domains(str, Enum):
    ID = "biggo.id"
    VN = "vn.biggo.com"
    TH = "biggo.co.th"
    PH = "ph.biggo.com"
    MY = "my.biggo.com"
    US = "biggo.com"
    TW = "biggo.com.tw"
    HK = "biggo.hk"
    JP = "biggo.jp"
    SG = "biggo.sg"


REGION_DOMAIN_MAP: dict[Regions, Domains] = {
    Regions.ID: Domains.ID,
    Regions.VN: Domains.VN,
    Regions.TH: Domains.TH,
    Regions.PH: Domains.PH,
    Regions.MY: Domains.MY,
    Regions.US: Domains.US,
    Regions.TW: Domains.TW,
    Regions.HK: Domains.HK,
    Regions.JP: Domains.JP,
    Regions.SG: Domains.SG,
}


class BigGoMCPSetting(BaseSettings):
    """
    BigGo MCP Server settings
    """

    model_config = SettingsConfigDict(
        env_prefix="BIGGO_MCP_SERVER_",
        # Errors end up in logs, and the input has the credentials
        hide_input_in_errors=True,
    )

    region: Regions = Regions.TW

    client_id: str | None = None
    client_secret: str | None = None

    log_level: LogLevel = LogLevel.INFO

    auth_token_url: str = "https://api.biggo.com/auth/v1/token"
    auth_verify_certs: bool = True

    sse_port: int = 9876

    http_port: int = 9877

    # For SSE and HTTP
    host: str = "127.0.0.1"
    access_token: SecretStr | None = None

    server_type: Literal["stdio", "sse", "http"] = "stdio"

    short_url_endpoint: str | None = None

    @field_validator("region", mode="before")
    @classmethod
    def _validate_region(cls, value: Any) -> Regions:
        # Make region case insensitive
        if isinstance(value, str):
            return Regions(value.upper())
        else:
            return value

    @field_validator("access_token")
    @classmethod
    def _validate_access_token(cls, value: SecretStr | None) -> SecretStr | None:
        if value is None:
            return None

        token = value.get_secret_value()
        if len(token) < MIN_ACCESS_TOKEN_LENGTH:
            raise ValueError(
                f"The access token needs at least {MIN_ACCESS_TOKEN_LENGTH} characters"
            )
        if not token.isascii() or any(c.isspace() for c in token):
            raise ValueError("The access token must be ASCII without spaces")
        return value

    @model_validator(mode="after")
    def _require_access_token(self) -> Self:
        # HTTP is meant to be behind a reverse proxy or a tunnel, so a local host
        # doesn't mean that only this machine can connect
        exposed = self.server_type == "http" or (
            self.server_type == "sse" and self.host not in LOCAL_HOSTS
        )
        if exposed and self.access_token is None:
            raise ValueError(
                "BIGGO_MCP_SERVER_ACCESS_TOKEN is required when other machines can "
                "connect to the server"
            )
        return self

    @property
    def is_remote(self) -> bool:
        """Whether clients may be on another machine"""
        return self.server_type != "stdio"

    @property
    def domain(self) -> Domains:
        return REGION_DOMAIN_MAP[self.region]

    @property
    def graph_language(self) -> GraphLanguage:
        if self.region == Regions.TW:
            return GraphLanguage.TW
        else:
            return GraphLanguage.EN
