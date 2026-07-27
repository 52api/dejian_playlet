# Dejian Bookstore

得间小说书店找剧服务，提供排行榜和按分类获取短剧列表功能。

**依赖 `dejian_signature` (端口 5000)，必须先启动签名服务。**

## 快速启动

```bash
pip install -r requirements.txt

# 先启动签名服务
cd ../dejian_signature && python app.py &

# 启动书店服务
python main.py                     # 监听 0.0.0.0:5001
```

## API

### `GET/POST /`

统一入口，支持 GET query string 和 POST (JSON / form-data)。

**参数:**

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `type` | string | `top` | `top` 找剧分类 / `list` 分类下短剧列表 |
| `key` | string | `channel_01b13c78` | 分类频道 key，仅 `type=list` 生效 |
| `page` | int | `1` | 页码，仅 `type=list` 生效 |

---

### `type=top` — 找剧（排行榜分类）

获取所有短剧分类频道列表。

```bash
curl "http://127.0.0.1:5001/?type=top"
```

```json
{
  "lists": [
    {"title": "热门推荐", "key": "channel_01b13c78"},
    {"title": "新书精选", "key": "channel_576d59fd"},
    {"title": "职场婚恋", "key": "channel_b83df719"}
  ]
}
```

每个分类的 `key` 可用于 `type=list` 获取该分类下的短剧列表。

---

### `type=list` — 分类短剧列表

获取指定分类下的短剧列表，支持翻页。

```bash
# 默认分类
curl "http://127.0.0.1:5001/?type=list"

# 指定分类 + 翻页
curl "http://127.0.0.1:5001/?type=list&key=channel_576d59fd&page=2"

# POST JSON
curl -X POST http://127.0.0.1:5001/ \
  -H "Content-Type: application/json" \
  -d '{"type":"list","key":"channel_01b13c78","page":1}'
```

```json
{
  "lists": [
    {
      "id": 54006363,
      "name": "短剧名称",
      "cover": "https://...",
      "current_count": 80,
      "target_count": 80,
      "favor_count": "1.2万",
      "collect_count": "3.5万",
      "introduce": "简介",
      "zy_record_numer": "120",
      "yk_record_numer": "95"
    }
  ]
}
```

## 分类频道配置

不同频道对应不同 API 参数，从抓包提取：

| key | source | arithmetic_id | 来源 |
|-----|--------|---------------|------|
| `channel_01b13c78` | `0` | 无 | 默认频道 |
| `channel_576d59fd` | `1` | `a1b3313c3315d3317t3337` | list1.txt |

新增频道在 `LIST_KEY_CONFIG` 中配置即可。

## 项目文件

```
dejian_bookstore/
├── main.py              # FastAPI 服务
├── test_all.py          # 全功能测试
├── requirements.txt     # fastapi, aiohttp, uvicorn
└── README.md            # 本文档
```
