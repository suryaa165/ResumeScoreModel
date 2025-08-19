import re
import fitz  
import docx
import dateparser
from datetime import datetime
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
from pathlib import Path

MODEL = SentenceTransformer("all-MiniLM-L6-v2")

# --- Reference skill sets (embeddings) ---
AI_TEXT = "machine learning, deep learning, scikit-learn, PyTorch, TensorFlow, NLP, model training"
LLM_TEXT = "large language models, GPT, transformers, fine-tuning, huggingface, RAG, prompt engineering"
PY_TEXT  = "Python, pandas, numpy, scikit-learn, Django, Flask, FastAPI, pytest"

AI_VEC = MODEL.encode([AI_TEXT])[0]
LLM_VEC = MODEL.encode([LLM_TEXT])[0]
PY_VEC  = MODEL.encode([PY_TEXT])[0]

AI_KW  = ["machine learning","deep learning","pytorch","tensorflow","scikit-learn","nlp"]
LLM_KW = ["gpt","llm","transformer","huggingface","rag","fine-tune","prompt"]
PY_KW  = ["python","pandas","numpy","django","flask","fastapi","pytest"]

WEIGHTS = {"ai":0.30,"llm":0.25,"python":0.25,"exp":0.20}

# --- File parsing ---
def extract_text(path: Path):
    if path.suffix.lower() == ".pdf":
        doc = fitz.open(path)
        return " ".join([page.get_text() for page in doc])
    elif path.suffix.lower() in [".docx",".doc"]:
        d = docx.Document(path)
        return " ".join([p.text for p in d.paragraphs])
    else:
        return path.read_text(errors="ignore")

# --- Helpers ---
def cosine_score(text, ref_vec):
    vec = MODEL.encode([text])[0]
    return float(cosine_similarity([vec],[ref_vec])[0][0])

def keyword_score(text, keywords):
    text = text.lower()
    found = sum(1 for k in keywords if k in text)
    return found / max(1,len(keywords))

def extract_experience(text):
    matches = re.findall(r"([A-Za-z]{3,9}\s*\d{4}|\d{4})\s*[-–]\s*(Present|\d{4}|[A-Za-z]{3,9}\s*\d{4})", text)
    total_days = 0
    for s,e in matches:
        start = dateparser.parse(s)
        end = datetime.now() if "present" in e.lower() else dateparser.parse(e)
        if start and end:
            total_days += (end-start).days
    years = total_days/365.25
    return min(1.0, years/5.0), years

# --- Scoring ---
def score_resume(text: str):
    ai = 0.7*cosine_score(text,AI_VEC) + 0.3*keyword_score(text,AI_KW)
    llm = 0.8*cosine_score(text,LLM_VEC) + 0.2*keyword_score(text,LLM_KW)
    py = 0.6*cosine_score(text,PY_VEC)  + 0.4*keyword_score(text,PY_KW)
    exp_norm, yrs = extract_experience(text)

    overall = 100*(WEIGHTS["ai"]*ai + WEIGHTS["llm"]*llm + WEIGHTS["python"]*py + WEIGHTS["exp"]*exp_norm)
    return {
        "ai_score": round(ai,3),
        "llm_score": round(llm,3),
        "python_score": round(py,3),
        "exp_score": round(exp_norm,3),
        "years_experience": round(yrs,2),
        "overall_percentage": round(overall,2),
    }
