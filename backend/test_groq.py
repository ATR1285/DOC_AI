import os
import asyncio
from langchain_groq import ChatGroq
from dotenv import load_dotenv

async def test_groq():
    load_dotenv()
    api_key = os.getenv("GROQ_API_KEY") or ""
    display_key = api_key[:10] if api_key else "MISSING"
    print(f"Testing key: {display_key}...")
    
    llm = ChatGroq(
        api_key=api_key,
        model="llama-3.3-70b-versatile",
        temperature=0
    )
    
    try:
        response = await llm.ainvoke("Hello, are you there?")
        print("Success!")
        print(f"Response: {response.content}")
    except Exception as e:
        print(f"Failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_groq())
