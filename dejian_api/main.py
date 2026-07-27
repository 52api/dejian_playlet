"""
Dejian Drama API v1.0
=====================
短剧全集数据接口 (FastAPI + aiohttp)
监听 0.0.0.0:5002

端点:
  GET|POST /?id=54013385

内部调用 dejian_signature (127.0.0.1:5000) 生成签名

短剧 API: /bookstore/short_play/v1/episode_list/for_dj
分页参数: start_id, end_id (一次性取全集: start_id=1, end_id=9999)
"""

import time
import random
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import aiohttp

app = FastAPI(title="Dejian Drama API", version="1.0")

SIGN_SVC = "http://127.0.0.1:5000"
API_HOST = "https://api-dj.palmestore.com"
DRAMA_PATH = "/bookstore/short_play/v1/episode_list/for_dj"

COMMON_PARAMS = {
    "p2": "124298", "p3": "25295056", "p4": "501656",
    "p5": "16", "p7": "4f2cee7154bc8730", "p9": "460000",
    "p16": "PGAM10", "p21": "3", "p22": "12", "p24": "0",
    "p25": "25295256", "p29": "zy4248ba",
    "p31": "4f2cee7154bc8730", "p33": "com.chaozh.iReader.dj",
    "p34": "navigation_gesture_on",
    "pc": "10", "rgt": "7",
    "usr": "j251544021",
    "zyeid": "619c2e2d-eafd-486c-87bf-178f0e9b0182",
}

UA = "Dalvik/2.1.0 (Linux; U; Android 12; PGAM10 Build/95b4616.0)"
APP_ID = "zy4248ba"


async def get_sign(session, path, params):
    async with session.post(
        f"{SIGN_SVC}/sign", json={"path": path, "params": params},
        timeout=aiohttp.ClientTimeout(total=10),
    ) as resp:
        return await resp.json()


async def fetch_api(session, path, params, sign_data):
    headers = {
        "Host": "api-dj.palmestore.com", "User-Agent": UA,
        "X-AppId": APP_ID, "X-SIG-Timestamp": str(sign_data["timestamp"]),
        "X-SIG-Alg": "RSA-SHA256", "X-SIG-Sign": sign_data["sign"],
        "X-SIG-Ver": "v1.1", "X-SIG-Sec": sign_data["sec"],
        "Accept-Encoding": "gzip",
    }
    url = f"{API_HOST}{path}"
    async with session.get(url, params=params, headers=headers,
                           timeout=aiohttp.ClientTimeout(total=15)) as resp:
        return await resp.json()


def _format_duration(seconds):
    """秒数转中文: 3660 → '1小时1分钟0秒'"""
    try:
        s = int(seconds)
    except (ValueError, TypeError):
        return str(seconds)
    h = s // 3600
    m = (s % 3600) // 60
    sec = s % 60
    parts = []
    if h > 0:
        parts.append(f"{h}小时")
    if m > 0:
        parts.append(f"{m}分钟")
    parts.append(f"{sec}秒")
    return "".join(parts)


async def fetch_episodes(id: str, end_id: str = "9999"):
    """获取短剧全集 (自动分页)"""
    all_episodes = []
    name = ""
    total = 0
    step = 30
    offset = 1

    async with aiohttp.ClientSession() as session:
        # 第一次请求探测总数
        first_params = _build_drama_params(id, 1, step)
        sign_data = await get_sign(session, DRAMA_PATH, first_params)
        data = await fetch_api(session, DRAMA_PATH, first_params, sign_data)
        body = data.get("body") or {}
        total = body.get("target_count", 0)
        name = body.get("name", "")
        all_episodes.extend(body.get("episode_list", []))

        # 后续分页
        offset = step + 1
        while offset <= total:
            params = _build_drama_params(id, offset, min(offset + step - 1, total))
            sign_data = await get_sign(session, DRAMA_PATH, params)
            data = await fetch_api(session, DRAMA_PATH, params, sign_data)
            body = data.get("body") or {}
            eps = body.get("episode_list", [])
            if not eps:
                break
            all_episodes.extend(eps)
            offset += step

    result = {
        "id": id,
        "name": name,
        "total": total,
        "episodes": [],
    }
    for ep in all_episodes:
        result["episodes"].append({
            "order": ep.get("order"),
            "name": ep.get("name"),
            "play_url": ep.get("play_url"),
            "duration": _format_duration(ep.get("duration", 0)),
            "cover_url": ep.get("cover"),
        })
    return result


def _build_drama_params(id, start_id, end_id):
    now = int(time.time() * 1000)
    params = dict(COMMON_PARAMS)
    params["p1"] = str(now) + str(random.randint(100000, 999999))
    params["play_id"] = id
    params["start_id"] = str(start_id)
    params["end_id"] = str(end_id)
    params["privacy_policy"] = "true"
    return params


@app.api_route("/", methods=["GET", "POST"])
async def drama_api(request: Request):
    """GET + POST (JSON/form-data) 统一入口"""
    qp = request.query_params
    body = None
    if request.method == "POST":
        ct = request.headers.get("content-type", "")
        if "application/json" in ct:
            try:
                body = await request.json()
            except Exception:
                pass
        else:
            try:
                form = await request.form()
                body = dict(form)
            except Exception:
                pass

    id = qp.get("id") or (body or {}).get("id", "")
    end_id = qp.get("end_id") or (body or {}).get("end_id", "9999")
    if not id:
        return JSONResponse({"error": "id is required"}, status_code=400)

    data = await fetch_episodes(id, end_id)
    return JSONResponse(content=data)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "dejian_drama_api"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=5002)
