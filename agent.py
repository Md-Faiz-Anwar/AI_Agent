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
                        "type": "string",
                        "description": "The mathematical expression to calculate."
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
            "description": (
                "Search the internet for current, latest, recent, "
                "or factual information that may have changed."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The search query."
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
                        "type": "string",
                        "description": "Information to remember."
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


stored_memory = get_memory()


system_message = (
    "You are a helpful AI agent. "
    "Use the calculator tool for mathematical calculations. "
    "Use the search_web tool for current, latest, recent, "
    "today's, or time-sensitive information. "
    "Use save_memory when the user explicitly asks you to remember "
    "something important. "
    "Use get_memory when you need previously saved information. "
    "Do not save information unless the user asks you to remember it. "
    "Do not make up information. "
    f"\n\nPreviously saved memory about the user:\n{stored_memory}"
)


def run_agent(user_input, messages):

    messages.append(
        {
            "role": "user",
            "content": user_input
        }
    )

    while True:

        response = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=messages,
            tools=tools,
            tool_choice="auto"
        )

        assistant_message = response.choices[0].message

        if assistant_message.tool_calls:

            messages.append(assistant_message)

            for tool_call in assistant_message.tool_calls:

                tool_name = tool_call.function.name

                arguments = json.loads(
                    tool_call.function.arguments
                )


                if tool_name == "calculator":

                    expression = arguments["expression"]

                    result = calculator(expression)


                elif tool_name == "search_web":

                    query = arguments["query"]

                    result = search_web(query)


                elif tool_name == "save_memory":

                    information = arguments["information"]

                    result = add_memory(information)


                elif tool_name == "get_memory":

                    result = get_memory()


                else:

                    result = "Error: Unknown tool."


                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result
                    }
                )

            continue


        answer = assistant_message.content

        messages.append(
            {
                "role": "assistant",
                "content": answer
            }
        )

        return answer