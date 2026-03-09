# 🐉 Infinite Realm — Voice-Controlled AI Dungeon Master

Infinite Realm is a full-stack, multimodal web application that lets you play an endless fantasy RPG using your voice. Speak your actions, and an AI Dungeon Master responds with a story, a generated scene image, and a spoken voice response.

## How It Works

Two applications work together:

- **Engine** (Python/Flask) — transcribes your voice locally using Whisper, generates the story via Gemini, creates scene images with Imagen, and produces voice responses with Gemini TTS
- **Dashboard** (React) — the game interface with push-to-talk, scene viewer, adventure log, and player stats

## Prerequisites

- Python 3.10+
- Node.js v20+
- PostgreSQL
- A Gemini API key from https://aistudio.google.com/apikey

## 1. Database Setup

Open pgAdmin and run:

```sql
CREATE DATABASE infinite_realm;

\c infinite_realm

CREATE TABLE campaigns (
    id VARCHAR(36) PRIMARY KEY,
    player_name VARCHAR(255) NOT NULL,
    health_points INTEGER DEFAULT 100,
    inventory JSONB DEFAULT '[]',
    chat_history JSONB DEFAULT '[]',
    image_url VARCHAR(500)
);
```

## 2. Engine Setup (Python/Flask)

```bash
cd engine
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create a `.env` file inside `engine/`:

```
GEMINI_API_KEY=your_gemini_api_key
DB_PASSWORD=your_postgres_password
```

## 3. Dashboard Setup (React)

```bash
cd dashboard
npm install
```

## Running the Project

Always start in this order:

**Terminal 1 — Engine:**

```bash
cd engine
source .venv/bin/activate
python app.py
```

Wait for: `Whisper ready!` and `Running on http://127.0.0.1:5000`

**Terminal 2 — Dashboard:**

```bash
cd dashboard
npm run dev
```

Then open `http://localhost:5173` in your browser.

## How to Play

1. Enter your adventurer name and click **Start New Adventure**
2. Wait for the Dungeon Master to set the scene
3. Click **🎙 Speak Your Action** and speak what you want to do
4. Click **⏹ Stop Recording** when done
5. Wait for the Dungeon Master to respond — a new scene image and voice response will appear
6. Your **Game ID** is shown at the bottom — copy it to resume your game later

## Game Features

- 🎙 **Voice input** — speak your actions naturally
- 🖼 **AI scene images** — every turn generates a new painterly scene
- 🔊 **AI voice** — the Dungeon Master speaks in a deep dramatic voice
- ❤️ **Health system** — bad decisions cost you HP
- 🎒 **Inventory** — find and lose items as you play
- 💾 **Save and resume** — paste your Game ID to continue any game
- ☠️ **Permadeath** — make the wrong choice and it's Game Over

## Project Structure

```
infinite-realm/
├── engine/
│   ├── app.py
│   ├── main.py
│   ├── requirements.txt
│   ├── static/
│   └── .env
└── dashboard/
    ├── src/
    │   ├── App.jsx
    │   ├── AdventureLog.jsx
    │   ├── SceneViewer.jsx
    │   ├── PlayerStats.jsx
    │   └── index.css
    └── package.json
```

## Tuning

You can adjust these in `engine/app.py`:

| Constant                     | Description                                            |
| ---------------------------- | ------------------------------------------------------ |
| `chat_history[-10:]`         | How many past turns Gemini remembers                   |
| `"Charon"`                   | The TTS voice — change for a different DM voice        |
| `starting_inventory`         | What items the player starts with                      |
| `whisper.load_model("base")` | Whisper model size — larger = more accurate but slower |
