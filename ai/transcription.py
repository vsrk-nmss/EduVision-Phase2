
from faster_whisper import WhisperModel

model = WhisperModel("base", device="cpu", compute_type="int8")


def transcribe_audio(audio_file):
    segments, info = model.transcribe(audio_file)

    transcription = []

    for segment in segments:
        transcription.append({
            "start": segment.start,
            "end": segment.end,
            "text": segment.text
        })

    return {
        "language": info.language,
        "segments": transcription
    }
