# Daily RAG

A scheduled pipeline that collects text from web pages, answers a set of questions about it with open models, and emails the results. It runs on GitHub Actions using CPU only.

## How it works

```mermaid
flowchart LR
    A[fetch_data.py] --> B[data/latest.json]
    B --> C[rag_compare.py]
    C --> D[rag_results.csv]
    D --> E[send_mail.py]
    E --> F[Email]
    E --> G[cleanup.py]
```

1. **Fetch:** `trafilatura` extracts the main text from each URL.
2. **Chunk:** the text is split into overlapping pieces of 150 words.
3. **Retrieve:** an embedding model finds the 3 most relevant chunks for each question.
4. **Answer:** a small language model answers using those chunks.
5. **Email:** the questions, answers and sources are sent as a formatted email.
6. **Clean up:** after the email is sent, the generated data files are deleted and the deletion is committed. Earlier versions remain in the Git history.

## Models

| Role | Model | License |
|---|---|---|
| Embedding | `sentence-transformers/all-MiniLM-L6-v2` | Apache 2.0 |
| Embedding | `BAAI/bge-small-en-v1.5` | MIT |
| Embedding | `Qwen/Qwen3-Embedding-0.6B` | Apache 2.0 |
| Answering | `Qwen/Qwen3.5-2B` | Apache 2.0 |

## Project structure

```text
.github/workflows/rag.yml   schedule and job steps
fetch_data.py               data collection
rag_compare.py              retrieval and answering
send_mail.py                email delivery
requirements.txt            Python libraries
cleanup.py                  removes generated data files
```

## Setup

1. Fork the repository.
2. Edit `URLS` in `fetch_data.py` and `QUESTIONS` in `rag_compare.py`.
3. Under **Settings → Secrets and variables → Actions**, add:

| Secret | Value |
|---|---|
| `SMTP_USER` | Gmail address that sends the mail |
| `SMTP_PASSWORD` | Gmail app password |
| `MAIL_TO` | recipient address |

4. Open the **Actions** tab, enable workflows and run **Daily RAG** once.

The schedule is set in `rag.yml`. Times are in UTC, and scheduled runs can start late.

## Limitations

- Small models can give wrong answers, especially for numbers and calculations. Verify important figures against the source.
- Only the latest fetched text is used, so it can't compare with earlier days unless the pages state the change.
- Pages that need JavaScript or a login may not be extracted.
