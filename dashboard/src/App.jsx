import { useState, useRef } from "react"
import SceneViewer from "./SceneViewer"
import AdventureLog from "./AdventureLog"
import PlayerStats from "./PlayerStats"

function App() {
    const [screen, setScreen] = useState("start")
    const [playerNameInput, setPlayerNameInput] = useState("")
    const [resumeIdInput, setResumeIdInput] = useState("")
    const [gameId, setGameId] = useState(null)
    const [playerName, setPlayerName] = useState("")
    const [healthPoints, setHealthPoints] = useState(100)
    const [inventory, setInventory] = useState([])
    const [chatHistory, setChatHistory] = useState([])
    const [imageUrl, setImageUrl] = useState(null)
    const [audioUrl, setAudioUrl] = useState(null)
    const [isLoading, setIsLoading] = useState(false)
    const [isRecording, setIsRecording] = useState(false)
    const [copiedId, setCopiedId] = useState(false)

    const mediaRecorderRef = useRef(null)
    const audioChunksRef = useRef([])
    const audioPlayerRef = useRef(null)

    function updateGameState(data) {
        setGameId(data.game_id)
        setPlayerName(data.player_name)
        setHealthPoints(data.health_points)
        setInventory(data.inventory)
        setImageUrl(data.image_url)
        setAudioUrl(data.audio_url)
    }

    function playDmVoice(url) {
        if (audioPlayerRef.current) {
            audioPlayerRef.current.pause()
        }
        const audio = new Audio(`http://127.0.0.1:5000${url}`)
        audioPlayerRef.current = audio
        audio.play()
    }

    async function handleNewGame() {
        if (!playerNameInput.trim()) return
        setIsLoading(true)
        try {
            const response = await fetch("http://127.0.0.1:5000/api/new-game", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ player_name: playerNameInput.trim() })
            })
            const data = await response.json()
            updateGameState(data)
            setChatHistory([{ player: "start", dm: data.dm_text }])
            playDmVoice(data.audio_url)
            setScreen("game")
        } catch (err) {
            console.error("Failed to start game:", err)
        } finally {
            setIsLoading(false)
        }
    }

    async function handleResumeGame() {
        if (!resumeIdInput.trim()) return
        setIsLoading(true)
        try {
            const response = await fetch(`http://127.0.0.1:5000/api/game/${resumeIdInput.trim()}`)
            const data = await response.json()
            if (data.error) {
                alert("Game not found. Please check your Game ID.")
                return
            }
            setGameId(data.game_id)
            setPlayerName(data.player_name)
            setHealthPoints(data.health_points)
            setInventory(data.inventory)
            setChatHistory(data.chat_history)
            setScreen("game")
        } catch (err) {
            console.error("Failed to resume game:", err)
        } finally {
            setIsLoading(false)
        }
    }

    async function startRecording() {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
        audioChunksRef.current = []
        const mediaRecorder = new MediaRecorder(stream)
        mediaRecorderRef.current = mediaRecorder

        mediaRecorder.ondataavailable = (e) => {
            if (e.data.size > 0) {
                audioChunksRef.current.push(e.data)
            }
        }

        mediaRecorder.onstop = async () => {
            const audioBlob = new Blob(audioChunksRef.current, { type: "audio/wav" })
            await sendAction(audioBlob)
            stream.getTracks().forEach(track => track.stop())
        }

        mediaRecorder.start()
        setIsRecording(true)
    }

    function stopRecording() {
        if (mediaRecorderRef.current) {
            mediaRecorderRef.current.stop()
            setIsRecording(false)
        }
    }

    function handleTalkButton() {
        if (isRecording) {
            stopRecording()
        } else {
            startRecording()
        }
    }

    async function sendAction(audioBlob) {
        setIsLoading(true)
        try {
            const formData = new FormData()
            formData.append("audio", audioBlob, "action.wav")
            formData.append("game_id", gameId)
            const response = await fetch("http://127.0.0.1:5000/api/action", {
                method: "POST",
                body: formData
            })
            const data = await response.json()
            updateGameState(data)
            setChatHistory(prev => [...prev, { player: data.player_text, dm: data.dm_text }])
            playDmVoice(data.audio_url)
        } catch (err) {
            console.error("Failed to send action:", err)
        } finally {
            setIsLoading(false)
        }
    }

    function copyGameId() {
        navigator.clipboard.writeText(gameId)
        setCopiedId(true)
        setTimeout(() => setCopiedId(false), 2000)
    }

    if (screen === "start") {
        return (
            <div className="start-screen">
                <h1 className="start-title">INFINITE REALM</h1>
                <p className="start-subtitle">A Voice-Controlled AI Adventure</p>
                <div className="start-card">
                    <h2>BEGIN YOUR QUEST</h2>
                    <input
                        className="start-input"
                        type="text"
                        placeholder="Enter your name, adventurer..."
                        value={playerNameInput}
                        onChange={e => setPlayerNameInput(e.target.value)}
                        onKeyDown={e => e.key === "Enter" && handleNewGame()}
                    />
                    <button
                        className="btn-primary"
                        onClick={handleNewGame}
                        disabled={isLoading || !playerNameInput.trim()}
                    >
                        {isLoading ? "CONJURING YOUR WORLD..." : "START NEW ADVENTURE"}
                    </button>
                    <p className="divider">— OR RESUME —</p>
                    <input
                        className="start-input"
                        type="text"
                        placeholder="Paste your Game ID..."
                        value={resumeIdInput}
                        onChange={e => setResumeIdInput(e.target.value)}
                        onKeyDown={e => e.key === "Enter" && handleResumeGame()}
                    />
                    <button
                        className="btn-primary"
                        onClick={handleResumeGame}
                        disabled={isLoading || !resumeIdInput.trim()}
                    >
                        {isLoading ? "LOADING..." : "RESUME ADVENTURE"}
                    </button>
                </div>
            </div>
        )
    }

    return (
        <div className="game-screen">
            <div className="game-main">
                <SceneViewer imageUrl={imageUrl} isLoading={isLoading} />
                <AdventureLog chatHistory={chatHistory} />
                {healthPoints === 0 ? (
                    <div className="game-over">
                        <h2>YOU DIED</h2>
                        <p>Your adventure has come to an end.</p>
                        <button
                            className="btn-primary"
                            style={{ maxWidth: "300px" }}
                            onClick={() => {
                                setScreen("start")
                                setPlayerNameInput("")
                                setResumeIdInput("")
                                setChatHistory([])
                                setImageUrl(null)
                                setAudioUrl(null)
                                setHealthPoints(100)
                                setInventory([])
                                setGameId(null)
                            }}
                        >
                            START NEW ADVENTURE
                        </button>
                    </div>
                ) : (
                    <div className="controls">
                        <button
                            className={`btn-talk ${isRecording ? "recording" : ""}`}
                            onClick={handleTalkButton}
                            disabled={isLoading}
                        >
                            {isLoading ? "THE DUNGEON MASTER IS THINKING..." :
                             isRecording ? "⏹ STOP RECORDING" :
                             "🎙 SPEAK YOUR ACTION"}
                        </button>
                    </div>
                )}
            </div>
            <div className="game-sidebar">
                <PlayerStats
                    playerName={playerName}
                    healthPoints={healthPoints}
                    inventory={inventory}
                />
            </div>
            <div className="game-id-bar">
                <span className="game-id-label">GAME ID</span>
                <span className="game-id-value">{gameId}</span>
                <button className="game-id-copy" onClick={copyGameId}>
                    {copiedId ? "COPIED!" : "COPY"}
                </button>
            </div>
        </div>
    )
}

export default App