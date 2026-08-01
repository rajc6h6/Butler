"""Adapter wrapping OrderFlow's Hinglish transcription library.
If OrderFlow is not installed, raise a clear error rather than failing silently."""


def transcribe_audio(audio_bytes: bytes) -> str:
    try:
        from orderflow.transcription import transcribe  # type: ignore

        return transcribe(audio_bytes)
    except ImportError:
        raise RuntimeError(
            "OrderFlow not installed. Add it to pyproject.toml or implement "
            "direct Whisper call in src/extraction.py."
        )
