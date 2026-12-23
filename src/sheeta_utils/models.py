from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass(frozen=True)
class Video:
    """動画 (またはライブ) 1件の情報.

    raw は API が返した内容そのもの. 一覧から作った場合は, 詳細ページの
    API から作った場合より項目が少ない (comment_group_id を含まないなど).
    """

    url: str
    content_id: str
    raw: dict[str, Any] = field(repr=False)

    @property
    def title(self) -> str:
        return self.raw.get("title") or self.content_id

    @property
    def display_date(self) -> Optional[str]:
        """公開日時 (UTC, "YYYY-MM-DD HH:MM:SS")."""
        return self.raw.get("display_date")

    @property
    def comment_group_id(self) -> Optional[str]:
        return (self.raw.get("video_comment_setting") or {}).get("comment_group_id")

    @property
    def uses_new_comment_server(self) -> bool:
        return (self.raw.get("comment_server_destination") or {}).get("send_flag") is True
