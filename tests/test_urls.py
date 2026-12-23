import pytest

from sheeta_utils import InvalidUrlError, PageType, SheetaUrl, parse_url

VIDEO, LIVE, CHANNEL = PageType.VIDEO, PageType.LIVE, PageType.CHANNEL


@pytest.mark.parametrize("url, expected", [
    ("https://ex.jp/ch/video/smA1", SheetaUrl("ex.jp", VIDEO, "ch", "smA1")),
    ("https://ex.jp/ch/audio/smA1", SheetaUrl("ex.jp", VIDEO, "ch", "smA1")),
    ("https://ex.jp/video/smA1", SheetaUrl("ex.jp", VIDEO, None, "smA1")),
    ("https://ex.jp/ch/live/smA1", SheetaUrl("ex.jp", LIVE, "ch", "smA1")),
    ("https://ex.jp/live/smA1", SheetaUrl("ex.jp", LIVE, None, "smA1")),
    ("https://ex.jp/ch", SheetaUrl("ex.jp", CHANNEL, "ch")),
    ("https://ex.jp/ch/", SheetaUrl("ex.jp", CHANNEL, "ch")),
    ("https://ex.jp/ch/videos?tag=a", SheetaUrl("ex.jp", CHANNEL, "ch", tag="a")),
    ("https://ex.jp", SheetaUrl("ex.jp", CHANNEL)),
    ("https://ex.jp/", SheetaUrl("ex.jp", CHANNEL)),
    ("https://ex.jp/videos", SheetaUrl("ex.jp", CHANNEL)),
    ("https://ex.jp/videos/?tag=a", SheetaUrl("ex.jp", CHANNEL, tag="a")),
])
def test_parse_url(url, expected):
    assert parse_url(url) == expected


@pytest.mark.parametrize("url", [
    "", "None", "http://ex.jp/ch", "https://", "https://[", "https://ex.jp/ch/lives", "https://ex.jp/ch/video/a-b",
])
def test_parse_url_rejects(url):
    with pytest.raises(InvalidUrlError):
        parse_url(url)
