from fastapi import FastAPI, HTTPException, Form, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from pathlib import Path
import os, yaml
from typing import Optional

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
        with file_path.open("r", encoding="utf-8") as f:
            existing = yaml.safe_load(f) or {}
    else:
        existing = {}

    if user_id not in existing:
        return HTMLResponse("""
            <script>
              alert("등록되지 않은 ID입니다");  
              location.href="/호출예약";
            </script>
        """)

    # 안전하게 현재 등록된 값 꺼내기
    name_value = existing.get(user_id, {}).get("name")
    phone_value = existing.get(user_id, {}).get("phone")

    if (user_id in existing) & (name_value == 'empty' and phone_value == 'empty'):
        existing.update(new_data)
        with file_path.open("w", encoding="utf-8") as f:
            yaml.dump(existing, f, allow_unicode=True, sort_keys=False)
        return HTMLResponse(f"""
            <script>
              alert("정보 업데이트 성공!");
              location.href="/호출예약";   
              window.location.href = '/호출위치선택?user_id={user_id}';  
            </script>
        """)

    elif (user_id in existing) & (name_value == name and phone_value == phone):
        existing.update(new_data)
        with file_path.open("w", encoding="utf-8") as f:
            yaml.dump(existing, f, allow_unicode=True, sort_keys=False)
        return HTMLResponse(f"""
            <script>
              alert("본인인증 완료!");
              location.href="/호출예약"; 
              window.location.href = "/호출위치선택?user_id={user_id}";
            </script>
        """)

    return HTMLResponse("""
        <script>
          alert("예약자 정보가 일치하지 않습니다");
          location.href="/호출예약";
        </script>
    """)

@app.get("/호출위치선택")
def location():
    path = Path(__file__).parent / "statics" / "reservation_2.html" 
    html_content = path.read_text(encoding = "utf-8")
    return HTMLResponse(content = html_content, status_code = 200)
@app.post("/호출위치선택")
async def post_LocationTime(
    user_id: str = Form(...), 
    date: str = Form(...), 
    arrival_time: str = Form(...)
):
    print(f"날짜: {date}")
    print(f"시간: {arrival_time}")

    new_data = {
        user_id: {
            "date": date, 
            "time": arrival_time
        }
    }

    file_path = BASE_DIR / "reservation.yml"

    if file_path.exists():
        with file_path.open("r", encoding="utf-8") as f:
            existing = yaml.safe_load(f) or {}
    else:
        existing = {}

    existing.update(new_data)
    with file_path.open("w", encoding="utf-8") as f:
        yaml.dump(existing, f, allow_unicode=True, sort_keys=False)

    return HTMLResponse("""
        <script>
          alert("날짜와 시간이 저장되었습니다!");
          window.location.href = "/경로및소요시간";  // 다음 페이지로
        </script>
    """)

@app.get("/경로및소요시간")
def time():
    path = Path(__file__).parent / "statics" / "reservation_3.html" 
    html_content = path.read_text(encoding = "utf-8")
    return HTMLResponse(content = html_content, status_code = 200)


@app.get("/예약확인")
def check():
    path = Path(__file__).parent / "statics" / "check_number.html" 
    html_content = path.read_text(encoding = "utf-8")
    return HTMLResponse(content = html_content, status_code = 200)
@app.post("/예약확인")
async def post_reservation(
    checkcode: str = Form(...)
):
    file_path = BASE_DIR / "reservation.yml"

    if file_path.exists():
        with file_path.open("r", encoding="utf-8") as f:
            existing = yaml.safe_load(f) or {}
    else:
        existing = {}

    name_value = existing.get(checkcode, {}).get("name")
    phone_value = existing.get(checkcode, {}).get("phone")

    if (checkcode in existing) and name_value != 'empty' and phone_value != 'empty':
        return HTMLResponse(f"""
            <script>
            alert("식별번호가 확인되었습니다!");
            window.location.href = "/예약정보확인?code={checkcode}";
            </script>
        """)
    return HTMLResponse("""
            <script>
            alert("옳바르지 않은 식별번호입니다. \\n식별번호를 다시 확인해주세요.");
            window.location.href= "/예약확인";
            </script>
        """)

        

    

@app.get("/예약정보확인")
def check():
    path = Path(__file__).parent / "statics" / "check_reservation.html" 
    html_content = path.read_text(encoding = "utf-8")
    return HTMLResponse(content = html_content, status_code = 200)
# '예약확인'에서 받은 식별번호 => reservation.yml에 해당하는 밸류값
@app.get("/api/reservation")
async def get_reservation(code: str):
    """
    ?code=식별번호 로 요청하면 해당 예약 정보를 JSON으로 반환
    """
    file_path = BASE_DIR / "reservation.yml"

    if file_path.exists():
        with file_path.open("r", encoding="utf-8") as f:
            existing = yaml.safe_load(f) or {}
    else:
        existing = {}

    if code not in existing:
        raise HTTPException(status_code=404, detail="예약을 찾을 수 없습니다.")

    return existing[code]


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


