from functools import cached_property
from typing import Any, Optional

import requests

from .errors import ApiError
from .models import Video

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/121.0.0.0 Safari/537.36 Edg/121.0.0.0"
)
TIMEOUT_SEC = 20
VIDEOS_PER_PAGE = 100


def _default_user_agent() -> str:
    try:
        import fake_useragent
    except ImportError:
        return DEFAULT_USER_AGENT
    return fake_useragent.UserAgent(os="Windows", browsers=["Edge", "Chrome"]).random


class SheetaClient:
    """1つの sheeta サイト (ドメイン) に対する API クライアント.

    サイト設定とチャンネル一覧は初回だけ取得して使い回すため,
    同じサイトの動画をまとめて扱うときは1つのインスタンスを共有する.
    通信に関する失敗はすべて ApiError になる.
    """

    def __init__(self, domain: str, user_agent: Optional[str] = None):
        self.domain = domain
        self._session = requests.Session()
        self._session.headers.update({
            "fc_use_device": "null",
            "origin": f"https://{domain}",
            "referer": f"https://{domain}/",
            "user-agent": user_agent or _default_user_agent(),
            "accept": "application/json, text/plain, */*",
            "accept-language": "ja,en-US;q=0.9,en;q=0.8",
        })

    def request_json(self, method: str, url: str, **kwargs) -> Any:
        """リクエストを送り, JSON の応答を返す. kwargs は requests にそのまま渡す."""
        try:
            response = self._session.request(method, url, timeout=TIMEOUT_SEC, **kwargs)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            raise ApiError(f"{method} {url} failed: {e}") from e

    def _get_data(self, path: str, **kwargs) -> dict:
        url = f"{self.site_settings['api_base_url']}{path}"
        body = self.request_json("GET", url, **kwargs)
        data = body.get("data") if isinstance(body, dict) else None
        if not isinstance(data, dict):
            raise ApiError(f"Unexpected response from {url}")
        return data

    @cached_property
    def site_settings(self) -> dict:
        settings = self.request_json("GET", f"https://{self.domain}/site/settings.json")
        if not isinstance(settings, dict) or not isinstance(settings.get("api_base_url"), str):
            raise ApiError(f"Unexpected site settings: {self.domain}")
        return settings

    @cached_property
    def _site_ids_by_channel_url(self) -> dict[str, int]:
        channels = self._get_data("/content_providers/channels").get("content_providers") or []
        return {channel["domain"]: channel["id"] for channel in channels}

    def get_fanclub_site_id(self, channel_id: Optional[str] = None) -> str:
        """API がチャンネルの識別に使う ID を返す."""
        # "channel" が無いサイト (nicochannel.jp など) は複数チャンネルのサイト
        if self.site_settings.get("channel") in (True, None):
            channel_url = f"https://{self.domain}/{channel_id}"
            site_id = self._site_ids_by_channel_url.get(channel_url) if channel_id else None
        else:
            site_id = self.site_settings.get("fanclub_site_id")
        if site_id is None:
            raise ApiError(f"Channel not found: domain={self.domain}, channel_id={channel_id}")
        return str(site_id)

    def _to_video(self, page: str, raw: dict, channel_id: Optional[str], content_id: Optional[str] = None) -> Video:
        content_id = content_id or raw["content_code"]
        prefix = f"/{channel_id}" if channel_id else ""
        return Video(f"https://{self.domain}{prefix}/{page}/{content_id}", content_id, raw)

    def get_video(self, content_id: str, channel_id: Optional[str] = None) -> Video:
        """動画の詳細を取得する."""
        data = self._get_data(
            f"/video_pages/{content_id}",
            headers={"fc_site_id": self.get_fanclub_site_id(channel_id)},
        )
        if not isinstance(data.get("video_page"), dict):
            raise ApiError(f"Unexpected video info: {content_id}")
        return self._to_video("video", data["video_page"], channel_id, content_id)

    def list_videos(self, channel_id: Optional[str] = None, tag: Optional[str] = None) -> list[Video]:
        """チャンネルの全動画を, 公開日時の新しい順に取得する."""
        return self._list_pages("video", "/v2", {"sort": "-display_date"}, channel_id, tag)

    def list_lives_now(self, channel_id: Optional[str] = None, tag: Optional[str] = None) -> list[Video]:
        """チャンネルの配信中のライブを取得する."""
        return self._list_pages("live", "", {"live_type": "1", "sort": "display_date"}, channel_id, tag)

    def list_lives_schedule(self, channel_id: Optional[str] = None, tag: Optional[str] = None) -> list[Video]:
        """チャンネルの配信予定のライブを取得する."""
        return self._list_pages("live", "", {"live_type": "2", "sort": "display_date"}, channel_id, tag)

    def _list_pages(
        self, page: str, api_prefix: str, params: dict, channel_id: Optional[str], tag: Optional[str]
    ) -> list[Video]:
        path = f"{api_prefix}/fanclub_sites/{self.get_fanclub_site_id(channel_id)}/{page}_pages"
        params = {**params, "per_page": VIDEOS_PER_PAGE}
        if tag:
            params["tag"] = tag

        videos: list[Video] = []
        page_num = 1
        while True:
            data = self._get_data(path, params={**params, "page": page_num})
            items = (data.get("video_pages") or {}).get("list") or []
            videos.extend(self._to_video(page, item, channel_id) for item in items)
            if len(items) < VIDEOS_PER_PAGE:
                return videos
            page_num += 1

    def get_comments_user_token(self, content_id: str) -> str:
        """コメントサーバーへのアクセスに使うトークンを取得する."""
        token = self._get_data(f"/video_pages/{content_id}/comments_user_token").get("access_token")
        if not token:
            raise ApiError(f"Failed to get comments user token: {content_id}")
        return token
