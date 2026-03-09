# Testing script used during development to verify Whisper and Gemini integration.
# This is not part of the main application - see app.py for the Flask server.

import whisper
import sounddevice as sd
import scipy.io.wavfile as wav
import tempfile
import os
import numpy as np
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

RECORD_SECONDS = 5
SAMPLE_RATE = 16000
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

client = genai.Client(api_key=GEMINI_API_KEY)

print("Loading Whisper model...")
model_whisper = whisper.load_model("base")
print("Whisper ready!")

def record_audio():
    print("Recording... speak now!")
    audio = sd.rec(
        int(RECORD_SECONDS * SAMPLE_RATE),
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="float32"
    )
    sd.wait()
    print("Recording complete.")
    return audio

def transcribe(audio):
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        temp_path = f.name
        wav.write(temp_path, SAMPLE_RATE, audio)
    result = model_whisper.transcribe(temp_path)
    os.remove(temp_path)
    return result["text"]

def ask_dungeon_master(player_text):
    prompt = f"""You are a Dungeon Master running a fantasy tabletop RPG.
The player says: '{player_text}'
Respond as the Dungeon Master in 2-3 sentences maximum.
Be dramatic, immersive and descriptive."""

    response = client.models.generate_content(
        model="gemini-3.1-flash-lite-preview",
        contents=prompt
    )
    return response.text

def generate_scene_image(player_text, dm_text):
    image_prompt = f"""Fantasy RPG scene, painterly style.
    Player action: {player_text}
    Scene description: {dm_text}
    Important rules:
    - Only depict what is explicitly mentioned in the scene description
    - Do not add dragons, castles, or anything not mentioned
    - Match the exact mood and atmosphere of the description
    - If the scene is dark and mysterious, make it dark and mysterious
    - No extra elements, no embellishments"""

    response = client.models.generate_images(
        model="imagen-4.0-generate-001",
        prompt=image_prompt,
        config=types.GenerateImagesConfig(
            number_of_images=1,
            aspect_ratio="16:9"
        )
    )

    image_data = response.generated_images[0].image.image_bytes
    with open("current_scene.jpg", "wb") as f:
        f.write(image_data)

    print("Scene image saved as current_scene.jpg")

def generate_dm_voice(dm_text):
    response = client.models.generate_content(
        model="gemini-2.5-flash-preview-tts",
        contents=dm_text,
        config=types.GenerateContentConfig(
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(
                        voice_name="Charon"
                    )
                )
            ),
            response_modalities=["AUDIO"]
        )
    )

    part = response.candidates[0].content.parts[0]
    audio_data = part.inline_data.data

    audio_array = np.frombuffer(audio_data, dtype=np.int16)
    wav.write("dm_voice.wav", 24000, audio_array)
    print("DM voice saved as dm_voice.wav")

audio = record_audio()
text = transcribe(audio)
print(f"You said: {text}")

dm_response = ask_dungeon_master(text)
print(f"Dungeon Master: {dm_response}")

generate_scene_image(text, dm_response)
generate_dm_voice(dm_response)
