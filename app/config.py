import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

# TTS voice defaults
DEFAULT_VOICE = "hi-IN-SwaraNeural"

# Paragraph/section control:
# If a paragraph is longer than this, it will be split into smaller chunks.
MAX_CHARS_PER_SECTION = 1200

# Basic safety limit (optional): max sections to generate to avoid infinite abuse.
MAX_SECTIONS = 500
