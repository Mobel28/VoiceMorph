from flask import Flask, request, jsonify, send_from_directory, url_for
from flask_cors import CORS
import os
import whisper
import uuid
from deep_translator import GoogleTranslator
from gtts import gTTS
from moviepy import VideoFileClip

model = whisper.load_model("base")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

FRONTEND_FOLDER = os.path.join(BASE_DIR, "..", "frontend")

app = Flask(__name__,
            static_folder=FRONTEND_FOLDER,
            static_url_path="")
CORS(app)                                      

UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
OUTPUT_FOLDER = os.path.join(BASE_DIR, "output")

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

@app.route("/")
def index():
    return app.send_static_file("index.html")


@app.route("/translate", methods=["POST"])
def translate_audio(): 
    audio_file = request.files.get("audio") 
    video_file = request.files.get("video")
    target_lang = request.form.get("targetLang")
    if video_file:
        video_path = os.path.join(UPLOAD_FOLDER, video_file.filename)
        video_file.save(video_path)

        audio_path = os.path.join(
            UPLOAD_FOLDER,
            f"{uuid.uuid4().hex}.mp3"
        )

        clip = VideoFileClip(video_path)
        clip.audio.write_audiofile(audio_path)
        clip.close()

        file_path = audio_path

    elif audio_file:
        file_path = os.path.join(UPLOAD_FOLDER, audio_file.filename)
        audio_file.save(file_path)

    else:
        return jsonify({"error": "No audio or video provided"}), 400

    if not target_lang:
        return jsonify({"error": "Target language is required"}), 400

    #  Speech → Text
    result = model.transcribe(file_path, fp16=False)
    extracted_text = result["text"]

    #  Text → Translation
    translated_text = GoogleTranslator(
        source="auto",
        target=target_lang
    ).translate(extracted_text)

    print("target_lang:", target_lang)
    print("audio_file:", audio_file)
    print("video_file:", video_file)

    #  Text → Speech
    audio_filename = f"translated_{uuid.uuid4().hex}.mp3"
    output_audio_path = os.path.join(OUTPUT_FOLDER, audio_filename)
    tts = gTTS(text=translated_text, lang=target_lang)
    tts.save(output_audio_path)

    print("Translated text:", translated_text)
    print("Audio saved at:", output_audio_path)
    print("File exists:", os.path.exists(output_audio_path))
    print(f"http://127.0.0.1:5000/output/{audio_filename}")

    return jsonify({
    "message": "Audio translated and converted to speech",
    "translated_text": translated_text,
    "audio_url": url_for("serve_audio", filename=audio_filename, _external=True),
    "target_lang": target_lang
})


@app.route("/output/<filename>")
def serve_audio(filename):
    return send_from_directory(
        OUTPUT_FOLDER,
        filename,
        mimetype="audio/mpeg",
        as_attachment=False
    )


if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)
