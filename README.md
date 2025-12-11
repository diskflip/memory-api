# Memory API

API that extracts important details from text, stores them as vector embeddings, and retrieves them with semantic search.

## Use Cases

- Add long-term memory to any chatbot
- Query memories with natural language

## Quick Start
```bash
git clone https://github.com/diskflip/memory-api.git
cd memory-api
python -m venv venv
source venv/bin/activate
pip install requests
python demo.py
```

## Installation
```bash
git clone https://github.com/diskflip/memory-api.git
cd memory-api
python3 -m venv venv
```

Activate virtual environment:
- macOS/Linux: `source venv/bin/activate`
- Windows: `venv\Scripts\activate`
```bash
pip install -r requirements.txt
```

## Configuration

Rename `.env.example` to `.env` and add your keys.

## Run
```bash
fastapi dev app/main.py
```

API docs: https://jwi5433-memory-api.hf.space/docs

## Using Other Providers

This setup uses Gemini for embeddings and Supabase for vector storage, but you can swap them:

**Embeddings**: Replace `create_embedding()` in `app/main.py` with any embedding API. Match the dimensionality in your database (default 1536).

**Database**: Replace the Supabase calls with any vector database.
