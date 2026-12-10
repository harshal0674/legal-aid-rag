# LegalAid RAG

A legal information assistant for tenants in India, starting with one problem:
getting a security deposit back. It answers only from official legal text and
cites the exact Act and section for every claim.

Status: step one (ingestion of official Acts, section based chunking, ChromaDB
storage, command line Q&A with citations) plus citation checking.

## Setup

1. Python 3.11 or newer.
2. Create a virtual environment and install packages:

   ```
   python -m venv .venv
   source .venv/bin/activate        # on Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. Add your Gemini API key. Get one at https://aistudio.google.com/apikey, then:

   ```
   cp .env.example .env             # on Windows: copy .env.example .env
   ```

   Open `.env` and replace `your-key-here` with your key. The `.env` file is in
   `.gitignore`, so it never gets committed. The code reads it with python-dotenv.

## Use

```
python -m app.cli fetch      # download the official PDFs into data/raw
python -m app.cli ingest     # split into sections, embed, store in data/chroma
python -m app.cli ask "My landlord in Jaipur is not returning my security deposit. What does the law say?"
```

## Tests

```
python -m pytest
```

Tests use a made up Act and an offline embedder, so they need no key and no network.

## Sources (official only)

Listed in `data/sources.json`:

1. Rajasthan Rent Control Act, 2001 (India Code)
2. Transfer of Property Act, 1882 (India Code), for the general law on leases.

The Model Tenancy Act, 2021 was dropped for now because its official MoHUA link
returns 404. It is a model law that applies in a state only if that state adopts it.

## Design choices

1. **One chunk per legal section.** Answers must cite "Section 11", so the unit we
   store is the section, not a fixed number of characters.
2. **The code writes the citation, not the model.** The model only writes [1], [2];
   our code maps each number to the Act, section and URL. This stops the model from
   typing a section number that does not exist.
3. **Provider behind an interface.** `app/providers.py` has `Embedder` and `LLM`
   protocols. Gemini is the default; swapping means adding one class.
4. **ChromaDB with our own embeddings.** Runs in process, stores to a local folder,
   no server needed.
5. **Citation check before showing an answer.** `app/verify.py` blocks an answer
   that has no citations, cites a source number that was not retrieved, or mentions
   a section number that does not appear in the retrieved passages. It is plain
   Python, so the evaluation step can reuse it to count bad citations.
6. **Safe fallback.** If nothing relevant is found, or the model says the sources
   do not cover it, the reply says so and points to a lawyer or the DLSA.

## TODO

1. Check the section regex against each real PDF after `fetch` and fix any Act whose
   layout differs (the regex was written from the standard India Code format).
2. Add the Model Tenancy Act, 2021 back once MoHUA restores an official link.
3. Find which sections of the Rajasthan Rent Control Act, 2001 deal with deposits or
   advance rent. Not yet confirmed from the text.
