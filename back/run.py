from flask import Flask, render_template, request, jsonify
from main import generate_perfume_from_song
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

app = Flask(__name__, template_folder='../front/templates', static_folder='../front/static')

@app.route('/')
def index():
    return render_template('lock_screen.html')

@app.route('/main')
def main():
    return render_template('message.html')


@app.route('/generate', methods=['POST'])
def generate():
    data = request.get_json()
    song_title = data.get("song_title")
    artist_name = data.get("artist_name")

    if not song_title or not artist_name:
        return jsonify({"error": "노래 제목 또는 가수가 없습니다."}), 400

    result = generate_perfume_from_song(song_title, artist_name)

    # 응답 이상할 경우 처리
    if not result or "notes" not in result:
        return jsonify({"error": "향수 생성 실패"}), 500

    return jsonify(result)


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5057)

