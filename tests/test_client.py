import pytest
import requests

from sheeta_utils import ApiError, SheetaClient


class FakeSite:
    """requests.Session.request の代わりに応答し, 呼ばれた URL を記録する."""

    def __init__(self):
        self.calls = []
        self.settings = {"api_base_url": "https://api"}
        self.video_count = 3
        self.fail_on = None

    def request(self, session, method, url, params=None, headers=None, **_):
        self.calls.append(url)
        response = requests.Response()
        response.status_code = 500 if self.fail_on and self.fail_on in url else 200
        response.json = lambda: self.body(url, params or {}, headers or {})
        return response

    def body(self, url, params, headers):
        if url.endswith("/site/settings.json"):
            return self.settings
        if url.endswith("/content_providers/channels"):
            return {"data": {"content_providers": [{"domain": "https://ex.jp/ch", "id": 5}]}}
        if url.endswith("/fanclub_sites/5/video_pages"):
            assert "/v2/" in url
            codes = [f"v{i}" for i in range(self.video_count)]
            start = (params["page"] - 1) * params["per_page"]
            return {"data": {"video_pages": {"list": [{"content_code": c} for c in codes[start:start + params["per_page"]]]}}}
        if url.endswith("/fanclub_sites/5/live_pages"):
            return {"data": {"video_pages": {"list": [{"content_code": f"live_type{params['live_type']}"}]}}}
        if url.endswith("/video_pages/v1"):
            return {"data": {"video_page": {"title": "T", "site": headers["fc_site_id"]}}}
        return {"error": {}}


@pytest.fixture
def site(monkeypatch):
    fake = FakeSite()
    monkeypatch.setattr(requests.Session, "request", lambda session, *a, **k: fake.request(session, *a, **k))
    return fake


def test_get_video_reuses_settings_and_channels(site):
    client = SheetaClient("ex.jp")
    for _ in range(3):
        video = client.get_video("v1", "ch")
    assert (video.title, video.url, video.raw["site"]) == ("T", "https://ex.jp/ch/video/v1", "5")
    assert len(site.calls) == 2 + 3


@pytest.mark.parametrize("count", [0, 3, 100, 101, 250])
def test_list_videos_follows_all_pages(site, count):
    site.video_count = count
    videos = SheetaClient("ex.jp").list_videos("ch")
    assert [v.content_id for v in videos] == [f"v{i}" for i in range(count)]


def test_list_videos_raises_on_http_error(site):
    site.fail_on = "video_pages"
    with pytest.raises(ApiError):
        SheetaClient("ex.jp").list_videos("ch")


def test_list_lives(site):
    client = SheetaClient("ex.jp")
    assert [v.url for v in client.list_lives_now("ch")] == ["https://ex.jp/ch/live/live_type1"]
    assert [v.url for v in client.list_lives_schedule("ch")] == ["https://ex.jp/ch/live/live_type2"]


def test_single_channel_site_uses_id_from_settings(site):
    site.settings |= {"channel": False, "fanclub_site_id": "9"}
    assert SheetaClient("ex.jp").get_fanclub_site_id() == "9"


@pytest.mark.parametrize("channel_id", [None, "unknown"])
def test_unknown_channel(site, channel_id):
    with pytest.raises(ApiError):
        SheetaClient("ex.jp").get_fanclub_site_id(channel_id)


def test_missing_data_raises_api_error(site):
    with pytest.raises(ApiError):
        SheetaClient("ex.jp").get_comments_user_token("v1")
