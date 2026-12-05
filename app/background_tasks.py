import threading

if __package__:
    from .agentgrid_assistant import FinanceAssistant
else:
    from agentgrid_assistant import FinanceAssistant


_assistant = None
_assistant_lock = threading.Lock()


def _get_assistant():
    global _assistant
    with _assistant_lock:
        if _assistant is None:
            _assistant = FinanceAssistant()
        return _assistant


def run_query(query: str, history=None, previous_tasks=None) -> str:
    if not query.strip():
        raise ValueError("Query must not be empty")

    conversation = list(history or [])
    for task in previous_tasks or []:
        conversation.append({"role": "user", "content": task["label"]})
        try:
            response = task["future"].result()
        except Exception:
            response = "The previous request failed and has no response."
        conversation.append({"role": "assistant", "content": response})

    return _get_assistant().answer(query, conversation)
