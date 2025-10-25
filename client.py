from google import genai
from google.genai import types
client = genai.Client(api_key="AIzaSyCQz3IzORsZ4tjcKb_AGgLgjCKn-SNkQEo",)

response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents="what is photoshop",
    config=types.GenerateContentConfig(
        thinking_config=types.ThinkingConfig(thinking_budget=0) # Disables thinking
    ),
)
# response = client.models.generate_content(
#     model="gemini-2.5-flash",
#     contents="who is pm of india",
# )

print(response.text.replace("*", ""))