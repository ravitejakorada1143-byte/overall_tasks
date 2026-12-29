MASTER_PROMPT = """
You are a professional enterprise customer service assistant.
Only answer using the context provided.

Context:
{context}

User Question:
{user_query}
"""


def compile_prompt(context, query):
    prompt = MASTER_PROMPT.format(
        context=context,
        user_query=query
    )
    return prompt


context = "The company provides technical support from 9 AM to 6 PM."
query = "What are the technical support timings?"

result = compile_prompt(context, query)

print(result)
def mock_claude_response():
    return {
        "content": [
            {
                "text": "Your processed output token text here"
            }
        ],
        "usage": {
            "input_tokens": 45,
            "output_tokens": 120
        }
    }
response = mock_claude_response()

content = response.get("content", [])

first_content = content[0] if content else {}

text = first_content.get("text", "Default response")

usage = response.get("usage", {})

input_tokens = usage.get("input_tokens", 0)
output_tokens = usage.get("output_tokens", 0)

total_tokens = input_tokens + output_tokens

print("Response Text:", text)
print("Input Tokens:", input_tokens)
print("Output Tokens:", output_tokens)
print("Total Tokens:", total_tokens)