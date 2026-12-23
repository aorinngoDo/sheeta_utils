# sheeta_utils

sheeta サイトからデータを取得するための最低限のユーティリティ (自分用)

minimal utility for getting data from the sheeta site. (for me)

Python 3.10 以上と `requests` が必要. `fake_useragent` があれば User-Agent の生成に使う.

## 使い方

```python
from sheeta_utils import PageType, SheetaClient, parse_url

url = parse_url("https://nicochannel.jp/kaorin")   # 通信なし
client = SheetaClient(url.domain)                   # 同じサイトなら使い回す

if url.page_type is PageType.CHANNEL:
    videos = client.list_videos(url.channel_id, url.tag)
else:
    video = client.get_video(url.content_id, url.channel_id)
    print(video.title, video.raw)
```

失敗時は `SheetaError` の派生クラス (`InvalidUrlError`, `ApiError`) を送出する.

## 旧 API からの移行

| 旧 | 新 |
|---|---|
| `get_sheeta_class_type(url)` | `parse_url(url).page_type` (文字列は `.value`) |
| `get_sheeta_class(url)` | `parse_url(url)` と `page_type` での分岐 |
| `SheetaVideo(url)` + `get_video_info()` | `client.get_video(content_id, channel_id)` |
| `video_info_dump["data"]["video_page"]` | `video.raw` |
| `SheetaChannel(url)` + `get_videos_list()` | `client.list_videos(channel_id, tag)` |
| 同 + `get_lives_now_list()` | `client.list_lives_now(channel_id, tag)` |
| 同 + `get_lives_schedule_list()` | `client.list_lives_schedule(channel_id, tag)` |
| `video_dumps` / `live_dumps` の各要素 | `video.raw` |
| `site_settings`, `base_domain` | `client.site_settings`, `client.domain` |
| `fcid` (int または str) | `client.get_fanclub_site_id(channel_id)` (常に str) |
| `requests.get(..., headers=base_headers)` | `client.request_json("GET", url, ...)` |
| `except ValueError` | `except SheetaError` |

## テスト

クローン先のディレクトリ名は `sheeta_utils` にする (ディレクトリ自体がパッケージのため).

```shell
pip install pytest requests
pytest
```
