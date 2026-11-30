
import os
import json

from dotenv import load_dotenv
from groq import Groq

from tools import calculator, search_web
from memory import add_memory, get_memory


load_dotenv()

client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)


MODEL = "openai/gpt-oss-20b"


tools = [
    {
        "type": "function",
        "function": {
            "name": "calculator",
            "description": "Calculate a mathematical expression.",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string"
                    }
                },
                "required": ["expression"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_web",
            "description": "Search the internet for current information.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string"
                    }
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "save_memory",
            "description": "Save important information when the user asks you to remember it.",
            "parameters": {
                "type": "object",
                "properties": {
                    "information": {
                        "type": "string"
                    }
                },
                "required": ["information"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_memory",
            "description": "Retrieve information previously saved about the user.",
            "parameters": {
                "type": "object",
                "properties": {}
            }
        }
    }
]


system_message = (
    "You are a helpful AI assistant. "
    "You have access to the complete conversation history of the current chat. "
    "Use previous messages to understand follow-up questions and remember context "
    "within this conversation. "
    "Use calculator for mathematical calculations. "
    "Use search_web for current, latest, recent or time-sensitive information. "
    "Use save_memory when the user explicitly asks you to remember something. "
    "Use get_memory when you need previously saved information. "
    "Do not save information unless the user asks you to remember it. "
    "Never make up information."
)


def execute_tool(tool_name, arguments):

    if tool_name == "calculator":
        return calculator(arguments["expression"])

    elif tool_name == "search_web":
        return search_web(arguments["query"])

    elif tool_name == "save_memory":
        return add_memory(arguments["information"])

    elif tool_name == "get_memory":
        return get_memory()

    return "Error: Unknown tool."


def prepare_messages(user_input, messages):

    if (
        not messages
        or messages[-1].get("role") != "user"
        or messages[-1].get("content") != user_input
    ):
        messages.append({
            "role": "user",
            "content": user_input
        })


# EXISTING NORMAL AGENT

def run_agent(user_input, messages):

    prepare_messages(user_input, messages)

    while True:

        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=tools,
            tool_choice="auto"
        )

        assistant_message = response.choices[0].message

        if assistant_message.tool_calls:

            messages.append(
                assistant_message.model_dump(exclude_none=True)
            )

            for tool_call in assistant_message.tool_calls:

                arguments = json.loads(
                    tool_call.function.arguments
                )

                result = execute_tool(
                    tool_call.function.name,
                    arguments
                )

                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": str(result)
                })

            continue

        answer = assistant_message.content or ""

        messages.append({
            "role": "assistant",
            "content": answer
        })

        return answer


# STREAMING AGENT


def run_agent_stream(user_input, messages):

    prepare_messages(user_input, messages)

    while True:

        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=tools,
            tool_choice="auto",
            stream=True
        )

        tool_calls = {}
        answer_parts = []

        for chunk in response:

            delta = chunk.choices[0].delta

            if delta.content:
                answer_parts.append(delta.content)

                # Send each generated chunk immediately
                yield delta.content

            if delta.tool_calls:

                for tool_call in delta.tool_calls:

                    index = tool_call.index

                    if index not in tool_calls:
                        tool_calls[index] = {
                            "id": "",
                            "name": "",
                            "arguments": ""
                        }

                    if tool_call.id:
                        tool_calls[index]["id"] = tool_call.id

                    if tool_call.function.name:
                        tool_calls[index]["name"] = (
                            tool_call.function.name
                        )

                    if tool_call.function.arguments:
                        tool_calls[index]["arguments"] += (
                            tool_call.function.arguments
                        )

        if tool_calls:

            assistant_tool_calls = []

            for index in sorted(tool_calls):

                call = tool_calls[index]

                assistant_tool_calls.append({
                    "id": call["id"],
                    "type": "function",
                    "function": {
                        "name": call["name"],
                        "arguments": call["arguments"]
                    }
                })

            messages.append({
                "role": "assistant",
                "content": None,
                "tool_calls": assistant_tool_calls
            })

            for call in assistant_tool_calls:

                arguments = json.loads(
                    call["function"]["arguments"]
                )

                result = execute_tool(
                    call["function"]["name"],
                    arguments
                )

                messages.append({
                    "role": "tool",
                    "tool_call_id": call["id"],
                    "content": str(result)
                })

            continue

        answer = "".join(answer_parts)

        messages.append({
            "role": "assistant",
            "content": answer
        })

        return
