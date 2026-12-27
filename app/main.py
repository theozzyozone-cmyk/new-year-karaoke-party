from __future__ import annotations
import asyncio, io, secrets, time
from pathlib import Path
from typing import Any
import qrcode
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, StreamingResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

BASE = Path(__file__).parent
ROOMS: dict[str, dict[str, Any]] = {}
LOCK = asyncio.Lock()

def room_code() -> str:
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "".join(secrets.choice(alphabet) for _ in range(6))

def youtube_id(value: str) -> str | None:
    value = value.strip()
    if len(value) == 11 and all(c.isalnum() or c in "-_" for c in value):
        return value
    from urllib.parse import urlparse, parse_qs
    try:
        u = urlparse(value)
        host = (u.hostname or "").lower()
        if host in {"youtu.be", "www.youtu.be"}:
            candidate = u.path.strip("/").split("/")[0]
        elif host.endswith("youtube.com") or host.endswith("youtube-nocookie.com"):
            if u.path == "/watch":
                candidate = parse_qs(u.query).get("v", [""])[0]
            elif u.path.startswith(("/embed/", "/shorts/", "/live/")):
                candidate = u.path.split("/")[2]
            else:
                return None
        else:
            return None
        return candidate if len(candidate) == 11 and all(c.isalnum() or c in "-_" for c in candidate) else None
    except Exception:
        return None

async def snapshot(code: str):
    room = ROOMS.get(code)
    if not room:
        raise HTTPException(404, "ไม่พบห้องนี้ หรือห้องถูกปิดแล้ว")
    return {"code": code, "name": room["name"], "queue": room["queue"], "current": room["current"], "closed": room["closed"], "updated": room["updated"]}

async def broadcast(code: str):
    room = ROOMS.get(code)
    if room:
        room["updated"] = time.time()
        room["version"] += 1
        room["event"].set()

class CreateRoom(BaseModel):
    name: str = Field(default="NEW YEAR PARTY", max_length=48)
class JoinRoom(BaseModel):
    nickname: str = Field(min_length=1, max_length=24)
class AddSong(BaseModel):
    nickname: str = Field(min_length=1, max_length=24)
    url: str = Field(min_length=1, max_length=500)
class RoomAction(BaseModel):
    token: str

app = FastAPI(title="NEW YEAR KARAOKE PARTY", version="1.0.0")
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")

@app.get("/")
async def home(): return FileResponse(BASE / "static" / "index.html")
@app.get("/host")
async def host(): return FileResponse(BASE / "static" / "host.html")
@app.get("/guest")
async def guest(): return FileResponse(BASE / "static" / "guest.html")
@app.get("/health")
async def health(): return {"ok": True}

@app.post("/api/rooms")
async def create_room(payload: CreateRoom, request: Request):
    async with LOCK:
        code = room_code()
        while code in ROOMS: code = room_code()
        token = secrets.token_urlsafe(24)
        ROOMS[code] = {"name": payload.name.strip() or "NEW YEAR PARTY", "token": token, "queue": [], "current": None, "closed": False, "updated": time.time(), "version": 0, "event": asyncio.Event(), "guests": set()}
    base = str(request.base_url).rstrip("/")
    return {"code": code, "token": token, "guest_url": f"{base}/guest?room={code}", "host_url": f"{base}/host?room={code}"}

@app.post("/api/rooms/{code}/join")
async def join(code: str, payload: JoinRoom):
    room = ROOMS.get(code.upper())
    if not room or room["closed"]: raise HTTPException(404, "ห้องนี้ไม่พร้อมใช้งาน")
    room["guests"].add(payload.nickname.strip())
    await broadcast(code.upper())
    return {"ok": True, "nickname": payload.nickname.strip()}

@app.get("/api/rooms/{code}")
async def get_room(code: str): return await snapshot(code.upper())

@app.get("/api/rooms/{code}/qr")
async def qr(code: str, request: Request):
    room = ROOMS.get(code.upper())
    if not room or room["closed"]: raise HTTPException(404, "ไม่พบห้อง")
    url = f"{str(request.base_url).rstrip('/')}/guest?room={code.upper()}"
    image = qrcode.make(url)
    buf = io.BytesIO(); image.save(buf, format="PNG")
    return Response(buf.getvalue(), media_type="image/png")

@app.post("/api/rooms/{code}/songs")
async def add_song(code: str, payload: AddSong):
    code = code.upper(); room = ROOMS.get(code)
    if not room or room["closed"]: raise HTTPException(404, "ห้องนี้ปิดแล้ว")
    vid = youtube_id(payload.url)
    if not vid: raise HTTPException(400, "ลิงก์ไม่ถูกต้อง กรุณาใช้ลิงก์ YouTube")
    if len(room["queue"]) >= 100: raise HTTPException(400, "คิวเพลงเต็มแล้ว (สูงสุด 100 เพลง)")
    all_ids = {s["video_id"] for s in room["queue"]}
    if room["current"]: all_ids.add(room["current"]["video_id"])
    if vid in all_ids: raise HTTPException(409, "เพลงนี้อยู่ในคิวแล้ว")
    song = {"id": secrets.token_hex(6), "video_id": vid, "nickname": payload.nickname.strip(), "added_at": time.time()}
    room["queue"].append(song); await broadcast(code)
    return {"ok": True, "song": song, "queue_length": len(room["queue"])}

def require_host(code: str, token: str):
    room = ROOMS.get(code.upper())
    if not room or not secrets.compare_digest(room["token"], token): raise HTTPException(403, "ไม่มีสิทธิ์ควบคุมห้อง")
    return room

@app.post("/api/rooms/{code}/next")
async def next_song(code: str, payload: RoomAction):
    room = require_host(code, payload.token)
    room["current"] = room["queue"].pop(0) if room["queue"] else None
    await broadcast(code.upper())
    return {"ok": True, "current": room["current"]}

@app.delete("/api/rooms/{code}/songs/{song_id}")
async def remove_song(code: str, song_id: str, token: str):
    room = require_host(code, token)
    room["queue"] = [s for s in room["queue"] if s["id"] != song_id]
    await broadcast(code.upper())
    return {"ok": True}

@app.post("/api/rooms/{code}/close")
async def close_room(code: str, payload: RoomAction):
    room = require_host(code, payload.token)
    room["closed"] = True; room["queue"] = []; room["current"] = None
    await broadcast(code.upper())
    return {"ok": True}

@app.get("/api/rooms/{code}/events")
async def events(code: str, request: Request):
    code = code.upper()
    if code not in ROOMS: raise HTTPException(404, "ไม่พบห้อง")
    async def stream():
        last = -1
        while not await request.is_disconnected():
            room = ROOMS.get(code)
            if not room: break
            if room["version"] != last:
                last = room["version"]
                data = await snapshot(code)
                import json
                yield f"event: state\\ndata: {json.dumps(data, ensure_ascii=False)}\\n\\n"
            room["event"].clear()
            try: await asyncio.wait_for(room["event"].wait(), timeout=15)
            except asyncio.TimeoutError: yield ": keep-alive\\n\\n"
    return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
