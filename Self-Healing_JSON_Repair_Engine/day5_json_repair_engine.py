import os
import json
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY")
)

candidate_output = """
{
    "name": "K Raviteja",
    "email": "raviteja@example.com",
    "role": "GenAI Engineer",
}
"""

def validate_json(data):

    try:
        parsed_data = json.loads(data)
        print("JSON validation successful.")
        return parsed_data

    except json.JSONDecodeError as error:
        print("Invalid JSON detected.")
        print("Error:", error)
        return None
    
def repair_json(data, error_message):

    repair_instruction = f"""
You are a JSON correction assistant.

The following JSON is invalid:

{data}

The parser reported this error:

{error_message}

Correct the JSON syntax.

Rules:
- Return only valid JSON.
- Do not use Markdown code blocks.
- Do not add explanations.
- Keep the original information unchanged.
"""

    try:
        response = client.chat.completions.create(
            model="openrouter/free",
            messages=[
                {
                    "role": "system",
                    "content": "You repair JSON syntax without changing the data."
                },
                {
                    "role": "user",
                    "content": repair_instruction
                }
            ]
        )

        repaired_data = response.choices[0].message.content.strip()

        return repaired_data

    except Exception as error:
        print("Repair API error:", error)
        return None
def process_json(data):

    validated = validate_json(data)

    if validated is not None:
        return validated

    try:
        json.loads(data)

    except json.JSONDecodeError as error:
        repaired = repair_json(data, str(error))

        if repaired is None:
            return None

        return validate_json(repaired)
def process_json(data, attempt=1, max_attempts=3):

    if attempt > max_attempts:
        print("Maximum repair attempts reached.")
        return None

    try:
        return json.loads(data)

    except json.JSONDecodeError as error:

        print(f"Repair attempt {attempt} started.")

        repaired_data = repair_json(data, str(error))

        if repaired_data is None:
            return None

        return process_json(
            repaired_data,
            attempt + 1,
            max_attempts
        )
if __name__ == "__main__":

    print("Starting JSON repair engine...")

    result = process_json(candidate_output)

    if result is not None:
        print("\nFinal Valid JSON:")
        print(json.dumps(result, indent=2))
    else:
        print("\nUnable to produce valid JSON.")