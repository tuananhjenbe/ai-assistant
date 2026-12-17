
from pathlib import Path
import hashlib
import json
import os

import tiktoken
from dotenv import load_dotenv
from openai import OpenAI
import time

BASE_DIR = Path(__file__).resolve().parent
ARTICLES_DIR = BASE_DIR / "data" / "articles"
CHUNKS_DIR = BASE_DIR / "data" / "chunks"
MANIFEST_FILE = BASE_DIR / "data" / "article_manifest.json"
VECTOR_STORE_ID_FILE = BASE_DIR / "data" / "vector_store_id.txt"

CHUNK_SIZE = 650
ENCODING_NAME = "cl100k_base"


def calculate_hash(content):
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def load_manifest():
    if not MANIFEST_FILE.exists():
        return {}

    return json.loads(MANIFEST_FILE.read_text(encoding="utf-8"))


def save_manifest(manifest):
    MANIFEST_FILE.parent.mkdir(parents=True, exist_ok=True)

    temp_file = MANIFEST_FILE.with_suffix(".tmp")
    temp_file.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )
    temp_file.replace(MANIFEST_FILE)


def split_into_chunks(text, encoding):
    tokens = encoding.encode(text)
    chunks = []

    for start in range(0, len(tokens), CHUNK_SIZE):
        chunk = encoding.decode(
            tokens[start:start + CHUNK_SIZE]
        ).strip()

        if chunk:
            chunks.append(chunk)

    return chunks


def create_chunks(article_path, encoding):
    content = article_path.read_text(encoding="utf-8")
    lines = content.splitlines()

    title = "Unknown Article"
    article_url = ""

    for line in lines:
        if line.startswith("# "):
            title = line[2:].strip()
        elif line.startswith("Article URL:"):
            article_url = line.replace("Article URL:", "", 1).strip()

    chunks = split_into_chunks(content, encoding)
    CHUNKS_DIR.mkdir(parents=True, exist_ok=True)

    chunk_paths = []

    for index, chunk in enumerate(chunks, start=1):
        chunk_content = f"""# {title}

Article URL: {article_url}

---

{chunk}
"""
        chunk_path = CHUNKS_DIR / (
            f"{article_path.stem}_chunk_{index:03d}.md"
        )

        chunk_path.write_text(chunk_content, encoding="utf-8")

        if len(encoding.encode(chunk_content)) > 800:
            raise ValueError(f"Chunk exceeds 800 tokens: {chunk_path.name}")

        chunk_paths.append(chunk_path)

    return chunk_paths


def upload_chunks(client, vector_store_id, chunk_paths):
    uploaded_file_ids = []

    for chunk_path in chunk_paths:
        with chunk_path.open("rb") as file:
            uploaded = client.files.create(
                file=file,
                purpose="assistants"
            )

        uploaded_file_ids.append(uploaded.id)

    if not uploaded_file_ids:
        return []

    batch = client.vector_stores.file_batches.create(
        vector_store_id=vector_store_id,
        file_ids=uploaded_file_ids,
        chunking_strategy={
            "type": "static",
            "static": {
                "max_chunk_size_tokens": 800,
                "chunk_overlap_tokens": 0
            }
        }
    )

    print(f"Upload batch created: {batch.id}")

    # Keep checking until OpenAI finishes processing.
    timeout_seconds = 1800
    start_time = time.monotonic()

    while batch.status not in ("completed", "failed", "cancelled"):
        if time.monotonic() - start_time > timeout_seconds:
            raise TimeoutError(
                f"Upload is still processing. Batch ID: {batch.id}"
            )

        time.sleep(5)

        batch = client.vector_stores.file_batches.retrieve(
            vector_store_id=vector_store_id,
            batch_id=batch.id
        )

        print(
            f"Batch status: {batch.status} | "
            f"Completed: {batch.file_counts.completed} | "
            f"Failed: {batch.file_counts.failed} | "
            f"In progress: {batch.file_counts.in_progress}"
        )

    if batch.status != "completed" or batch.file_counts.failed > 0:
        raise RuntimeError(
            f"Upload failed. Status: {batch.status}, "
            f"Failed: {batch.file_counts.failed}"
        )

    return uploaded_file_ids


