
from pathlib import Path
import re
import shutil
import os

from scraper.zendesk import get_all_articles
from scraper.converter import convert_to_markdown
from upload_to_vector_store import upload_to_vector_store


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = DATA_DIR / "articles"

SEED_DIR = BASE_DIR / "seed"
MANIFEST_FILE = DATA_DIR / "article_manifest.json"
VECTOR_STORE_ID_FILE = DATA_DIR / "vector_store_id.txt"


def initialize_persistent_data():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    manifest_exists = MANIFEST_FILE.exists()
    vector_store_exists = VECTOR_STORE_ID_FILE.exists()

    # Persistent data already exists: preserve it.
    if manifest_exists and vector_store_exists:
        print("Persistent data already initialized.")
        return

    # Only one file exists: stop to avoid inconsistent state.
    if manifest_exists or vector_store_exists:
        raise RuntimeError(
            "Incomplete persistent data. "
            "Check article_manifest.json and vector_store_id.txt."
        )

    # Only initialize from seed when explicitly enabled.
    use_seed = os.getenv("INITIALIZE_FROM_SEED", "false").lower() == "true"

    if not use_seed:
        print("No persistent data found. A new Vector Store will be created.")
        return

    seed_manifest = SEED_DIR / "article_manifest.json"
    seed_vector_store_id = SEED_DIR / "vector_store_id.txt"

    if not seed_manifest.exists() or not seed_vector_store_id.exists():
        raise FileNotFoundError("Seed files are missing.")

    shutil.copy2(seed_manifest, MANIFEST_FILE)
    shutil.copy2(seed_vector_store_id, VECTOR_STORE_ID_FILE)

    print("Initial persistent data copied from seed/.")


def create_filename(title, article_id):
    slug = re.sub(r"[^\w\s-]", "", title.lower())
    slug = re.sub(r"[\s]+", "-", slug).strip("-")
    return f"{article_id}-{slug}.md"


def main():
    initialize_persistent_data()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    articles = get_all_articles()
    saved_count = 0

    for article in articles:
        markdown_content = convert_to_markdown(article)

        filename = create_filename(
            article.get("title", "untitled"),
            article.get("id")
        )

        file_path = OUTPUT_DIR / filename
        file_path.write_text(markdown_content, encoding="utf-8")
        saved_count += 1

        print(f"Saved: {filename}")

    print("\n========== STARTING VECTOR STORE UPLOAD ==========")
    upload_to_vector_store()

    print("\n========== SUMMARY ==========")
    print(f"Total articles fetched: {len(articles)}")
    print(f"Total Markdown files saved: {saved_count}")
    print(f"Output directory: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
