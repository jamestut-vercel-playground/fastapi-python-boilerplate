from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
import asyncio
import json

app = FastAPI()
app.mount("/public", StaticFiles(directory="public"), name="public")

PASSWORD = "Hello768"


@app.post("/auth")
async def auth(payload: dict):
    if payload.get("password") != PASSWORD:
        raise HTTPException(status_code=401, detail="Invalid password")
    return {"ok": True}


@app.post("/exec")
async def exec_command(payload: dict):
    if payload.get("password") != PASSWORD:
        raise HTTPException(status_code=401, detail="Invalid password")

    command = payload.get("command", "").strip()
    if not command:
        raise HTTPException(status_code=400, detail="No command")

    async def stream():
        proc = await asyncio.create_subprocess_shell(
            command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
        try:
            while True:
                line = await proc.stdout.readline()
                if not line:
                    break
                yield f"data: {line.decode(errors='replace').rstrip()}\n\n"
            await proc.wait()
            yield f"data: [exit code: {proc.returncode}]\n\n"
        except asyncio.CancelledError:
            proc.kill()
            await proc.wait()
            raise

    return StreamingResponse(stream(), media_type="text/event-stream")


@app.get("/")
async def root():
    return FileResponse("public/index.html")
