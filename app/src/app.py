"""Petite API de notes : l'application qui passe dans le pipeline DevSecOps."""
from flask import Flask, jsonify, request

app = Flask(__name__)

_notes = []


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.get("/notes")
def list_notes():
    return jsonify(_notes)


@app.post("/notes")
def add_note():
    data = request.get_json(silent=True) or {}
    text = str(data.get("text", "")).strip()
    if not text:
        return jsonify(error="Le champ 'text' est obligatoire"), 400
    if len(text) > 500:
        return jsonify(error="Note trop longue (500 caractères max)"), 400
    note = {"id": len(_notes) + 1, "text": text}
    _notes.append(note)
    return jsonify(note), 201


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
