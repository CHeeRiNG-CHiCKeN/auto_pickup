from fastapi import FastAPI, Form, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from pathlib import Path
import os, yaml


app = FastAPI()
BASE_DIR = Path(__file__).parent

@app.get("/")
def index():
    path = Path(__file__).parent / "statics" / "index.html" 
    html_content = path.read_text(encoding = "utf-8")
    return HTMLResponse(content = html_content, status_code = 200)

@app.get("/호출예약")
def reservation():
    path = Path(__file__).parent / "statics" / "reservation_1.html" 
    html_content = path.read_text(encoding = "utf-8")
    return HTMLResponse(content = html_content, status_code = 200)
@app.post("/호출예약")
async def post_reservation(
    name: str = Form(...),
    phone: str = Form(...),
    emergency: str = Form(...),
    user_id: str = Form(...),
    passengers: int = Form(...)
):
    # 새로 받은 예약 데이터
    new_data = {
        user_id: {   # id를 key로 사용
            "name": name,
            "phone": phone,
            "emergency": emergency,
            "passengers": passengers
        }
    }

    file_path = BASE_DIR / "reservation.yml"

    # 기존 YAML 불러오기
    if file_path.exists():
        with file_path.open("r", encoding="utf-8") as f:
            existing = yaml.safe_load(f) or {}
        name_value = existing.get(user_id, {}).get("name")
        phone_value = existing.get(user_id, {}).get("phone")
    else:
        existing = {}

    # ID 확인 ()
    if user_id not in existing:       
        return HTMLResponse("""
                                <script>
                                    alert("등록되지 않은 ID입니다");
                                    window.location.href = "/호출예약";  // ← 완료 후 다시 폼 페이지로 이동
                                </script>
                            """)
    elif (user_id in existing) and (name == 'empty') and (phone == 'empty'):
        existing.update(new_data)

        with file_path.open("w", encoding="utf-8") as f:
            yaml.dump(existing, f, allow_unicode=True, sort_keys=False)
 
        return HTMLResponse("""
                                <script>
                                    alert("예약이 저장되었습니다");
                                    window.location.href = "/호출예약";  // ← 완료 후 다시 폼 페이지로 이동
                                </script>
                            """)
    elif (user_id in existing) and (phone == phone_value) and (name == name_value):
        existing.update(new_data)

        with file_path.open("w", encoding="utf-8") as f:
            yaml.dump(existing, f, allow_unicode=True, sort_keys=False)

        return HTMLResponse("""
                                <script>
                                    alert("정보가 업데이트 되었습니다");
                                    window.location.href = "/호출예약";  // ← 완료 후 다시 폼 페이지로 이동
                                </script>
                            """)

@app.get("/호출위치선택")
def location():
    path = Path(__file__).parent / "statics" / "reservation_2.html" 
    html_content = path.read_text(encoding = "utf-8")
    return HTMLResponse(content = html_content, status_code = 200)

@app.get("/호출날짜및시간")
def time():
    path = Path(__file__).parent / "statics" / "reservation_3.html" 
    html_content = path.read_text(encoding = "utf-8")
    return HTMLResponse(content = html_content, status_code = 200)


@app.get("/예약확인")
def check():
    path = Path(__file__).parent / "statics" / "check.html" 
    html_content = path.read_text(encoding = "utf-8")
    return HTMLResponse(content = html_content, status_code = 200)

@app.get("/음성안내모드")
def voicemode():
    return "hello"

@app.websocket("/ws/vehicle/{vehicle_id}")
async def vehicle_socket(websocket: WebSocket, vehicle_id: str):
    # 연결 수락
    await websocket.accept()
    print(f"차량 {vehicle_id} 연결됨")

    try:
        # 연결 유지 중 계속 메시지 주고받기
        while True:
            msg = await websocket.receive_text()  # 클라이언트 -> 서버
            print(f"[{vehicle_id}] 수신: {msg}")
            await websocket.send_text(f"서버 응답: {msg}")  # 서버 -> 클라이언트

    except WebSocketDisconnect:
        # 연결 끊김 감지
        print(f"차량 {vehicle_id} 연결 종료")


