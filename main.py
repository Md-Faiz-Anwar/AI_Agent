import os
import json

from dotenv import load_dotenv
from groq import Groq

from tools import calculator, search_web
from memory import add_memory, get_memory


# --------------------------------------------------
# Load environment variables
# --------------------------------------------------

load_dotenv()

client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)


# --------------------------------------------------
# Define available tools
# --------------------------------------------------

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
            "description": "Save important information about the user for future conversations.",
            "parameters": {
                "type": "object",
                "properties": {
                    "information": {
                        "type": "string",
                        "description": "The information that should be remembered."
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
            "description": "Retrieve information previously saved in memory.",
            "parameters": {
                "type": "object",
                "properties": {}
            }
        }
    }
]


# --------------------------------------------------
# Conversation history
# --------------------------------------------------

stored_memory = get_memory()

messages = [
    {
        "role": "system",
        "content": (
            "You are a helpful AI agent. "
            "Use the calculator tool for mathematical calculations. "
            "Use the search_web tool for current or recent information. "
            "Use save_memory when the user explicitly asks you to remember "
            "important personal preferences or information. "
            "Use get_memory when you need information stored in memory. "
            "Do not save information unless the user asks you to remember it."
        )
    }, 
    {
        "role" : "system",
        "content" : f"Previously saved memory about th user:\n{stored_memory}"
    }
]


# --------------------------------------------------
# Main agent loop
# --------------------------------------------------

while True:

    user_input = input("\nYou: ")

    if user_input.lower() in ["exit", "quit"]:
        print("AI: Goodbye!")
        break

    messages.append(
        {
            "role": "user",
            "content": user_input
        }
    )


    # --------------------------------------------------
    # Agent loop
    # --------------------------------------------------

    while True:

        response = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=messages,
            tools=tools,
            tool_choice="auto"
        )

        assistant_message = response.choices[0].message


        # --------------------------------------------------
        # If AI wants to use a tool
        # --------------------------------------------------

        if assistant_message.tool_calls:

            # Add AI's tool request to conversation
            messages.append(assistant_message)

            for tool_call in assistant_message.tool_calls:

                tool_name = tool_call.function.name

                arguments = json.loads(
                    tool_call.function.arguments
                )


                # ------------------------------------------
                # Calculator
                # ------------------------------------------

                if tool_name == "calculator":

                    expression = arguments["expression"]

                    print("\nTool used: Calculator")

                    result = calculator(expression)

                    print("Calculator result:", result)


                # ------------------------------------------
                # Web Search
                # ------------------------------------------

                elif tool_name == "search_web":

                    query = arguments["query"]

                    print("\nTool used: Web Search")
                    print("Search query:", query)

                    result = search_web(query)


                # ------------------------------------------
                # Memory tool
                # ------------------------------------------

                elif tool_name == "save_memory" :
                    information = arguments["information"]

                    result = add_memory(information)

                    print('Tool used: Memory')
                    print("Memory saved:", information)

                elif tool_name == "get_memory" :
                    result = get_memory()

                    print("Tool used: Memory")

                #------------------------------------------
                # Unknown Tool
                #------------------------------------------

                else:

                    result = "Error: Unknown tool."


                # ------------------------------------------
                # Send tool result back to AI
                # ------------------------------------------

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result
                    }
                )


            # Continue the agent loop
            continue


        # --------------------------------------------------
        # AI has no more tools → final answer
        # --------------------------------------------------

        else:

            answer = assistant_message.content

            print("\nAI:", answer)

            messages.append(
                {
                    "role": "assistant",
                    "content": answer
                }
            )

            break