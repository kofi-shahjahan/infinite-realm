import os
import uuid
import numpy as np
import whisper
import scipy.io.wavfile as wav
import tempfile
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from google import genai
from google.genai import types
from dotenv import load_dotenv
import psycopg2
from psycopg2.extras import RealDictCursor
import json
from datetime import datetime

load_dotenv()

app = Flask(__name__)
CORS(app)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
DB_PASSWORD = os.getenv("DB_PASSWORD")
SAMPLE_RATE = 16000

client = genai.Client(api_key=GEMINI_API_KEY)

print("Loading Whisper model...")
model_whisper = whisper.load_model("base")
print("Whisper ready!")

def get_db():
    return psycopg2.connect(
        host="localhost",
        database="infinite_realm",
        user="postgres",
        password=DB_PASSWORD,
        cursor_factory=RealDictCursor
    )

def transcribe(audio_file):
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        temp_path = f.name
        audio_file.save(temp_path)
    result = model_whisper.transcribe(temp_path)
    os.remove(temp_path)
    return result["text"].strip()

def ask_dungeon_master(player_name, player_text, chat_history, health_points, inventory):
    history_text = ""
    for entry in chat_history[-10:]:
        history_text += f"Player: {entry['player']}\nDungeon Master: {entry['dm']}\n\n"

    prompt = f"""You are a Dungeon Master running a fantasy tabletop RPG.
The player's name is {player_name}. Address them by name occasionally.
Current health points: {health_points}/100
Current inventory: {inventory if inventory else "empty"}
Past story so far:
{history_text}
{player_name} now says: '{player_text}'
Respond as the Dungeon Master in 2-3 sentences maximum.
Be dramatic, immersive and descriptive.
Always end your response with 'What do you do next, {player_name}?'
Unless the player dies, in which case end with 'You died.'

Health rules:
- Do not be afraid to deal damage if the player makes a bad or dangerous choice
- If the player does something that would instantly kill them, set health_change to {health_points * -1} to bring health to 0
- Only kill the player if it is genuinely warranted by their action
- If health reaches 0, you MUST include 'You died.' at the end of dm_text and nothing else after it

You must respond with ONLY a JSON object in this exact format, no other text:
{{
    "dm_text": "your dungeon master response here",
    "health_change": 0,
    "items_gained": [],
    "items_lost": []
}}

Rules for health_change:
- Use a negative number if the player takes damage e.g. -10
- Use a positive number if the player heals e.g. 10
- Use 0 if nothing happens to health

Rules for items:
- items_gained is a list of item names the player just found or picked up
- items_lost is a list of item names the player just used or lost
- Use empty lists if nothing changed"""

    response = client.models.generate_content(
        model="gemini-3.1-flash-lite-preview",
        contents=prompt
    )

    raw = response.text.strip()
    raw = raw.replace("```json", "").replace("```", "").strip()
    return json.loads(raw)

def generate_scene_image(player_text, dm_text, game_id):
    image_prompt = f"""Fantasy RPG scene, painterly style.
Player action: {player_text}
Scene description: {dm_text}
Important rules:
- Only depict what is explicitly mentioned in the scene description
- Match the exact mood and atmosphere of the description
- No extra elements, no embellishments"""

    try:
        response = client.models.generate_images(
            model="imagen-4.0-generate-001",
            prompt=image_prompt,
            config=types.GenerateImagesConfig(
                number_of_images=1,
                aspect_ratio="16:9"
            )
        )

        if not response.generated_images:
            print("Image generation returned no images - likely safety filter")
            return None

        image_data = response.generated_images[0].image.image_bytes
        filename = f"scene_{game_id}_{int(datetime.now().timestamp())}.jpg"
        with open(f"static/{filename}", "wb") as f:
            f.write(image_data)

        return f"/static/{filename}"

    except Exception as e:
        print(f"Image generation failed: {e}")
        return None

def generate_dm_voice(dm_text, game_id):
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

    filename = f"voice_{game_id}_{int(datetime.now().timestamp())}.wav"
    wav.write(f"static/{filename}", 24000, audio_array)

    return f"/static/{filename}"

