"""Answer questions about the fetched text and save the results to a CSV.

Reads data/latest.json (written by fetch_data.py).
Writes rag_results.csv (read by send_mail.py).
"""
import csv
import html
import json
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

import torch
from sentence_transformers import SentenceTransformer
from transformers import AutoModelForMultimodalLM, AutoProcessor

from decoding import get_decoding
DECODING_ARGS = get_decoding()

DATA_FILE = Path("data/latest.json")
OUTPUT = "rag_results.csv"
IST = timezone(timedelta(hours=5, minutes=30))
QUESTIONS = [
    "What is today's gold price?",
    "How has the 24K gold price changed recently?",
]

# model ID -> extra arguments used only when encoding the question
EMBEDDERS = {
    # "sentence-transformers/all-MiniLM-L6-v2": {},
    # "BAAI/bge-small-en-v1.5": {
    #     "prompt": "Represent this sentence for searching relevant passages: "
    # },
    "Qwen/Qwen3-Embedding-0.6B": {"prompt_name": "query"},
}
LLM_ID = "Qwen/Qwen3.5-2B"

CHUNK_WORDS = 150
OVERLAP = 30
TOP_K = 3


def clean_text(text):
    """Remove common noise before chunking."""
    text = html.unescape(text)
    text = re.sub(r"</?[A-Za-z][^>]*>", " ", text)  # HTML tags
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"https?://\S+", " ", text)  # URLs
    return re.sub(r"\s+", " ", text).strip()


def load_chunks():
    """Read the data file and split each document into overlapping chunks."""
    documents = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    chunks = []
    for source, document in documents.items():
        words = clean_text(document).split()
        for start in range(0, len(words), CHUNK_WORDS - OVERLAP):
            text = " ".join(words[start : start + CHUNK_WORDS])
            chunks.append({"source": source, "text": text})
            if start + CHUNK_WORDS >= len(words):
                break
    if not chunks:
        raise SystemExit("No text found in the data file.")
    return chunks


def retrieve_all(chunks):
    """Return {(embedder, question): [(chunk, score), ...]}."""
    results = {}
    texts = [c["text"] for c in chunks]
    for name, query_args in EMBEDDERS.items():
        print(f"Retrieving with {name}")
        model = SentenceTransformer(name)
        # Unit-length vectors make the dot product equal cosine similarity
        doc_vecs = model.encode(texts, normalize_embeddings=True)
        query_vecs = model.encode(QUESTIONS, normalize_embeddings=True, **query_args)
        for question, row in zip(QUESTIONS, query_vecs @ doc_vecs.T):
            top = row.argsort()[::-1][:TOP_K]
            results[(name, question)] = [(chunks[i], float(row[i])) for i in top]
    return results


def answer(llm, processor, question, hits):
    """Generate one answer from the question and its retrieved chunks."""
    context = "\n\n".join(f"[{c['source']}]\n{c['text']}" for c, _ in hits)
    today = datetime.now(IST).strftime("%d %B %Y")
    system = (
        f"Today's date is {today}. "
        "If the latest price in the context is older than today, give its date. "
        "Answer in plain text using only the context. "
        "If the answer is not there, say you don't know."
    )
    user = f"Context:\n{context}\n\nQuestion: {question}"
    messages = [
        {"role": "system", "content": [{"type": "text", "text": system}]},
        {"role": "user", "content": [{"type": "text", "text": user}]},
    ]
    inputs = processor.apply_chat_template(
        messages,
        add_generation_prompt=True,
        tokenize=True,
        return_dict=True,
        return_tensors="pt",
        enable_thinking=False,
    ).to(llm.device)
    # The decoding method comes from decoding.py (default: greedy)
    with torch.no_grad():
        output = llm.generate(**inputs, max_new_tokens=500, **DECODING_ARGS)
    new_tokens = output[0][inputs["input_ids"].shape[1] :]
    return processor.decode(new_tokens, skip_special_tokens=True).strip()


def main():
    """Chunk, retrieve, generate, then save to CSV."""
    retrieved = retrieve_all(load_chunks())

    device = "cuda" if torch.cuda.is_available() else "cpu"
    processor = AutoProcessor.from_pretrained(LLM_ID)
    llm = AutoModelForMultimodalLM.from_pretrained(LLM_ID, dtype="auto").to(device)

    with open(OUTPUT, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["question", "embedding_model", "answer", "sources", "scores"])
        for question in QUESTIONS:
            for name in EMBEDDERS:
                hits = retrieved[(name, question)]
                writer.writerow(
                    [
                        question,
                        name,
                        answer(llm, processor, question, hits),
                        "; ".join(dict.fromkeys(c["source"] for c, _ in hits)),
                        "; ".join(f"{s:.3f}" for _, s in hits),
                    ]
                )
    print(f"Saved to {OUTPUT}")


if __name__ == "__main__":
    main()