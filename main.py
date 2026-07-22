import os
import json
import argparse

from dotenv import load_dotenv
from openai import OpenAI

from prompts import system_prompt
from functions.call_function import (
    call_function,
    available_functions,
)

# Load environment variables
load_dotenv()

api_key = os.environ.get("OPENROUTER_API_KEY")

if api_key is None:
    raise RuntimeError(
        "OPENROUTER_API_KEY not found. Please add it to your .env file."
    )

# Create OpenRouter client
client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=api_key,
)

# Parse command-line arguments
parser = argparse.ArgumentParser(description="Chatbot")
parser.add_argument("user_prompt", type=str, help="User prompt")
parser.add_argument(
    "--verbose",
    action="store_true",
    help="Enable verbose output",
)
args = parser.parse_args()

# Initial conversation
messages = [
    {"role": "system", "content": system_prompt},
    {"role": "user", "content": args.user_prompt},
]

# Let the agent iterate
for _ in range(20):
    response = client.chat.completions.create(
        model="openrouter/free",
        messages=messages,
        tools=available_functions,
    )

    message = response.choices[0].message
    messages.append(message)

    if response.usage is None:
        raise RuntimeError(
            "API response did not include usage information."
        )

    if args.verbose:
        print(f"User prompt: {args.user_prompt}")
        print(f"Prompt tokens: {response.usage.prompt_tokens}")
        print(f"Response tokens: {response.usage.completion_tokens}")

    # Model requested one or more tool calls
    if message.tool_calls:
        for tool_call in message.tool_calls:
            result_message = call_function(tool_call, args.verbose)

            if not result_message["content"]:
                raise RuntimeError(
                    "Function returned no content."
                )

            messages.append(result_message)

            if args.verbose:
                print(f"-> {result_message['content']}")

    # Model is finished
    else:
        print("Final response:")
        print(message.content)
        break

# Safety limit reached
else:
    print("Error: Maximum number of iterations reached.")
    raise SystemExit(1)
