
import requests

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "qwen3:1.7b"


LANGUAGE_RULES = {
    "ka": """
დაწერე მხოლოდ გამართული ქართულით.
გამოიყენე ბუნებრივი ქართული სიტყვები და სწორი გრამატიკა.
არ გამოიყენო უაზრო ან ხელოვნურად შედგენილი ფრაზები.
არ გაიმეორო ერთი და იგივე აზრი.
""",
    "en": """
Write in clear, natural, grammatically correct English.
Use meaningful and practical explanations.
Avoid repetition, awkward phrases, and invented words.
"""
}


def generate_text(prompt: str, language: str = "ka") -> str:
    """
    Generate text locally using Ollama.
    Supported languages: Georgian (ka), English (en).
    """

    language = language.lower().strip()

    if language not in LANGUAGE_RULES:
        raise ValueError("Unsupported language. Use 'ka' or 'en'.")

    full_prompt = f"""
You are a professional digital product writer.

LANGUAGE REQUIREMENTS:
{LANGUAGE_RULES[language]}

CONTENT REQUIREMENTS:
- Follow the user's topic precisely.
- Write useful, informative and practical content.
- Use clear headings when appropriate.
- Avoid repeating sentences or paragraphs.
- Do not invent facts.
- Do not include explanations about your thinking.
- Return only the requested content.

USER REQUEST:
{prompt}
"""

    payload = {
        "model": MODEL_NAME,
        "prompt": full_prompt,
        "stream": False,
        "think": False,
        "options": {
            "temperature": 0.5,
            "num_ctx": 3072,
            "num_predict": 700,
            "repeat_penalty": 1.2
        }
    }

    try:
        response = requests.post(
            OLLAMA_URL,
            json=payload,
            timeout=600
        )

        response.raise_for_status()
        data = response.json()

        result = data.get("response", "").strip()

        if not result:
            raise RuntimeError("AI-მ ცარიელი პასუხი დააბრუნა.")

        return result

    except requests.exceptions.ConnectionError:
        raise RuntimeError(
            "Ollama ვერ უკავშირდება. შეამოწმე, გაშვებულია თუ არა Ollama."
        )

    except requests.exceptions.Timeout:
        raise RuntimeError(
            "AI მოდელს პასუხისთვის მეტი დრო დასჭირდა."
        )

    except requests.exceptions.RequestException as error:
        raise RuntimeError(f"AI generation error: {error}")
