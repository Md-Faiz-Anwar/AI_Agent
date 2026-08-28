import json
import os

MEMORY_FILE = "memory.json"


def load_memory():
    if not os.path.exists(MEMORY_FILE):
        return []

    try:
        with open(MEMORY_FILE, "r", encoding="utf-8") as file:
            return json.load(file)

    except (json.JSONDecodeError, OSError):
        return []


def save_memory(memory):
    with open(MEMORY_FILE, "w", encoding="utf-8") as file:
        json.dump(memory, file, indent=4)


def add_memory(information):
    memory = load_memory()

    memory.append(information)
    
    save_memory(memory)

    return "Memory saved successfully."


def get_memory():
    memory = load_memory()

    if not memory:
        return "No memories stored."

    return json.dumps(memory, indent=2)