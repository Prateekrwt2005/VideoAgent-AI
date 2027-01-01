# VideoAgent AI

**A video intelligence workspace for turning recordings into searchable knowledge.**

VideoAgent AI is a local-first application that transforms video and audio into transcripts, structured insights, and retrieval-augmented conversations. It combines local speech recognition and embeddings with a hosted language model, served through a responsive browser dashboard.

## Features

- **Video import** — analyze supported YouTube links or upload audio and video files.
- **Speech recognition** — transcribe locally with OpenAI Whisper, with optional translation to English in the web interface.
- **AI insights** — generate a title, map-reduce summary, action items, key decisions, and open questions.
- **Transcript-grounded Q&A** — retrieve relevant passages from ChromaDB and answer questions with Groq.
- **Interactive dashboard** — track processing stages, browse insights, read transcripts, and chat with a recording.
- **Export notes** — copy individual sections or export an analysis as Markdown.
- **Isolated web analyses** — each analysis uses an independent vector collection to prevent cross-video retrieval.

## Architecture

```mermaid
flowchart TD
    A[YouTube URL or local media] --> B[yt-dlp and FFmpeg]
    B --> C[Audio processing and chunking]
    C --> D[Whisper speech recognition]
    D --> E[Transcript]
    E --> F[LangChain and Groq]
    F --> G[Title, summary and insights]
    E --> H[Text splitting]
    H --> I[MiniLM embeddings]
    I --> J[Chroma vector store]
    K[User question] --> L[Similarity retriever]
    J --> L
    L --> M[Context-grounded Groq response]
    G --> N[FastAPI web dashboard]
    M --> N
```

## Technology stack

| Layer | Tools |
| --- | --- |
| Frontend | HTML, CSS, JavaScript |
| Backend | Python, FastAPI, Uvicorn |
| Audio processing | yt-dlp, FFmpeg, Pydub |
| Speech recognition | OpenAI Whisper (small by default) |
| LLM | Groq, `openai/gpt-oss-20b` |
| AI orchestration | LangChain Expression Language (LCEL) |
| Local embeddings | Hugging Face, `all-MiniLM-L6-v2` |
| Vector database | ChromaDB |

## Getting started

### Prerequisites

- Python 3.12 (tested development environment)
- [uv](https://docs.astral.sh/uv/)
- [FFmpeg](https://ffmpeg.org/download.html) available on PATH
- A [Groq API key](https://console.groq.com/keys)
- Internet access to download models and call the Groq API
- [Deno](https://deno.com/) recommended for YouTube JavaScript extraction

On Windows, FFmpeg and Deno can be installed using Winget:

```powershell
winget install --id Gyan.FFmpeg -e
winget install --id DenoLand.Deno -e
```

Restart your terminal and verify with `ffmpeg -version` and `deno --version`.

### Installation

```bash
git clone https://github.com/Prateekrwt2005/VideoAgent-AI.git
cd VideoAgent-AI
uv venv --python 3.12
```

Install the packages used by the current implementation:

```bash
uv pip install "yt-dlp[default]" openai-whisper torch pydub python-dotenv
uv pip install langchain-core langchain-groq langchain-text-splitters langchain-chroma chromadb langchain-huggingface sentence-transformers
uv pip install fastapi uvicorn python-multipart
```

The original `requirements.txt` contains legacy dependencies from the earlier Mistral/Streamlit implementation; the commands above reflect the current Groq/FastAPI code.

### Configuration

Create a `.env` file in the repository root:

```dotenv
GROQ_API_KEY=your_groq_api_key
WHISPER_MODEL=small
```

Keep API keys private and never commit your `.env` file. An optional `HF_TOKEN` can be configured for authenticated model downloads.

### Run the web application

```bash
uv run uvicorn web_app:app --host 127.0.0.1 --port 8000
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000).

1. Select a YouTube link or upload a recording you have permission to process.
2. Choose original-language transcription or English translation.
3. Start the analysis and wait for the dashboard to display results.
4. Ask questions and export your notes.

The first run downloads Whisper and the embedding model. Later runs reuse cached model weights.

### Run the CLI

```bash
uv run python main.py
```

The command-line prototype also supports video analysis and transcript Q&A. For per-video collection isolation and language selection, use the web interface.

## Project structure

```text
VideoAgent-AI/
├── core/
│   ├── transcriber.py       # Whisper speech recognition
│   ├── summarize.py         # Map-reduce summaries and titles
│   ├── extractor.py         # Structured meeting insights
│   ├── vector_store.py      # Embeddings and Chroma integration
│   └── rag_engine.py        # Retrieval and question answering
├── utils/
│   └── audio_processor.py   # Download, conversion and chunking
├── web/
│   ├── index.html           # Dashboard layout
│   ├── style.css            # Responsive interface
│   └── app.js               # API requests and UI state
├── main.py                  # CLI prototype
├── web_app.py               # FastAPI server
├── requirements.txt
└── .gitignore
```

## API overview

| Method | Endpoint | Purpose |
| --- | --- | --- |
| POST | `/api/jobs` | Submit a video URL or upload |
| GET | `/api/jobs` | List analyses in the current session |
| GET | `/api/jobs/{job_id}` | Get status and analysis results |
| POST | `/api/jobs/{job_id}/chat` | Ask a transcript-grounded question |

Interactive API documentation is available at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

## Current limitations

- Whisper transcription can be slow on CPU; progress indicates workflow stages, not exact transcription completion.
- Web analysis history is stored in memory and is lost when the server restarts.
- The CLI uses a shared persistent vector collection; the web dashboard isolates each analysis.
- Groq API limits and YouTube availability can affect processing.
- Transcripts and retrieved context are sent to Groq for LLM inference; the application is not fully offline.
- AI-generated notes may be incomplete or inaccurate. Verify important details against the original recording.
- Intended as a localhost development application, not a production multi-user deployment.

## Roadmap

- [ ] Accelerated transcription using Faster-Whisper and INT8 inference
- [ ] Real-time transcription progress and cancellation
- [ ] Transcript caching and persistent analysis history
- [ ] Timestamp-linked answers and source citations
- [ ] Automated integration tests
- [ ] Production-ready deployment and authentication

## Author

**Prateek Rawat** — [GitHub](https://github.com/Prateekrwt2005)
