import os
import json
import PyPDF2
import docx
import requests
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "llama-3.1-8b-instant"


def extract_text_from_pdf(file_path):
    text = ""
    try:
        with open(file_path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                extracted = page.extract_text()
                if extracted:
                    text += extracted + "\n"
    except Exception as e:
        raise ValueError(f"Failed to read PDF: {str(e)}")
    return text.strip()


def extract_text_from_docx(file_path):
    text = ""
    try:
        doc = docx.Document(file_path)
        for para in doc.paragraphs:
            if para.text.strip():
                text += para.text + "\n"
    except Exception as e:
        raise ValueError(f"Failed to read DOCX: {str(e)}")
    return text.strip()


def extract_resume_text(file_path, filename):
    ext = filename.rsplit(".", 1)[-1].lower()
    if ext == "pdf":
        return extract_text_from_pdf(file_path)
    elif ext == "docx":
        return extract_text_from_docx(file_path)
    else:
        raise ValueError("Unsupported file type. Only PDF and DOCX are allowed.")


def analyze_resume_with_ai(resume_text):
    # Trim to avoid token limit issues
    resume_text = resume_text[:3000]

    prompt = """Analyze this resume and return ONLY a JSON object with these exact keys:
name, skills (array), education, experience, summary, strengths (array), weaknesses (array), missing_skills (array), suggestions (array), score (integer 0-100).
No markdown. No explanation. Just the JSON object.

Resume:
""" + resume_text

    try:
        headers = {
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": MODEL,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.3,
            "max_tokens": 1024
        }

        response = requests.post(GROQ_URL, headers=headers, json=payload, timeout=60)

        # Print error details if request fails
        if response.status_code != 200:
            raise ValueError(f"Groq error {response.status_code}: {response.text}")

        raw = response.json()["choices"][0]["message"]["content"].strip()

        # Clean up markdown if present
        if "```" in raw:
            lines = raw.split("\n")
            lines = [l for l in lines if not l.strip().startswith("```")]
            raw = "\n".join(lines).strip()

        # Extract JSON
        start = raw.find("{")
        end = raw.rfind("}") + 1
        if start != -1 and end > start:
            raw = raw[start:end]

        data = json.loads(raw)

        result = {
            "name": str(data.get("name", "Unknown")),
            "skills": list(data.get("skills", [])),
            "education": str(data.get("education", "")),
            "experience": str(data.get("experience", "")),
            "summary": str(data.get("summary", "")),
            "strengths": list(data.get("strengths", [])),
            "weaknesses": list(data.get("weaknesses", [])),
            "missing_skills": list(data.get("missing_skills", [])),
            "suggestions": list(data.get("suggestions", [])),
            "score": int(data.get("score", 0))
        }

        return result

    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON from Groq: {str(e)}")
    except Exception as e:
        raise ValueError(f"AI analysis failed: {str(e)}")