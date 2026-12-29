
import os
import json
import requests
from dotenv import load_dotenv


# 1. Load environment configuration

load_dotenv()

API_KEY = os.getenv("OPENROUTER_API_KEY")

API_URL = "https://openrouter.ai/api/v1/chat/completions"

MODEL = "openrouter/free"


# 2. Create a local calculation tool

def calculate(num1, num2, operation):

    if operation == "add":
        return num1 + num2

    elif operation == "subtract":
        return num1 - num2

    elif operation == "multiply":
        return num1 * num2

    elif operation == "divide":
        if num2 == 0:
            raise ValueError("Cannot divide by zero")
        return num1 / num2

    else:
        raise ValueError("Unsupported calculation operation")


# 3. Register the available local tools

tool_registry = {
    "calculate": calculate
}


# 4. Declare the tool using JSON schema

tools = [
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "Perform a mathematical calculation using two numbers.",
            "parameters": {
                "type": "object",
                "properties": {
                    "num1": {
                        "type": "number",
                        "description": "First number"
                    },
                    "num2": {
                        "type": "number",
                        "description": "Second number"
                    },
                    "operation": {
                        "type": "string",
                        "enum": [
                            "add",
                            "subtract",
                            "multiply",
                            "divide"
                        ],
                        "description": "Calculation operation"
                    }
                },
                "required": [
                    "num1",
                    "num2",
                    "operation"
                ],
                "additionalProperties": False
            }
        }
    }
]


# 5. Send a request to OpenRouter

def send_llm_request(messages):

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": MODEL,
        "messages": messages,
        "tools": tools,
        "tool_choice": "auto"
    }

    response = requests.post(
        API_URL,
        headers=headers,
        json=payload,
        timeout=60
    )

    response.raise_for_status()

    return response.json()


# 6. Parse and route the LLM function calls

def execute_tool_calls(tool_calls, messages):

    for tool_call in tool_calls:

        function_details = tool_call["function"]

        function_name = function_details["name"]

        arguments = json.loads(
            function_details["arguments"]
        )

        print("\nFunction Name:", function_name)
        print("Function Arguments:", arguments)

        # Check whether the requested tool exists

        if function_name not in tool_registry:
            result = {
                "error": f"Unknown function: {function_name}"
            }

        else:
            try:
                selected_tool = tool_registry[function_name]

                # Validate arguments before execution
                if set(arguments.keys()) != {
                    "num1", "num2", "operation"
                }:
                    raise ValueError("Invalid function arguments")

                # Execute the local Python function
                tool_output = selected_tool(**arguments)

                result = {
                    "result": tool_output
                }

                print("Tool Execution Result:", tool_output)

            except (ValueError, TypeError) as error:

                result = {
                    "error": str(error)
                }

                print("Tool Execution Error:", error)

        # 7. Return the tool output to model chat context

        tool_message = {
            "role": "tool",
            "tool_call_id": tool_call["id"],
            "content": json.dumps(result)
        }

        messages.append(tool_message)

    return messages


# 8. Main tool execution routing loop

def run_tool_agent(user_prompt):

    messages = [
        {
            "role": "user",
            "content": user_prompt
        }
    ]

    max_iterations = 5

    for iteration in range(max_iterations):

        print(f"\n--- LLM Request {iteration + 1} ---")

        response_data = send_llm_request(messages)

        assistant_message = response_data["choices"][0]["message"]

        # Preserve the assistant response in conversation context
        messages.append(assistant_message)

        tool_calls = assistant_message.get("tool_calls") or []

        # If no tool call is returned, display the final answer
        if not tool_calls:

            final_answer = assistant_message.get("content")

            print("\nFinal LLM Response:")
            print(final_answer)

            return final_answer

        print("\nLLM requested tool execution.")

        # Parse and execute requested tools
        execute_tool_calls(tool_calls, messages)

        print("\nTool output returned to model context.")

    raise RuntimeError("Maximum tool execution iterations reached.")


# 9. Application entry point

if __name__ == "__main__":

    if not API_KEY:
        raise ValueError(
            "OPENROUTER_API_KEY is missing. Check your .env file."
        )

    user_input = input(
        "Enter your calculation request: "
    )

    try:

        run_tool_agent(user_input)

    except requests.exceptions.RequestException as error:

        print("\nAPI Request Error:", error)

    except (KeyError, IndexError, json.JSONDecodeError) as error:

        print("\nResponse Processing Error:", error)

    except RuntimeError as error:

        print("\nExecution Error:", error)
