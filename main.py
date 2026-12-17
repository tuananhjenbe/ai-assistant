
from pathlib import Path
import re

from scraper.zendesk import get_all_articles
from scraper.converter import convert_to_markdown
from upload_to_vector_store import upload_to_vector_store


OUTPUT_DIR = Path("data/articles")


def create_filename(title, article_id):
    slug = re.sub(r"[^\w\s-]", "", title.lower())
    slug = re.sub(r"[\s]+", "-", slug).strip("-")

    return f"{article_id}-{slug}.md"


def main():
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

        file_path.write_text(
            markdown_content,
            encoding="utf-8"
        )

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
