import re
from dataclasses import dataclass
from enum import Enum
from typing import Optional
from urllib.parse import parse_qs, urlparse

from .errors import InvalidUrlError


class PageType(Enum):
    VIDEO = "video"
    LIVE = "live"
    CHANNEL = "channel"


# channel_id は, 1ドメインに複数チャンネルがあるサイト (nicochannel.jp など) でのみ付く
_CONTENT_PATH = re.compile(r"(?:/(?P<channel_id>[^/]+))?/(?P<page>video|audio|live)/(?P<content_id>[A-Za-z0-9]+)")
_CHANNEL_PATH = re.compile(r"(?:/(?!videos/?$)(?P<channel_id>[^/]+))?(?:/videos)?/?")


@dataclass(frozen=True)
class SheetaUrl:
    """sheeta サイトの URL を解析した結果.

    channel_id は単一チャンネルのサイトでは None.
    content_id は動画・ライブのページ, tag はチャンネルページでのみ値を持つ.
    """

    domain: str
    page_type: PageType
    channel_id: Optional[str] = None
    content_id: Optional[str] = None
    tag: Optional[str] = None


def parse_url(url: str) -> SheetaUrl:
    """URL を解析する. 通信は行わない.

    Raises:
        InvalidUrlError: HTTPS でない, または対応するページの形式でない場合
    """
    try:
        parsed = urlparse(url)
    except ValueError as e:
        raise InvalidUrlError(f"Invalid URL: {e}") from e
    if parsed.scheme != "https" or not parsed.netloc:
        raise InvalidUrlError(f"Invalid URL: URL must be HTTPS: {url}")

    if match := _CONTENT_PATH.fullmatch(parsed.path):
        page_type = PageType.LIVE if match["page"] == "live" else PageType.VIDEO
        return SheetaUrl(parsed.netloc, page_type, match["channel_id"], content_id=match["content_id"])
    if match := _CHANNEL_PATH.fullmatch(parsed.path):
        tag = parse_qs(parsed.query).get("tag", [None])[0]
        return SheetaUrl(parsed.netloc, PageType.CHANNEL, match["channel_id"], tag=tag)
    raise InvalidUrlError(f"Invalid URL: could not determine URL type: {url}")
