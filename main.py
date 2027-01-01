from dotenv import load_dotenv

from core.extractor import (
    extract_action_items,
    extract_key_decisions,
    extract_questions,
)
from core.rag_engine import ask_question, build_rag_chain
from core.summarize import generate_title, summarize
from core.transcriber import transcribe_all
from utils.audio_processor import process_input

load_dotenv()

def run_pipeline(source :str)-> dict:
    chunks = process_input(source)
    transcript = transcribe_all(chunks) 
    summary = summarize(transcript)
    title = generate_title(transcript)
    action_items = extract_action_items(transcript)
    key_decisions = extract_key_decisions(transcript)
    open_questions = extract_questions(transcript)
    rag_chain = build_rag_chain(transcript)

    return {
        "transcript": transcript,
        "summary": summary,
        "title": title,
        "action_items": action_items,
        "key_decisions": key_decisions,
        "open_questions": open_questions,
        "rag_chain": rag_chain
    }

if __name__ == "__main__":
    # CLI entry point
        source = input("Enter YouTube URL or local file path: ").strip()
        language = input("Language (english/hinglish): ").strip() or "english"

        result = run_pipeline(source)

        print("\n" + "=" * 60)
        print(f"📌 Title: {result['title']}")
        print(f"\n📄 Summary:\n{result['summary']}")
        print(f"\n✅ Action Items:\n{result['action_items']}")
        print(f"\n🔑 Key Decisions:\n{result['key_decisions']}")
        print(f"\n❓ Open Questions:\n{result['open_questions']}")
        print("=" * 60)

    # Phase 2 - Chat with your meeting via RAG
        print("\n💬 Chat with your meeting (type 'exit' to quit)")
        rag_chain = result["rag_chain"]

    # Phase 2 – Chat with your meeting via RAG
print("\n💬 Chat with your meeting (type 'exit' to quit)\n")

rag_chain = result["rag_chain"]

while True:
    question = input("You: ").strip()

    if question.lower() in ["exit", "quit", "q"]:
        print("👋 Goodbye!")
        break

    if not question:
        continue

    answer = ask_question(rag_chain, question)
    print(f"\n🤖 Assistant: {answer}\n")