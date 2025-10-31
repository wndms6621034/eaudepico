import google.generativeai as genai
from google import genai
from google.genai import types
import pathlib
import re
import json
import requests
import base64
from bs4 import BeautifulSoup
import firebase_admin
from firebase_admin import credentials, firestore
import serial
import time

# ---------- 설정 영역 ----------
# Firebase 초기화
cred = credentials.Certificate("firebase_key.json")
firebase_admin.initialize_app(cred)
db = firestore.client()

# Spotify API
SPOTIFY_CLIENT_ID = "6998c8ed3bd14f6b8d226509d5f4893f"
SPOTIFY_CLIENT_SECRET = "c0382bdca6744787a738df37fbd2fedf"

# Genius API Token
GENIUS_TOKEN = "IK9DUzkItlCS1S9ymoDXCUz1-sIiDH8bE5Suf-HZwndA_U7-N5oIB9NmOUqvVRfO"

# Gemini API
client = genai.Client(api_key='AIzaSyDI29T8lDZU4xeFnkgIdLWb3Rn7djHveLY')

# 향료 리스트
top_notes = ["클린코튼", "피오니", "자스민", "일랑일랑"]
middle_notes = ["레몬", "자몽", "로즈마리", "페퍼민트"]
base_notes = ["샌달우드", "바닐라", "화이트머스크", "블랙머스크"]

def send_to_serial(parsed):
    try:
        ser = serial.Serial('/dev/cu.usbmodem1101', 9600)  # COM 포트는 환경에 따라 변경
        time.sleep(1)  # 포트 안정화 대기

        data = {
            "top_note": parsed["notes"]["top"],
            "middle_note": parsed["notes"]["middle"],
            "base_note": parsed["notes"]["base"]
        }

        ser.write((json.dumps(data) + '\n').encode('utf-8'))
        print("✅ 시리얼로 전송됨:", data)
        ser.close()
    except Exception as e:
        print("❌ 시리얼 통신 오류:", e)


# ---------- Spotify + Genius 가사 추출 ----------
def get_spotify_access_token(client_id, client_secret):
    token_url = "https://accounts.spotify.com/api/token"
    auth_str = f"{client_id}:{client_secret}"
    b64_auth_str = base64.b64encode(auth_str.encode()).decode()

    headers = {
        "Authorization": f"Basic {b64_auth_str}",
        "Content-Type": "application/x-www-form-urlencoded"
    }
    data = {
        "grant_type": "client_credentials"
    }
    response = requests.post(token_url, headers=headers, data=data)
    if response.status_code == 200:
        return response.json()["access_token"]
    else:
        print("❌ Spotify 토큰 요청 실패:", response.text)
        return None

def search_song_on_spotify(song_title, artist_name, token):
    query = f"track:{song_title} artist:{artist_name}"
    url = f"https://api.spotify.com/v1/search?q={requests.utils.quote(query)}&type=track&limit=1"
    headers = {
        "Authorization": f"Bearer {token}"
    }
    response = requests.get(url, headers=headers)
    if response.status_code != 200:
        print("❌ Spotify 검색 실패:", response.text)
        return None
    results = response.json().get("tracks", {}).get("items", [])
    if not results:
        print("❌ 노래를 찾을 수 없음.")
        return None
    track = results[0]
    return {
        "title": track["name"],
        "artist": track["artists"][0]["name"],
        "album": track["album"]["name"],
        "preview_url": track.get("preview_url", ""),
        "external_url": track["external_urls"]["spotify"]
    }

def get_lyrics_from_genius(song_title, artist_name):
    headers = {"Authorization": f"Bearer {GENIUS_TOKEN}"}
    search_url = "https://api.genius.com/search"
    params = {"q": f"{song_title} {artist_name}"}
    response = requests.get(search_url, params=params, headers=headers)

    if response.status_code != 200:
        print(f"Genius API 요청 실패: {response.text}")
        return None

    json_data = response.json()
    song_info = None
    for hit in json_data.get("response", {}).get("hits", []):
        if artist_name.lower() in hit["result"]["primary_artist"]["name"].lower():
            song_info = hit["result"]
            break
    if not song_info:
        print("❌ 일치하는 노래를 찾을 수 없음.")
        return None

    song_url = song_info["url"]
    html = requests.get(song_url).text
    soup = BeautifulSoup(html, "html.parser")
    lyrics_divs = soup.select("div[class^='Lyrics__Container']")
    lyrics = "\n".join([div.get_text(separator="\n") for div in lyrics_divs])
    return lyrics.strip()

def get_lyrics_using_spotify(song_title, artist_name):
    token = get_spotify_access_token(SPOTIFY_CLIENT_ID, SPOTIFY_CLIENT_SECRET)
    if not token:
        return None
    track_info = search_song_on_spotify(song_title, artist_name, token)
    if not track_info:
        return None
    print("🎵 Spotify 검색 결과:", track_info)
    return get_lyrics_from_genius(track_info["title"], track_info["artist"])

