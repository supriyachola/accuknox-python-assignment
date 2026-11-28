
from flask import Flask, jsonify
import json
from pathlib import Path

app = Flask(__name__)

DATA_FILE = Path(__file__).parent / "students.json"


@app.route("/api/students", methods=["GET"])
def get_students():
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            students = json.load(file)

        return jsonify(students), 200

    except FileNotFoundError:
        return jsonify({"error": "Student data file not found"}), 404

    except json.JSONDecodeError:
        return jsonify({"error": "Invalid JSON data"}), 500


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
