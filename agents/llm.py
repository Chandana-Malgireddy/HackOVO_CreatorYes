import requests
import time

MODEL = "qwen3:1.7b"
OLLAMA_URL = "http://localhost:11434/api/chat"


def generate_response(
    prompt: str,
    instructions: str = "",
    output_schema: dict | None = None
) -> str:

    start = time.perf_counter()

    print("Processing with Qwen3...", flush=True)

    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "system",
                "content": instructions
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "stream": False,
        "think": False,
        "options": {
            "temperature": 0.0,
            "num_ctx": 4096,
            "num_predict": 512
        }
    }

    if output_schema is not None:
        payload["format"] = output_schema

    response = requests.post(
        OLLAMA_URL,
        json=payload,
        timeout=120
    )

    response.raise_for_status()

    print(f"Response time: {time.perf_counter() - start:.2f}s")

    return response.json()["message"]["content"]

if __name__ == "__main__":

    result = generate_response(
        prompt="A skincare brand wants beauty creators "
               "with a $2000 budget.",
        instructions="Extract product, niche and budget. "
                     "Return only JSON. Budget must be a number."
    )
    print(result)