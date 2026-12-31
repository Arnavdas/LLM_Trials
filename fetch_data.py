# Daily RAG

A pipeline that collects text from web pages, answers questions about it with open models and emails the results. It runs on GitHub Actions using CPU only, every Saturday and Sunday or on demand.

## How it works

```mermaid
flowchart LR
    A[fetch_data.py] --> B[data/latest.json]
    B --> C[rag_compare.py]
    G[decoding.py] --> C
    C --> D[rag_results.csv]
    D --> E[send_mail.py]
    E --> F[cleanup.py]
```

1. **Fetch:** `trafilatura` extracts the main text from each URL. The data file is committed to the repository.
2. **Chunk:** the text is cleaned and split into overlapping pieces of 150 words.
3. **Retrieve:** the embedding model finds the 3 most relevant chunks for each question.
4. **Answer:** the language model writes an answer from those chunks, and is told today's date (IST).
5. **Email:** questions, answers and sources are sent as a formatted email.
6. **Clean up:** generated data files are deleted and the deletion is committed. Earlier versions remain in the Git history.

## Models

| Role | Model | License |
|---|---|---|
| Embedding | `Qwen/Qwen3-Embedding-0.6B` | Apache 2.0 |
| Answering | `Qwen/Qwen3.5-2B` | Apache 2.0 |

To compare embedding models, uncomment `all-MiniLM-L6-v2` or `bge-small-en-v1.5` in `EMBEDDERS` in `rag_compare.py`.

## Project structure

```text
.github/workflows/rag.yml   schedule and job steps
fetch_data.py               data collection
rag_compare.py              retrieval and answering
decoding.py                 selectable decoding methods
send_mail.py                email delivery
cleanup.py                  removes generated data files
requirements.txt            Python libraries
```

## Setup

1. Fork the repository.
2. Edit `URLS` in `fetch_data.py` and `QUESTIONS` in `rag_compare.py`. A `{year}` in a URL is filled in automatically.
3. Under **Settings → Secrets and variables → Actions**, add:

| Secret | Value |
|---|---|
| `SMTP_USER` | Gmail address that sends the mail |
| `SMTP_PASSWORD` | Gmail app password |
| `MAIL_TO` | recipients of scheduled runs, comma-separated |
| `MAIL_TO_TEST` | first test address |
| `MAIL_TO_TEST_2` | second test address |

4. Open the **Actions** tab and enable workflows.

## Running

**Scheduled:** Saturdays and Sundays at 02:17 UTC (7:47 AM IST), using greedy decoding and `MAIL_TO`. Scheduled runs can start late.

**Manual:** **Actions → Daily RAG → Run workflow**, then choose:

- **Decoding method:** `greedy`, `sampling`, `top_p`, `top_k` or `beam`
- **Test email address:** `test_1` or `test_2`

**Local:** this writes `rag_results.csv` without sending mail.

```bash
pip install -r requirements.txt
python fetch_data.py
python rag_compare.py --decoding top_p
```

## Limitations

- Small models can give wrong answers, especially with numbers. Verify important facts against the source.
- Only the latest fetched text is used.
- Pages that need JavaScript or a login may not be extracted.