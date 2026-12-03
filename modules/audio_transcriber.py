
import tempfile
from pathlib import Path

import streamlit as st
from faster_whisper import WhisperModel


@st.cache_resource
def load_whisper_model():
    return WhisperModel(
        "tiny",
        device="cpu",
        compute_type="int8",
        cpu_threads=2
    )


def transcribe_audio(audio_file):

    temp_path = None

    try:
        file_suffix = Path(audio_file.name).suffix or ".wav"

        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=file_suffix
        ) as temp_audio:

            temp_audio.write(audio_file.getvalue())
            temp_path = temp_audio.name

        model = load_whisper_model()

        segments, info = model.transcribe(
            temp_path,
            beam_size=1,
            vad_filter=True
        )

        transcript = " ".join(
            segment.text.strip()
            for segment in segments
        )

        if not transcript.strip():
            raise ValueError("No speech detected in this audio.")

        return transcript

    finally:
        if temp_path and Path(temp_path).exists():
            Path(temp_path).unlink()
