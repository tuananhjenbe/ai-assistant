
import requests

API_URL = "https://support.optisigns.com/api/v2/help_center/en-us/articles.json"
MAX_ARTICLES = 30


def get_all_articles():
    all_articles = []
    next_page = API_URL

    while next_page and len(all_articles) < MAX_ARTICLES:
        response = requests.get(next_page, timeout=30)
        response.raise_for_status()

        data = response.json()
        articles = data.get("articles", [])

        remaining = MAX_ARTICLES - len(all_articles)
        all_articles.extend(articles[:remaining])

        print(f"Fetched {len(articles[:remaining])} articles")
        print(f"Total so far: {len(all_articles)}")

        next_page = data.get("next_page")

    print(f"\nFinished! Total articles: {len(all_articles)}")

    return all_articles
