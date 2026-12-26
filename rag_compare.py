







# Webpages to String :---------------------------------------

from trafilatura import fetch_url, extract

URLS = [
"https://goldpriceindia.com/",
"https://goldpriceindia.com/gold-price-2026.php",
"https://goldpriceindia.com/gold-price-bhubaneshwar.php",
]
doc_dict = {}

for url in URLS:
    downloaded = fetch_url(url)
    doc_dict[url] = extract(downloaded)
    print(len(doc_dict[url]))

# Setting up embedding :---------------------------------------

import torch
from sentence_transformers import SentenceTransformer
from transformers import AutoModelForCausalLM, AutoTokenizer

DOCUMENTS = {
}

# Load up documents :
for idx, url in enumerate(doc_dict):
  DOCUMENTS[f'doc{idx}'] = doc_dict[url]

QUESTIONS = [
    "what's the price of gold today and how different is it from yesterday, last week, current month, last 3 months, last 6 months, last 12 months",
    "what's the behaviour of gold price in last 1 month, 3 months, 6 months, 1 year, 3 years"
]

# model ID -> extra arguments used only when encoding the question
EMBEDDERS = {
    # "sentence-transformers/all-MiniLM-L6-v2": {},
    # "BAAI/bge-small-en-v1.5": {
    #     "prompt": "Represent this sentence for searching relevant passages: "
    # },
    "Qwen/Qwen3-Embedding-0.6B": {"prompt_name": "query"},
}

# The same LLM writes every answer, so only retrieval differs between runs
LLM_ID = "Qwen/Qwen2.5-1.5B-Instruct"

CHUNK_WORDS = 150  # short enough for MiniLM's input limit on typical English
OVERLAP = 30
TOP_K = 3

def load_chunks():
    """Split every document into overlapping word chunks.

    Returns a list of {"source": name, "text": chunk} dictionaries.
    """
    chunks = []
    for source, document in DOCUMENTS.items():
        # Step forward by less than a chunk, so neighbouring chunks overlap
        words = document.split()
        for start in range(0, len(words), CHUNK_WORDS - OVERLAP):
            text = " ".join(words[start : start + CHUNK_WORDS])
            chunks.append({"source": source, "text": text})
            if start + CHUNK_WORDS >= len(words):
                break
    if not chunks:
        raise SystemExit("No text found. Add your strings to DOCUMENTS.")
    return chunks


def retrieve_all(chunks):
    """Find the TOP_K most relevant chunks for each question, per embedder.

    Returns {(embedder, question): [(chunk, score), ...]}.
    """
    results = {}
    texts = [c["text"] for c in chunks]
    for name, query_args in EMBEDDERS.items():
        print(f"Retrieving with {name}")
        model = SentenceTransformer(name)
        # Unit-length vectors make the dot product equal cosine similarity
        doc_vecs = model.encode(texts, normalize_embeddings=True)
        query_vecs = model.encode(QUESTIONS, normalize_embeddings=True, **query_args)
        # Keep the highest-scoring chunks for each question
        for question, row in zip(QUESTIONS, query_vecs @ doc_vecs.T):
            top = row.argsort()[::-1][:TOP_K]
            results[(name, question)] = [(chunks[i], float(row[i])) for i in top]
    return results


def answer(llm, tokenizer, question, hits):
    """Generate one answer from the question and its retrieved chunks."""
    # Label each chunk with its source so the model sees where it came from
    context = "\n\n".join(f"[{c['source']}]\n{c['text']}" for c, _ in hits)
    messages = [
        {
            "role": "system",
            "content": "Answer using only the context. If the answer is not "
            "there, say you don't know.",
        },
        {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"},
    ]
    # Format the messages the way this chat model expects
    inputs = tokenizer.apply_chat_template(
        messages, add_generation_prompt=True, return_tensors="pt", return_dict=True
    ).to(llm.device)
    # Greedy decoding (no sampling) keeps runs consistent for comparison
    with torch.no_grad():
        output = llm.generate(**inputs, max_new_tokens=300, do_sample=False)
    # Drop the prompt tokens and decode only the newly generated answer
    new_tokens = output[0][inputs["input_ids"].shape[1] :]
    return tokenizer.decode(new_tokens, skip_special_tokens=True).strip()


# Main func Execution :---------------------------------------

import csv

OUTPUT = "rag_results.csv"

def main():
  """Run the pipeline: chunk, retrieve, generate, then save to CSV."""
  chunks = load_chunks()
  retrieved = retrieve_all(chunks)

  # Load the answering model once, on a GPU if one is available
  device = "cuda" if torch.cuda.is_available() else "cpu"
  tokenizer = AutoTokenizer.from_pretrained(LLM_ID)
  llm = AutoModelForCausalLM.from_pretrained(LLM_ID, dtype="auto").to(device)

  # utf-8-sig helps Excel display non-English characters correctly
  with open(OUTPUT, "w", newline="", encoding="utf-8-sig") as f:
      writer = csv.writer(f)
      writer.writerow(["question", "embedding_model", "answer", "sources", "scores"])
      for question in QUESTIONS:
          for name in EMBEDDERS:
              hits = retrieved[(name, question)]
              reply = answer(llm, tokenizer, question, hits)
              writer.writerow(
                  [
                      question,
                      name,
                      reply,
                      "; ".join(c["source"] for c, _ in hits),
                      "; ".join(f"{s:.3f}" for _, s in hits),
                  ]
              )
              # print(f"\nQ: {question}\n[{name}]\n{reply}")

  print(f"\nSaved to {OUTPUT}")

if __name__ == "__main__":
  main()