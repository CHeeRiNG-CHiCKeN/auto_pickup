from fastapi import FastAPI, HTTPException, Form, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
import os
import yaml
from typing import List

app = FastAPI()

# --- 연결 관리자 (ROS 차량 관리) ---
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: str):
        # 연결된 모든 차량에게 메시지 전송
        for connection in self.active_connections:
            await connection.send_text(message)

manager = ConnectionManager()
# ----------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).parent

# --- 1. 기본 페이지 ---
@app.get("/")
def index():
    path = BASE_DIR / "statics" / "index.html"
    if not path.exists(): return HTMLResponse("index.html 없음", 404)
    return HTMLResponse(content=path.read_text(encoding="utf-8"), status_code=200)

# --- 2. 호출 예약 (사용자 정보 입력) ---
@app.get("/호출예약")
def reservation():
    path = BASE_DIR / "statics" / "reservation_1.html"
    return HTMLResponse(content=path.read_text(encoding="utf-8"), status_code=200)

@app.post("/호출예약")
async def post_reservation(
    name: str = Form(...), 
    phone: int = Form(...), 
    user_id: str = Form(...), 
    emergency: int = Form(...), 
    passengers: int = Form(...), 
    assist: bool = Form(False)
):
    new_data = {
        user_id: {
            "name": name, 
            "phone": phone, 
            "emergency": emergency, 
            "passengers": passengers, 
            "assist": assist
        }
    }
    file_path = BASE_DIR / "userinfo.yml"
    
    if file_path.exists():
        with file_path.open("r", encoding="utf-8") as f: existing = yaml.safe_load(f) or {}
    else: existing = {}
    
    existing.update(new_data)
    with file_path.open("w", encoding="utf-8") as f: yaml.dump(existing, f, allow_unicode=True, sort_keys=False)
    
    # ID를 가지고 다음 페이지로 이동
    return HTMLResponse(f"""<script>window.location.href = '/호출위치선택?user_id={user_id}';</script>""")


# --- 3. 호출 위치 선택 (여기서는 저장만 함!) ---
@app.get("/호출위치선택")
def location():
    path = BASE_DIR / "statics" / "reservation_2.html"
    return HTMLResponse(content=path.read_text(encoding="utf-8"), status_code=200)

@app.post("/호출위치선택")
async def post_LocationTime(
    user_id: str = Form(...), 
    start: str = Form(...),   # [추가] 출발지
    end: str = Form(...),     # [추가] 목적지
    date: str = Form(...), 
    arrival_time: str = Form(...)
):
    print(f"--> [페이지2] 예약 정보 저장: {user_id} | {start} -> {end}")

    # 1. 파일 저장
    new_data = {
        user_id: {
            "start": start,
            "end": end,
            "date": date, 
            "time": arrival_time
        }
    }
    file_path = BASE_DIR / "reservation.yml"
    
    if file_path.exists():
        with file_path.open("r", encoding="utf-8") as f: existing = yaml.safe_load(f) or {}
    else: existing = {}
    
    existing.update(new_data)
    with file_path.open("w", encoding="utf-8") as f: yaml.dump(existing, f, allow_unicode=True, sort_keys=False)

    # [수정] ROS 전송 없이, user_id를 달고 페이지 3으로 이동
    return HTMLResponse(f"""
        <script>
          window.location.href = "/경로및소요시간?user_id={user_id}";
        </script>
    """)


# --- 4. 경로 및 소요시간 (여기서 완료 버튼 누르면 전송!) ---
@app.get("/경로및소요시간")
def time():
    path = BASE_DIR / "statics" / "reservation_3.html"
    return HTMLResponse(content=path.read_text(encoding="utf-8"), status_code=200)

# ★★★ [신규 추가] 페이지 3 완료 버튼 처리 ★★★
@app.post("/예약완료")
async def complete_reservation(user_id: str = Form(...)):
    print(f"--> [페이지3] 완료 버튼 클릭됨. 전송 요청 ID: {user_id}")
    
    # 1. 파일에서 저장된 정보(start, end) 꺼내기
    file_path = BASE_DIR / "reservation.yml"
    if not file_path.exists():
        return JSONResponse({"status": "error", "message": "예약 정보 파일이 없습니다."})

    with file_path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    
    user_data = data.get(user_id)
    if not user_data:
        return JSONResponse({"status": "error", "message": "해당 ID의 예약 정보가 없습니다."})

    start_val = user_data.get("start")
    end_val = user_data.get("end")

    # 2. ★ ROS(차량)에게 데이터 쏘기 ★
    msg_to_ros = f"CALL:{user_id},{start_val},{end_val}"
    await manager.broadcast(msg_to_ros)
    
    print(f"--> [서버 -> ROS] 전송 완료: {msg_to_ros}")

    return JSONResponse({"status": "success", "message": "차량 호출이 완료되었습니다!"})


# --- 5. 예약 확인 ---
@app.get("/예약확인")
def check():
    path = BASE_DIR / "statics" / "check_number.html"
    return HTMLResponse(content=path.read_text(encoding="utf-8"), status_code=200)

@app.get("/예약정보확인")
def check_res():
    path = BASE_DIR / "statics" / "check_reservation.html"
    return HTMLResponse(content=path.read_text(encoding="utf-8"), status_code=200)

# --- WebSocket (ROS 연결용) ---
@app.websocket("/ws/vehicle/{vehicle_id}")
async def vehicle_socket(websocket: WebSocket, vehicle_id: str):
    await manager.connect(websocket)
    print(f"✅ [SYSTEM] 차량 연결됨: {vehicle_id}")
    try:
        while True:
            data = await websocket.receive_text()
            print(f"📩 [차량 -> 서버] {data}")
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        print(f"⚠️ [SYSTEM] 차량 연결 끊김: {vehicle_id}")