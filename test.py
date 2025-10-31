from flask import Flask, jsonify
import requests

app = Flask(__name__)

# Firebase REST API URL
FIREBASE_URL = "https://firestore.googleapis.com/v1/projects/eaudepico/databases/(default)/documents/perfume_recommendations"

@app.route("/latest_perfume", methods=["GET"])
def get_latest_perfume():
    try:
        response = requests.get(FIREBASE_URL)
        if response.status_code != 200:
            return jsonify({"error": "Firebase 요청 실패", "code": response.status_code}), 500

        documents = response.json().get("documents", [])
        if not documents:
            return jsonify({"error": "문서 없음"}), 404

        latest = documents[-1]
        fields = latest.get("fields", {})
        result = {
            "top_note": fields.get("top_note", {}).get("stringValue", "없음"),
            "middle_note": fields.get("middle_note", {}).get("stringValue", "없음"),
            "base_note": fields.get("base_note", {}).get("stringValue", "없음")
        }
        return jsonify(result)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