def upload_to_vector_store():
    load_dotenv(BASE_DIR / ".env")

    api_key = os.getenv("API_KEY") or os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("API_KEY or OPENAI_API_KEY is required.")

    client = OpenAI(api_key=api_key)
    encoding = tiktoken.get_encoding(ENCODING_NAME)

    markdown_files = sorted(ARTICLES_DIR.glob("*.md"))
    if not markdown_files:
        raise RuntimeError("No Markdown files found.")

    manifest = load_manifest()

    # Create a new store for the first incremental run.
    # The previous store has no manifest mapping its files to articles.
    if not manifest:
        vector_store = client.vector_stores.create(
            name="OptiSigns Knowledge Base"
        )
        vector_store_id = vector_store.id

        VECTOR_STORE_ID_FILE.write_text(
            vector_store_id,
            encoding="utf-8"
        )

        print(f"Initial Vector Store created: {vector_store_id}")
        print("Vector Store ID saved.")
    else:
        if not VECTOR_STORE_ID_FILE.exists():
            raise RuntimeError("vector_store_id.txt is missing.")

        vector_store_id = VECTOR_STORE_ID_FILE.read_text(
            encoding="utf-8"
        ).strip()

        if not vector_store_id:
            raise RuntimeError("Vector Store ID is empty.")

    added = []
    updated = []
    skipped = []

    current_articles = {}

    for article_path in markdown_files:
        content = article_path.read_text(encoding="utf-8")
        article_hash = calculate_hash(content)
        article_key = article_path.name

        current_articles[article_key] = article_hash

        previous = manifest.get(article_key)

        if previous is None:
            added.append(article_path)
        elif previous.get("hash") != article_hash:
            updated.append(article_path)
        else:
            skipped.append(article_path)

    print("\n========== CHANGE DETECTION ==========")
    print(f"Added: {len(added)}")
    print(f"Updated: {len(updated)}")
    print(f"Skipped: {len(skipped)}")

    # On the initial run, all articles are new.
    changed_articles = added + updated

    new_manifest = dict(manifest)
    pending_old_file_ids = []

    for article_path in changed_articles:
        article_key = article_path.name
        previous = manifest.get(article_key, {})

        chunk_paths = create_chunks(article_path, encoding)

        new_file_ids = upload_chunks(
            client,
            vector_store_id,
            chunk_paths
        )

        # Only replace old files after new chunks were embedded.
        pending_old_file_ids.extend(previous.get("file_ids", []))

        new_manifest[article_key] = {
            "hash": current_articles[article_key],
            "file_ids": new_file_ids
        }

        print(
            f"Processed: {article_key} "
            f"({len(new_file_ids)} chunks)"
        )

    # Remove old chunks for updated articles.
    for file_id in pending_old_file_ids:
        client.vector_stores.files.delete(
            vector_store_id=vector_store_id,
            file_id=file_id
        )

    # Keep records for articles that disappeared from the scrape.
    # They are not deleted automatically in this version.
    for article_key, data in manifest.items():
        if article_key not in current_articles:
            new_manifest.setdefault(article_key, data)

    save_manifest(new_manifest)

    VECTOR_STORE_ID_FILE.write_text(
        vector_store_id,
        encoding="utf-8"
    )

    print("\n========== INCREMENTAL UPLOAD SUMMARY ==========")
    print(f"Added: {len(added)}")
    print(f"Updated: {len(updated)}")
    print(f"Skipped: {len(skipped)}")
    print(f"Old chunks removed: {len(pending_old_file_ids)}")
    print(f"Vector Store ID: {vector_store_id}")
    print(f"Manifest saved: {MANIFEST_FILE}")


if __name__ == "__main__":
    upload_to_vector_store()
