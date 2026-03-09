function PlayerStats({ playerName, healthPoints, inventory }) {
    const healthPercent = healthPoints

    const healthColour = healthPoints > 60 ? "#4a8a4a"
        : healthPoints > 30 ? "#8a7a2a"
        : "#8a2a2a"

    return (
        <div className="player-stats">
            <p className="stats-title">ADVENTURER</p>
            <p className="player-name">{playerName}</p>

            <div className="health-bar-container">
                <p className="health-label">HEALTH — {healthPoints}/100</p>
                <div className="health-bar">
                    <div
                        className="health-fill"
                        style={{
                            width: `${healthPercent}%`,
                            backgroundColor: healthColour
                        }}
                    />
                </div>
            </div>

            <p className="inventory-title">INVENTORY</p>
            <div className="inventory-list">
                {inventory.length === 0 ? (
                    <p className="inventory-item">Empty</p>
                ) : (
                    inventory.map((item, index) => (
                        <p key={index} className="inventory-item">⚔ {item}</p>
                    ))
                )}
            </div>
        </div>
    )
}

export default PlayerStats