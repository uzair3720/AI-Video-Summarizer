import json
import os
import re
import shutil

import requests

from log import logger
from transcription_goal import TranscriptionGoal


_whisper_model = None


def _get_model(config):
    global _whisper_model
    if _whisper_model is None:
        from faster_whisper import WhisperModel
        size = config.get("whisper_model", "base")
        logger.info(f"Loading faster-whisper model: {size}")
        _whisper_model = WhisperModel(size, device="cpu", compute_type="int8")
    return _whisper_model


def transcribe_local(media_file, config):
    """Transcribe a local media file using faster-whisper."""
    model = _get_model(config)
    logger.info(f"Transcribing {media_file}")
    segments, info = model.transcribe(media_file, beam_size=1, vad_filter=True)
    result = []
    for seg in segments:
        result.append({"start": seg.start, "end": seg.end, "text": seg.text.strip()})
    logger.info(f"Transcription done: {len(result)} segments, lang={info.language}")
    return result


def _ollama_chat(prompt, config, num_predict=2000):
    url = config.get("ollama_url", "http://localhost:11434") + "/api/chat"
    data = {
        "model": config.get("ollama_model", "llama3.2:1b"),
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "options": {"temperature": 0, "num_predict": num_predict},
    }
    r = requests.post(url, json=data, timeout=600)
    r.raise_for_status()
    return r.json()["message"]["content"]


def generate_content(transcript, goal, config):
    prompts = {
        TranscriptionGoal.MEETING_MINUTES: "Create very detailed meeting minutes based on the following transcription:",
        TranscriptionGoal.PODCAST_SUMMARY: "Summarize this podcast episode, highlighting key points and interesting discussions:",
        TranscriptionGoal.LECTURE_NOTES: "Create comprehensive lecture notes from this transcription, organizing key concepts and examples:",
        TranscriptionGoal.INTERVIEW_HIGHLIGHTS: "Extract the main insights and notable quotes from this interview transcription:",
        TranscriptionGoal.GENERAL_TRANSCRIPTION: "Provide a clear and concise summary of the main points discussed in this transcription:",
    }
    prompt = prompts.get(goal, prompts[TranscriptionGoal.GENERAL_TRANSCRIPTION])
    text = "\n".join(s["text"] for s in transcript)
    return _ollama_chat(f"{prompt}\n\n{text}", config, num_predict=4000)


def _extract_json(text):
    m = re.search(r'\[.*\]', text, re.DOTALL)
    if m:
        try:
            return json.loads(m.group(0))
        except json.JSONDecodeError:
            pass
    return None


def create_media_clips(transcript, content, source_file, dest_folder, goal, config):
    topic_extraction_message = f"""Based on the following {goal.value.replace('_', ' ')}:
{content}

Extract the main topics or segments discussed. For each, provide:
1. A short, descriptive title (max 5 words)
2. A list of related keywords (max 5 keywords)

Respond ONLY with a JSON array of objects with 'title' and 'keywords' fields. No prose."""
    topic_text = _ollama_chat(topic_extraction_message, config, num_predict=1000)

    topics = _extract_json(topic_text) or []
    if not topics:
        logger.warning("Failed to parse topics from LLM response")
        return "", [], []

    clip_generation_message = f"""For each of the following topics/segments, find the most relevant part in the transcript.

Topics: {json.dumps(topics)}

Transcript: {json.dumps(transcript)}

For each topic, find the part that best represents it. Aim for 2-5 minute clips. Do not cut mid-sentence.

Respond ONLY with a JSON array of objects with fields: title, start (seconds, number), end (seconds, number). No prose."""
    clip_text = _ollama_chat(clip_generation_message, config, num_predict=2000)
    clips_raw = _extract_json(clip_text) or []
    clips = []
    for c in clips_raw:
        try:
            clips.append({"title": c["title"], "start": float(c["start"]), "end": float(c["end"])})
        except (KeyError, TypeError, ValueError):
            continue

    if not clips:
        return "", topics, []

    ffmpeg_bin = shutil.which("ffmpeg") or "ffmpeg"
    ffmpeg_commands = []
    for clip in clips:
        safe_title = ''.join(c for c in clip['title'] if c.isalnum() or c in (' ', '_')).rstrip().replace(' ', '_')
        output_file = os.path.join(dest_folder, f"{safe_title}{os.path.splitext(source_file)[1]}")
        start_time = max(0, clip['start'] - 0.5)
        end_time = clip['end'] + 0.5
        command = f'{ffmpeg_bin} -i "{source_file}" -ss {start_time:.2f} -to {end_time:.2f} -y -c copy "{output_file}"'
        ffmpeg_commands.append(command)

    return ' && '.join(ffmpeg_commands), topics, clips
