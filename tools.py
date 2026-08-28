import os
from simpleeval import simple_eval
from tavily import TavilyClient


def calculator(expression):
    try:
        result = simple_eval(expression)
        return str(result)
    
    except Exception:
        return "Error: Invalid mathematical expression."


def search_web(query):
    tavily = TavilyClient(
        api_key=os.getenv("TAVILY_API_KEY")
    )

    response = tavily.search(
        query=query,
        search_depth="basic",
        max_results=5
    )

    results = []

    for result in response["results"]:
        results.append(
            f"Title: {result['title']}\n"
            f"URL: {result['url']}\n"
            f"Content: {result['content']}"
        )

    return "\n\n".join(results)