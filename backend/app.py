from contextlib import closing

import cv2
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from cam import (
    get_scan_status,
    record_presence,
    request_scan_reset,
    reset_attendance_session,
)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def home():
    return {"heath": "works fine!"}

@app.get("/scan/status")
def scan_status():
    return get_scan_status()

@app.get("/scan/reset")
def reset():  
    return request_scan_reset()

@app.post("/scan/session/reset")
def session_reset():
    return reset_attendance_session()

@app.get("/camera/stream")
def camera_stream():
    def generate_mjpeg():
        with closing(record_presence()) as frames:
            for frame in frames:
                ok, jpeg = cv2.imencode(".jpg", frame)
                if not ok:
                    continue

                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n\r\n"
                    + jpeg.tobytes()
                    + b"\r\n"
                )

    return StreamingResponse(
        generate_mjpeg(),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )