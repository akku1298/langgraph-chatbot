import streamlit as st
from backend import chatbot, retrieve_all_threads
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
import uuid
import traceback


def generate_thread_id():
    return uuid.uuid4()

def reset_chat():
    thread_id = generate_thread_id()
    st.session_state["thread_id"] = thread_id
    add_thread(thread_id)
    st.session_state["message_history"] = []

def add_thread(thread_id):
    if thread_id not in st.session_state["chat_threads"]:
        st.session_state["chat_threads"].append(thread_id)

def load_conversation(thread_id):
    state = chatbot.get_state(config={"configurable": {"thread_id": thread_id}})
    return state.values.get("messages", [])

def get_chat_title(thread_id):
    for msg in load_conversation(thread_id):
        if isinstance(msg, HumanMessage):
            title = " ".join(msg.text.split())  # remove line breaks
            return title[:30] + "..." if len(title) > 30 else title
    return "New Chat"

#============= Session Initialization =========

if "message_history" not in st.session_state:
    st.session_state["message_history"] = []

if "thread_id" not in st.session_state:
    st.session_state["thread_id"] = generate_thread_id()

if "chat_threads" not in st.session_state:
    st.session_state["chat_threads"]= retrieve_all_threads()

add_thread(st.session_state["thread_id"])

#=========== Sidebar======================
st.sidebar.title("Langgraph Chatbot")

if st.sidebar.button("New Chat"):
    reset_chat()

st.sidebar.header("My Conversation")
for thread_id in st.session_state["chat_threads"][::-1]:
    if st.sidebar.button(get_chat_title(thread_id), key=str(thread_id)):
        st.session_state["thread_id"] = thread_id
        messages = load_conversation(thread_id)

        temp_messages=[]
        for msg in messages:
            if isinstance(msg, HumanMessage):
                temp_messages.append({"role": "user", "content": msg.text})
            elif isinstance(msg, AIMessage):
                temp_messages.append({"role": "assistant", "content": msg.text})
        st.session_state["message_history"] = temp_messages
            


# ==================== Main Ui =================

#Render History

for message in st.session_state["message_history"]:
    with st.chat_message(message["role"]):
        st.text(message['content'])

user_input = st.chat_input("type here")

if user_input:
    st.session_state["message_history"].append({"role":"user", "content":user_input})
    with st.chat_message("user"):
        st.text(user_input)

    CONFIG={
        "configurable" : {"thread_id": st.session_state["thread_id"]},
        "metadat":{"thread_id": st.session_state["thread_id"]},
        "run_name":"chat_run"
    }

    with st.chat_message("assistant"):
        status_holder = {"box": None}

        def ai_only_stream():
            for message_chunk, metadata in chatbot.stream(
                {"messages": [HumanMessage(content=user_input)]},
                config=CONFIG,
                stream_mode="messages",
            ):

                if isinstance(message_chunk, ToolMessage):
                    tool_name = getattr(message_chunk,"name","tool")
                    if status_holder["box"] is None:
                        status_holder["box"] = st.status(
                            f"🔧 Using `{tool_name}` …", expanded=True
                        )
                    else:
                        status_holder["box"].update(
                            label=f"🔧 Using `{tool_name}` …",
                            state="running",
                            expanded=True,
                        )

                if isinstance(message_chunk, AIMessage):
                     if message_chunk.text:  # skips empty and signature-only chunks
                        yield message_chunk.text

        try:
            ai_message = st.write_stream(ai_only_stream())
        except Exception:
            # Keep full details in the server logs, show a friendly message in the UI.
            traceback.print_exc()

            if status_holder["box"] is not None:
                status_holder["box"].update(
                    label="⚠️ Tool failed", state="error", expanded=False
                )

            st.error("The assistant hit a temporary error. Please try again.")
            ai_message = "Sorry, I couldn't complete that request. Please try again."
        else:
            # Finalize only if a tool was actually used
            if status_holder["box"] is not None:
                status_holder["box"].update(
                    label="✅ Tool finished", state="complete", expanded=False
                )

    # Save assistant message
    st.session_state["message_history"].append(
        {"role": "assistant", "content": ai_message}
    )