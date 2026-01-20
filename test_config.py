import os
import time
from google import genai
from google.genai.types import GenerateContentConfig, Tool, GoogleSearch
from dotenv import load_dotenv

load_dotenv()

client = genai.Client(api_key=os.environ["GOOGLE_API_KEY"])

print("Testing Gemini 3 Flash Thinking Level...")

try:
    response = client.models.generate_content(
        model="gemini-3-flash-preview",
        contents="Why is the sky blue? Explain with physics.",
        config=GenerateContentConfig(
            thinking_level="HIGH",
            temperature=0.7
        )
    )
    print("Success!")
    print(response.text[:100])
except Exception as e:
    print(f"Error: {e}")