# ---------- 향수 결과 파싱 및 Firestore 저장 ----------
def parse_perfume_response(response_text):
    parts = re.findall(r"(\d\.)\s*(.+?)(?=(?:\n\d\.|\Z))", response_text, re.DOTALL)
    result = {
        "notes": {},
        "amounts_ml": {},
        "amounts_sec": {},
        "comment": ""
    }

    def extract_note_name(text):
        return text.split(":")[-1].strip() if ":" in text else text.strip()

    def extract_amount_value(text):
        match = re.search(r"([\d.]+)", text)
        return float(match.group(1)) if match else None

    for index, content in parts:
        content = content.strip()
        if index == "1.":
            notes = [extract_note_name(note) for note in content.split(",")]
            result["notes"] = {
                "top": notes[0] if len(notes) > 0 else None,
                "middle": notes[1] if len(notes) > 1 else None,
                "base": notes[2] if len(notes) > 2 else None
            }
        elif index == "2.":
            amounts = [amt.strip() for amt in content.split(",")]
            ml_top = extract_amount_value(amounts[0]) if len(amounts) > 0 else None
            ml_middle = extract_amount_value(amounts[1]) if len(amounts) > 1 else None
            ml_base = extract_amount_value(amounts[2]) if len(amounts) > 2 else None
            result["amounts_ml"] = {
                "top": ml_top, "middle": ml_middle, "base": ml_base
            }
            result["amounts_sec"] = {
                "top": round(ml_top / 0.6, 1) if ml_top else None,
                "middle": round(ml_middle / 0.6, 1) if ml_middle else None,
                "base": round(ml_base / 0.6, 1) if ml_base else None
            }
        elif index == "3.":
            result["comment"] = content
    return result

def save_to_firestore(parsed_result, song_title, singer_name):
    db.collection("perfume_recommendations").document().set({
        "song_title": song_title,
        "singer_name": singer_name,
        "top_note": parsed_result["notes"]["top"],
        "middle_note": parsed_result["notes"]["middle"],
        "base_note": parsed_result["notes"]["base"],
        "top_ml": parsed_result["amounts_ml"]["top"],
        "middle_ml": parsed_result["amounts_ml"]["middle"],
        "base_ml": parsed_result["amounts_ml"]["base"],
        "comment": parsed_result["comment"],
        "top_sec": parsed_result["amounts_sec"]["top"],
        "middle_sec": parsed_result["amounts_sec"]["middle"],
        "base_sec": parsed_result["amounts_sec"]["base"],
    })
    print("✅ Firestore에 저장 완료!")

# ---------- 메인 실행 ----------
def generate_perfume_from_song(song_title, singer_name):
    print("가사 찾는 중...")
    lyrics = get_lyrics_using_spotify(song_title, singer_name)
    if not lyrics:
        print("❌ 가사를 찾을 수 없어요. 종료합니다.")
        return {"error": "가사를 찾을 수 없습니다."}

    note_info = (
        f"내가 가진 향료는 다음과 같아:\n"
        f"- 탑 노트: {', '.join(top_notes)}\n"
        f"- 미들 노트: {', '.join(middle_notes)}\n"
        f"- 베이스 노트: {', '.join(base_notes)}\n"
        f"이 향료들 중에서 탑, 미들, 베이스 하나씩 추천해줘. "
        f"다른 향을 추천하고 싶다면 이 향료랑 비슷한 향을 이 향료들로 대체해야해. "
        f"그리고 탑, 미들, 베이스 향료 합쳐서 2ml인데, 각각 몇 ml로 섞어야 할지도 알려줘. "
        f"그리고 '1. 탑, 미들, 베이스 2. 탑ml, 미들ml, 베이스ml 3. 향수의 '향'에 대한 한마디' 이렇게만 제시해줘. "
        f"그리고 제시할 땐 1,2,3 이렇게만 말해줘. 다른 첨언은 하지마."
    )

    prompt = (
        f"'{song_title}'는 다음과 같은 가사를 가진 노래야:\n{lyrics}\n\n"
        f"이 노래에 어울리는 향수 조합을 추천해줘.\n"
        f"{note_info}"
    )

    filepath = pathlib.Path('fra_cleaned.tab2.csv')
    print("로딩중...")

    response = client.models.generate_content(
        model="gemini-2.0-flash",
        contents=[
            types.Part.from_bytes(
                data=filepath.read_bytes(),
                mime_type='text/csv',
            ),
            prompt
        ]
    )

    response_text = response.text
    print("응답 결과:\n", response_text)

    parsed = parse_perfume_response(response_text)
    print("\n 파싱된 결과:")
    print(json.dumps(parsed, ensure_ascii=False, indent=2))
    save_to_firestore(parsed, song_title, singer_name)
    send_to_serial(parsed)
    return parsed

# ---------- 실행 ----------
if __name__ == "__main__":
    song_title = input("노래 제목을 입력하세요: ")
    singer_name = input("가수 이름을 입력하세요: ")
    generate_perfume_from_song(song_title, singer_name)
