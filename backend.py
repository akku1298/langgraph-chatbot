from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Annotated
from langchain_core.messages import BaseMessage, HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_core.tools import tool
from dotenv import load_dotenv
import sqlite3
import time


load_dotenv()

llm= ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite")

#Tools
# The wrapper's default region ("wt-wt") makes ddgs 9.x query
# wt.wikipedia.org, which does not exist. Use a real region instead.
search_tool = DuckDuckGoSearchRun(region="us-en")

@tool
def web_search(query: str) -> str:
    """Search the web for current news, facts, and up-to-date information.

    Use a short, focused search query.
    """
    last_error = None

    for attempt in range(2):
        try:
            results = search_tool.run(query)
            if results and "No good DuckDuckGo Search Result" not in results:
                return results
            last_error = None
            break
        except Exception as exc:
            last_error = exc
            if attempt == 0:
                time.sleep(1)

    if last_error is not None:
        return (
            "Web search is temporarily unavailable "
            f"({type(last_error).__name__}). Answer using your own knowledge "
            "and tell the user that live search could not be completed. "
            "Do not call the search tool again."
        )

    return (
        "No web results were found for this query. Answer using your own "
        "knowledge and tell the user that no live results were found."
    )

@tool
def calculator(first_num: float, second_num: float, operation: str)-> dict:
    """
    Perform a basic arithmetic operation on two numbers.
    Supported operations: add, sub, mul, div
    """
    try:
        if operation == "add":
            result = first_num + second_num
        elif operation == "sub":
            result = first_num - second_num
        elif operation == "mul":
            result = first_num * second_num
        elif operation == "div":
            if second_num == 0:
                return {"error": "Division by zero is not allowed"}
            result = first_num / second_num
        else:
            return {"error": f"Unsupported operation '{operation}'"}
        
        return {"first_num": first_num, "second_num": second_num, "operation": operation, "result": result}
    except Exception as e:
        return {"error": str(e)}


tools = [web_search, calculator]
llm_with_tools = llm.bind_tools(tools)

class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage],add_messages]

def chat_node(state: ChatState):
    """LLM node that may answer or request a tool call."""
    messages = state["messages"]
    response = llm_with_tools.invoke(messages)
    return {"messages": [response]}

def handle_tool_error(error: Exception) -> str:
    """Return a message to the model instead of crashing the app."""
    print(f"Tool error: {type(error).__name__}: {error}")
    return (
        "This tool failed temporarily. Continue without it and tell the user "
        "that the feature is currently unavailable."
    )


tool_node = ToolNode(tools, handle_tool_errors=handle_tool_error)


conn = sqlite3.connect(database="chatbot.db", check_same_thread=False)
checkpointer = SqliteSaver(conn=conn)

graph =StateGraph(ChatState)
graph.add_node('chat_node',chat_node)
graph.add_node("tools",tool_node)

graph.add_edge(START,'chat_node')
graph.add_conditional_edges("chat_node",tools_condition)
graph.add_edge('tools', 'chat_node')
graph.add_edge('chat_node', END)

chatbot= graph.compile(checkpointer=checkpointer)

def retrieve_all_threads():
    all_threads = set()
    for checkpoint in checkpointer.list(None):
        all_threads.add(checkpoint.config["configurable"]["thread_id"])
    return list(all_threads)