@app.route("/api/new-game", methods=["POST"])
def new_game():
    data = request.get_json()
    player_name = data.get("player_name", "Adventurer")

    game_id = str(uuid.uuid4())
    starting_inventory = ["Rusty Sword", "Health Potion"]

    opening_prompt = f"""You are a Dungeon Master running a fantasy tabletop RPG.
The player's name is {player_name}.
The player starts with a Rusty Sword and a Health Potion in their inventory.
Start a brand new adventure for {player_name} with an atmospheric opening scene.
Describe where {player_name} is and what they can see around them.
Do NOT start in the middle of action or danger - set the scene first.
Keep it to 3 sentences maximum and end with 'What do you do next, {player_name}?'"""

    response = client.models.generate_content(
        model="gemini-3.1-flash-lite-preview",
        contents=opening_prompt
    )
    dm_text = response.text

    image_url = generate_scene_image("start of adventure", dm_text, game_id)
    audio_url = generate_dm_voice(dm_text, game_id)

    chat_history = [{"player": "start", "dm": dm_text}]

    db = get_db()
    cur = db.cursor()
    cur.execute(
        """INSERT INTO campaigns
        (id, player_name, health_points, inventory, chat_history, image_url)
        VALUES (%s, %s, %s, %s, %s, %s)""",
        (game_id, player_name, 100, json.dumps(starting_inventory), json.dumps(chat_history), image_url)
    )
    db.commit()
    cur.close()
    db.close()

    return jsonify({
        "game_id": game_id,
        "player_name": player_name,
        "health_points": 100,
        "inventory": starting_inventory,
        "dm_text": dm_text,
        "image_url": image_url,
        "audio_url": audio_url
    })


@app.route("/api/action", methods=["POST"])
def action():
    game_id = request.form.get("game_id")
    audio_file = request.files.get("audio")

    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM campaigns WHERE id = %s", (game_id,))
    game = cur.fetchone()

    if not game:
        return jsonify({"error": "Game not found"}), 404

    player_text = transcribe(audio_file)

    chat_history = game["chat_history"]
    if isinstance(chat_history, str):
        chat_history = json.loads(chat_history)

    inventory = game["inventory"]
    if isinstance(inventory, str):
        inventory = json.loads(inventory)

    dm_result = ask_dungeon_master(
        game["player_name"],
        player_text,
        chat_history,
        game["health_points"],
        inventory
    )

    dm_text = dm_result["dm_text"]
    health_change = dm_result.get("health_change", 0)
    items_gained = dm_result.get("items_gained", [])
    items_lost = dm_result.get("items_lost", [])

    new_health = max(0, min(100, game["health_points"] + health_change))

    for item in items_gained:
        if item not in inventory:
            inventory.append(item)
    for item in items_lost:
        if item in inventory:
            inventory.remove(item)

    new_image_url = generate_scene_image(player_text, dm_text, game_id)
    final_image_url = new_image_url or game.get("image_url")
    audio_url = generate_dm_voice(dm_text, game_id)

    chat_history.append({"player": player_text, "dm": dm_text})

    cur.execute(
        """UPDATE campaigns
        SET chat_history = %s, health_points = %s, inventory = %s, image_url = %s
        WHERE id = %s""",
        (json.dumps(chat_history), new_health, json.dumps(inventory), final_image_url, game_id)
    )
    db.commit()
    cur.close()
    db.close()

    return jsonify({
        "game_id": game_id,
        "player_name": game["player_name"],
        "health_points": new_health,
        "inventory": inventory,
        "player_text": player_text,
        "dm_text": dm_text,
        "image_url": final_image_url,
        "audio_url": audio_url
    })


@app.route("/api/game/<game_id>", methods=["GET"])
def get_game(game_id):
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM campaigns WHERE id = %s", (game_id,))
    game = cur.fetchone()
    cur.close()
    db.close()

    if not game:
        return jsonify({"error": "Game not found"}), 404

    chat_history = game["chat_history"]
    if isinstance(chat_history, str):
        chat_history = json.loads(chat_history)

    inventory = game["inventory"]
    if isinstance(inventory, str):
        inventory = json.loads(inventory)

    return jsonify({
        "game_id": game["id"],
        "player_name": game["player_name"],
        "health_points": game["health_points"],
        "inventory": inventory,
        "chat_history": chat_history,
        "image_url": game.get("image_url")
    })


@app.route("/static/<path:filename>")
def static_files(filename):
    return send_from_directory("static", filename)


if __name__ == "__main__":
    os.makedirs("static", exist_ok=True)
    app.run(debug=True, port=5000)