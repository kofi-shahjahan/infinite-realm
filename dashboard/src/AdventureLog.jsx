import { useEffect, useRef } from "react"

function AdventureLog({ chatHistory }) {
    const bottomRef = useRef(null)

    useEffect(() => {
        bottomRef.current?.scrollIntoView({ behavior: "smooth" })
    }, [chatHistory])

    return (
        <div className="adventure-log">
            {chatHistory.map((entry, index) => (
                <div key={index}>
                    {entry.player !== "start" && (
                        <div className="log-entry-player">
                            <p className="log-label">YOU</p>
                            <span>{entry.player}</span>
                        </div>
                    )}
                    <div className="log-entry-dm">
                        <p className="log-label">DUNGEON MASTER</p>
                        <span>{entry.dm}</span>
                    </div>
                </div>
            ))}
            <div ref={bottomRef} />
        </div>
    )
}

export default AdventureLog