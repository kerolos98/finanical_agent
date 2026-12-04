from concurrent.futures import ThreadPoolExecutor

import streamlit as st
import os
from faster_whisper import WhisperModel
import tempfile
from background_tasks import run_query

# --- 1. Whisper Setup (CPU - Optimized for GTX 1650 users) ---
@st.cache_resource
def load_whisper():
    # 'int8' quantization makes this very fast even on old CPUs
    return WhisperModel("distil-small.en", device="cpu", compute_type="int8")


whisper_model = load_whisper()


def transcribe_audio(audio_bytes):
    with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
        tmp.write(audio_bytes)
        tmp_path = tmp.name

    try:
        segments, _ = whisper_model.transcribe(tmp_path, beam_size=5)
        return " ".join([segment.text for segment in segments]).strip()
    finally:
        os.remove(tmp_path)


@st.cache_resource
def get_task_executor():
    return ThreadPoolExecutor(max_workers=1, thread_name_prefix="finance-chat")

# Initialize and Display Chat
if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])


@st.fragment(run_every="1s")
def render_background_tasks():
    tasks = st.session_state.background_tasks
    completed_tasks = []

    for task in tasks:
        future = task["future"]
        if future.done():
            try:
                transcript, response = future.result()
                if task["is_audio"]:
                    st.session_state.messages[task["user_message_index"]][
                        "content"
                    ] = transcript or "🎙️ Audio message (transcription unavailable)"
                with st.chat_message("assistant"):
                    st.markdown(response)
                st.session_state.messages.append(
                    {"role": "assistant", "content": response}
                )
            except Exception as error:
                error_message = f"Request failed: {error}"
                with st.chat_message("assistant"):
                    st.error(error_message)
                st.session_state.messages.append(
                    {"role": "assistant", "content": error_message}
                )
            completed_tasks.append(task)
        elif future.running():
            st.info(f"Working on: {task['label']}")
        else:
            st.caption(f"Queued: {task['label']}")

    if completed_tasks:
        completed_ids = {id(task) for task in completed_tasks}
        st.session_state.background_tasks = [
            task
            for task in tasks
            if id(task) not in completed_ids
        ]


if "background_tasks" not in st.session_state:
    st.session_state.background_tasks = []

render_background_tasks()

# --- 4. The Multimodal Chat Input ---
# Native 2026 feature: accept_audio adds the mic icon inside the bar
user_input = st.chat_input("What is up?", accept_audio=True)

if user_input:
    audio_bytes = user_input.audio.getvalue() if user_input.audio else None
    prompt = user_input.text or ""

    if prompt or audio_bytes is not None:
        user_message = (
            "🎙️ Audio message (transcribing...)"
            if audio_bytes is not None
            else prompt
        )
        with st.chat_message("user"):
            st.markdown(user_message)
        st.session_state.messages.append({"role": "user", "content": user_message})
        user_message_index = len(st.session_state.messages) - 1

        future = get_task_executor().submit(
            run_query, prompt, audio_bytes, transcribe_audio
        )
        st.session_state.background_tasks.append(
            {
                "future": future,
                "label": prompt if audio_bytes is None else "Audio message",
                "is_audio": audio_bytes is not None,
                "user_message_index": user_message_index,
            }
        )

elif not st.session_state.messages:
    with st.chat_message("assistant"):
        st.write(
            "Hello, I'm your foxy finance expert. Click the 🎙️ to talk or type below!"
        )
