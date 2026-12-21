from threading import RLock

import streamlit as st


_MAX_MESSAGES = 6
_api_conversations = {}
_api_conversations_lock = RLock()


def _get_history(conversation_id=None):
    if conversation_id is not None:
        with _api_conversations_lock:
            return _api_conversations.setdefault(conversation_id, [])

    if "conversation_history" not in st.session_state:
        st.session_state.conversation_history = []

    return st.session_state.conversation_history


def add_message(role, content, conversation_id=None):
    message = {"role": role, "content": content}

    if conversation_id is not None:
        with _api_conversations_lock:
            history = _api_conversations.setdefault(conversation_id, [])
            history.append(message)
            del history[:-_MAX_MESSAGES]
        return

    history = _get_history()
    history.append(message)
    if len(history) > _MAX_MESSAGES:
        del history[:-_MAX_MESSAGES]


def get_conversation(conversation_id=None):
    if conversation_id is not None:
        with _api_conversations_lock:
            history = list(_api_conversations.get(conversation_id, []))
    else:
        history = list(_get_history())

    return "\n".join(
        f"{message['role'].capitalize()}: {message['content']}"
        for message in history
    )


def clear_memory(conversation_id=None):
    if conversation_id is not None:
        with _api_conversations_lock:
            _api_conversations.pop(conversation_id, None)
        return

    st.session_state.conversation_history = []
