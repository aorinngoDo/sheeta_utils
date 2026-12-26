# sheeta_utils

sheeta サイトからデータを取得するための最低限のユーティリティ (自分用)

minimal utility for getting data from the sheeta site. (for me)

Python 3.10 以上が必要. `fake-useragent` があれば User-Agent の生成に使う.

## インストール

利用側の `pyproject.toml` に, タグを指定して依存として書く.

```toml
[project]
dependencies = ["sheeta-utils @ git+https://github.com/aorinngoDo/sheeta_utils.git@v1.0.0"]
```

uv なら次のコマンドでも追加できる.

```shell
uv add "sheeta-utils @ git+https://github.com/aorinngoDo/sheeta_utils.git" --tag v1.0.0
```

サブモジュールとして直接 import する使い方には対応しない.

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

## 開発

```shell
uv run pytest
```

利用側のプロジェクトと同時に編集するときは, 利用側の仮想環境に編集可能な状態で入れると push せずに試せる.

```shell
uv pip install -e ../sheeta_utils
```

リリースするときは `pyproject.toml` の `version` を上げ, 同じ番号のタグ (`v1.0.0` など) を push する.
