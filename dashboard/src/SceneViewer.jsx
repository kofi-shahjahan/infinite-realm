function SceneViewer({ imageUrl, isLoading }) {
    return (
        <div className="scene-viewer">
            {imageUrl ? (
                <img
                    src={`http://127.0.0.1:5000${imageUrl}`}
                    alt="Current scene"
                    className="scene-image"
                />
            ) : (
                <div className="scene-placeholder">
                    AWAITING YOUR ADVENTURE
                </div>
            )}
            {isLoading && (
                <div className="scene-loading">
                    The Dungeon Master is thinking...
                </div>
            )}
        </div>
    )
}

export default SceneViewer