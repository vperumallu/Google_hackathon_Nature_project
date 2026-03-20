import os
import asyncio
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

async def main():
    client = genai.Client(api_key=os.getenv('GEMINI_API_KEY'))
    r = await client.aio.models.generate_content(
        model='gemini-2.5-flash',
        contents='Explain AI in a few words. Return JSON like {"response": "..."}',
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.2,
            max_output_tokens=1500,
        )
    )
    print("RESPONSE:", repr(r.text))

if __name__ == '__main__':
    asyncio.run(main())
