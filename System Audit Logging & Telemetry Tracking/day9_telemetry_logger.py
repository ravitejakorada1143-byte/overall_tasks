import os
import time
import json
import logging
import requests
from dotenv import load_dotenv

load_dotenv()

openrouter_key = os.getenv("OPENROUTER_API_KEY")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)


def execute_llm_request(prompt_text):
    start_time = time.time()

    logging.info("Starting LLM request...")

    headers = {
        "Authorization": f"Bearer {openrouter_key}",
        "Content-Type": "application/json"
    }

    request_body = {
        "model": "openrouter/free",
        "messages": [
            {
                "role": "user",
                "content": prompt_text
            }
        ],
        "temperature": 0
    }

    try:
        session = requests.Session()
        session.trust_env = False

        response = session.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers=headers,
            json=request_body,
            timeout=30
        )

        latency = round(time.time() - start_time, 3)

        if response.status_code != 200:
            logging.error("LLM request failed.")

            telemetry = {
                "status": "FAILED",
                "latency_seconds": latency,
                "error": response.text
            }

            return None, telemetry

        response_data = response.json()

        usage = response_data.get("usage", {})

        input_tokens = usage.get("prompt_tokens", 0)
        output_tokens = usage.get("completion_tokens", 0)

        telemetry = {
            "status": "SUCCESS",
            "latency_seconds": latency,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": input_tokens + output_tokens
        }

        logging.info(
            f"LLM request completed successfully. "
            f"Latency: {latency}s | "
            f"Total tokens: {telemetry['total_tokens']}"
        )

        output = response_data.get("choices", [{}])[0].get(
            "message", {}
        ).get("content", "")

        return output, telemetry

    except requests.exceptions.RequestException as error:
        latency = round(time.time() - start_time, 3)

        logging.error(
            f"LLM request failed after {latency}s."
        )

        telemetry = {
            "status": "FAILED",
            "latency_seconds": latency,
            "error": str(error)
        }

        return None, telemetry


if __name__ == "__main__":

    prompt = """
    Extract the following candidate information:

    Name: Ravi Teja
    Email: raviteja@example.com
    Role: GenAI Engineer

    Return the information as JSON.
    """

    output, telemetry = execute_llm_request(prompt)

    print("\n--- LLM Output ---")
    print(output)

    print("\n--- Telemetry Data ---")
    print(json.dumps(telemetry, indent=2))