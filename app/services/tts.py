import os
import edge_tts

async def text_to_mp3(text: str, out_path: str, voice: str) -> None:
    """
    Generate MP3 from text and save to out_path.
    """
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(out_path)
