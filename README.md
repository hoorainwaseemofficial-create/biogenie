# BioGenie — Full Setup (Phases 1-4 complete)

## What this is
A research assistant for biology: search PubMed, UniProt, and PDB for a protein/gene, save the results as searchable "memory" in Pinecone, then ask questions about it — answered by Gemini using only your saved data (not guesses).

## 1. Install Python (if you haven't already)
Check first:
```bash
python --version
```
If that errors, download Python from https://www.python.org/downloads/ (latest 3.x). On Windows, check **"Add Python to PATH"** during install.

## 2. Install the dependencies
Open a terminal in the `biogenie` folder:
```bash
pip install -r requirements.txt
```

## 3. Add your email to pubmed.py
Open `services/pubmed.py` and change this line to your real email (not a secret, just a courtesy NCBI asks for):
```python
Entrez.email = "your.email@example.com"
```

## 4. Set up your API keys
1. Copy `.env.example` to a new file named exactly `.env` (same folder)
2. Open `.env` and paste in your real keys:
   ```
   PINECONE_API_KEY=your-real-pinecone-key
   GEMINI_API_KEY=your-real-gemini-key
   ```
3. Save. **Never** share this `.env` file or commit it to GitHub — `.gitignore` already excludes it, so `git add .` will skip it automatically.

## 5. Run the app
```bash
streamlit run app.py
```
Opens automatically in your browser (usually `http://localhost:8501`).

## 6. Try the full flow
1. Search a protein, e.g. `BRCA1` → see results in the 3 tabs
2. Click **"💾 Save to memory"** → stores everything in Pinecone (takes a few seconds)
3. Type a question, e.g. *"What does this protein do?"* → click **Ask**
4. Get a real answer with a **Sources used** section showing exactly which papers/entries it came from

## What's included (Phases 1-4, full core pipeline)
- ✅ Streamlit UI
- ✅ FASTA upload (shows raw contents)
- ✅ PDF upload (receipt confirmed — text extraction is a future improvement)
- ✅ Live PubMed, UniProt, PDB search
- ✅ Save results to Pinecone as embeddings (the "memory")
- ✅ Ask questions, answered by Gemini using only your saved data
- ✅ Citations showing exactly which source backed each answer

## What's NOT built yet (future improvements)
- Extracting text from uploaded PDFs into memory
- Mutation / docking research suggestions (Phase 5 in the original roadmap)
- Deploying online (Phase 6)

## Folder structure
```
biogenie/
├── app.py                 ← the Streamlit app (run this)
├── config.py               ← loads your API keys safely
├── requirements.txt
├── .env.example             ← copy this to .env and fill in your keys
├── .env                     ← YOUR real keys (never commit this)
├── .gitignore               ← already excludes .env
├── README.md
└── services/
    ├── __init__.py
    ├── pubmed.py             ← PubMed search
    ├── uniprot.py            ← UniProt search
    ├── pdb.py                ← PDB search
    ├── vectorstore.py        ← embeddings + Pinecone storage/search
    └── qa.py                 ← Gemini question answering
```

## Troubleshooting
- **"Missing API key(s)" error on startup** — you haven't created `.env` yet, or a key is empty/misspelled inside it. Re-check step 4.
- **Pinecone save fails** — double check your Pinecone key is correct and your account is active; the app auto-creates the index on first save, which can take 15-30 seconds the very first time.
- **Gemini answer fails** — check your Gemini key is correct and the project it's tied to has no billing issues.
- **"No results in a tab"** — try a well-known gene like `TP53` or `insulin` first.
- **Answer says "not enough information"** — this means your question is about something not covered by what you saved; try searching + saving more specific data first.
