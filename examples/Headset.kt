class Headset(private val connected: Boolean) {
    fun takePhoto(): String? {
        if (!connected) return null
        return "photo"
    }

    fun recordVideo(): String? {
        if (!connected) { return null }
        return "video"
    }

    fun cachedPreview(): String? {
        return "last preview"
    }
}
