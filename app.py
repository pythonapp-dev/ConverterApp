import os
from flask import Flask, render_template, request, send_file
from pdf2docx import Converter
from docx2pdf import convert as docx_to_pdf
from moviepy.editor import VideoFileClip
import requests
from werkzeug.utils import secure_filename

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
OUTPUT_FOLDER = "outputs"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

REMOVE_BG_API_KEY = "YOUR_REMOVEBG_API_KEY"

ALLOWED_EXTENSIONS = {'pdf', 'docx', 'doc', 'jpg', 'jpeg', 'png', 'mp4', 'mov', 'mkv'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# PDF ↔ Word
def pdf_to_word(pdf_path, word_path):
    cv = Converter(pdf_path)
    cv.convert(word_path)
    cv.close()

def word_to_pdf(word_path, pdf_path):
    docx_to_pdf(word_path, pdf_path)

# Remove Background
def remove_bg(input_path, output_path):
    response = requests.post(
        'https://api.remove.bg/v1.0/removebg',
        files={'image_file': open(input_path, 'rb')},
        data={'size': 'auto'},
        headers={'X-Api-Key': REMOVE_BG_API_KEY},
    )
    if response.status_code == 200:
        with open(output_path, 'wb') as out:
            out.write(response.content)
    else:
        raise Exception(f"Remove.bg Error: {response.status_code} {response.text}")

# Video → Audio
def video_to_audio(video_path, audio_path):
    clip = VideoFileClip(video_path)
    if clip.duration > 180:
        clip.close()
        raise Exception("Video too long! Max 3 minutes allowed.")
    clip.audio.write_audiofile(audio_path)
    clip.close()

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        if 'file' not in request.files:
            return "No file part"
        file = request.files['file']
        if file.filename == '':
            return "No selected file"
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            input_path = os.path.join(UPLOAD_FOLDER, filename)
            file.save(input_path)

            ext = filename.rsplit('.', 1)[1].lower()
            output_path = None
            try:
                if ext == "pdf":
                    output_path = os.path.join(OUTPUT_FOLDER, filename.replace(".pdf", ".docx"))
                    pdf_to_word(input_path, output_path)
                elif ext in ["docx", "doc"]:
                    output_path = os.path.join(OUTPUT_FOLDER, filename.rsplit('.',1)[0] + ".pdf")
                    word_to_pdf(input_path, output_path)
                elif ext in ["jpg","jpeg","png"]:
                    output_path = os.path.join(OUTPUT_FOLDER, filename.rsplit('.',1)[0] + "_nobg.png")
                    remove_bg(input_path, output_path)
                elif ext in ["mp4","mov","mkv"]:
                    output_path = os.path.join(OUTPUT_FOLDER, filename.rsplit('.',1)[0] + ".mp3")
                    video_to_audio(input_path, output_path)
                else:
                    return "Unsupported file type"

                return send_file(output_path, as_attachment=True)
            except Exception as e:
                return f"Error: {str(e)}"
    return render_template("index.html")

if __name__ == "__main__":
    app.run(debug=True)
