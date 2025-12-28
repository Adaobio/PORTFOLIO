import asyncio
import os
from dotenv import load_dotenv
from emergentintegrations.llm.chat import LlmChat, UserMessage

load_dotenv()

async def main():
    api_key = os.environ.get("EMERGENT_LLM_KEY")
    if not api_key:
        print("No API Key found")
        return

    chat = LlmChat(
        api_key=api_key,
        session_id="test-session",
        system_message="You are a helpful assistant."
    ).with_model("openai", "gpt-4o")

    user_msg = UserMessage(text="Hello, are you operational?")
    try:
        response = await chat.send_message(user_msg)
        print(f"Type: {type(response)}")
        print(f"Response: {response}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(main())
