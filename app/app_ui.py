from concurrent.futures import ThreadPoolExecutor

import streamlit as st

from background_tasks import run_query

@st.cache_resource
def get_task_executor():
    return ThreadPoolExecutor(max_workers=1, thread_name_prefix="finance-chat")


# Initialize chat state before processing input so a completion-triggered rerun
# cannot discard a message that the user just submitted.
if "messages" not in st.session_state:
    st.session_state.messages = []

if "background_tasks" not in st.session_state:
    st.session_state.background_tasks = []

user_input = st.chat_input("Ask a finance question")

if user_input:
    prompt = user_input.strip()
    if prompt:
        pending_tasks = list(st.session_state.background_tasks)
        pending_indices = {
            task["user_message_index"] for task in pending_tasks
        }
        history = [
            message
            for index, message in enumerate(st.session_state.messages)
            if index not in pending_indices
        ]
        st.session_state.messages.append({"role": "user", "content": prompt})
        user_message_index = len(st.session_state.messages) - 1

        future = get_task_executor().submit(
            run_query, prompt, history, pending_tasks
        )
        st.session_state.background_tasks.append(
            {
                "future": future,
                "label": prompt,
                "user_message_index": user_message_index,
            }
        )


for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if not st.session_state.messages:
    with st.chat_message("assistant"):
        st.write("Hello, I'm your finance assistant. Ask me a question.")


@st.fragment(run_every="1s")
def render_background_tasks():
    tasks = st.session_state.background_tasks
    completed_tasks = []

    for task in tasks:
        future = task["future"]
        if future.done():
            try:
                response = future.result()
                response_index = task["user_message_index"] + 1
                with st.chat_message("assistant"):
                    st.markdown(response)
                st.session_state.messages.insert(
                    response_index,
                    {"role": "assistant", "content": response}
                )
                for queued_task in tasks:
                    if (
                        queued_task is not task
                        and queued_task["user_message_index"] >= response_index
                    ):
                        queued_task["user_message_index"] += 1
            except Exception as error:
                error_message = f"Request failed: {error}"
                with st.chat_message("assistant"):
                    st.error(error_message)
                st.session_state.messages.insert(
                    task["user_message_index"] + 1,
                    {"role": "assistant", "content": error_message}
                )
                for queued_task in tasks:
                    if (
                        queued_task is not task
                        and queued_task["user_message_index"]
                        >= task["user_message_index"] + 1
                    ):
                        queued_task["user_message_index"] += 1
            completed_tasks.append(task)
        elif future.running():
            st.info(f"Working on: {task['label']}")
        else:
            st.caption(f"Queued: {task['label']}")

    if completed_tasks:
        st.session_state.background_tasks = [
            task for task in tasks if task not in completed_tasks
        ]
        st.rerun()


render_background_tasks()
