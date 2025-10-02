import os
from telegram import Update
from telegram.ext import Updater, CommandHandler, MessageHandler, Filters, CallbackContext
from pdf2docx import Converter
from docx2pdf import convert as docx_to_pdf
from moviepy.editor import VideoFileClip
import requests

# === CONFIG ===
BOT_TOKEN = "YOUR_TELEGRAM_BOT_TOKEN"
REMOVE_BG_API_KEY = "YOUR_REMOVEBG_API_KEY"
TEMP_FOLDER = "temp_files"
os.makedirs(TEMP_FOLDER, exist_ok=True)

# === COMMANDS ===
def start(update: Update, context: CallbackContext):
    update.message.reply_text(
        "Hello! I can:\n"
        "1. Convert PDF ↔ Word\n"
        "2. Remove background from images\n"
        "3. Convert short videos (<=3min) to audio\n\n"
        "Send me a file and I will process it!"
    )

# === HELPERS ===
def pdf_to_word(pdf_path, word_path):
    cv = Converter(pdf_path)
    cv.convert(word_path)
    cv.close()

def word_to_pdf(word_path, pdf_path):
    docx_to_pdf(word_path, pdf_path)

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

def video_to_audio(video_path, audio_path):
    clip = VideoFileClip(video_path)
    if clip.duration > 180:  # 3 minutes limit
        clip.close()
        raise Exception("Video too long! Max 3 minutes allowed.")
    clip.audio.write_audiofile(audio_path)
    clip.close()

# === FILE HANDLER ===
def handle_file(update: Update, context: CallbackContext):
    file = None
    file_name = None

    if update.message.document:
        file = update.message.document.get_file()
        file_name = update.message.document.file_name
    elif update.message.photo:
        file = update.message.photo[-1].get_file()
        file_name = "image.jpg"
    elif update.message.video:
        file = update.message.video.get_file()
        file_name = update.message.video.file_name
    else:
        update.message.reply_text("Unsupported file type!")
        return

    input_path = os.path.join(TEMP_FOLDER, file_name)
    file.download(input_path)

    try:
        ext = file_name.split('.')[-1].lower()
        output_path = None

        if ext == "pdf":
            output_path = input_path.replace(".pdf", ".docx")
            pdf_to_word(input_path, output_path)
        elif ext in ["docx", "doc"]:
            output_path = input_path.replace(".docx", ".pdf").replace(".doc", ".pdf")
            word_to_pdf(input_path, output_path)
        elif ext in ["jpg", "jpeg", "png"]:
            output_path = input_path.replace(f".{ext}", "_nobg.png")
            remove_bg(input_path, output_path)
        elif ext in ["mp4", "mov", "mkv"]:
            output_path = input_path.rsplit('.', 1)[0] + ".mp3"
            video_to_audio(input_path, output_path)
        else:
            update.message.reply_text("Unsupported file type!")
            return

        update.message.reply_document(open(output_path, 'rb'))
    except Exception as e:
        update.message.reply_text(f"Error: {str(e)}")
    finally:
        # Cleanup
        if os.path.exists(input_path):
            os.remove(input_path)
        if output_path and os.path.exists(output_path):
            os.remove(output_path)

# === MAIN ===
updater = Updater(BOT_TOKEN, use_context=True)
dp = updater.dispatcher
dp.add_handler(CommandHandler("start", start))
dp.add_handler(MessageHandler(Filters.document | Filters.photo | Filters.video, handle_file))

updater.start_polling()
updater.idle()
