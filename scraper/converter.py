
from bs4 import BeautifulSoup
from markdownify import markdownify


def convert_to_markdown(article):
    title = article.get("title", "Untitled")
    url = article.get("html_url", "")
    html_content = article.get("body", "")

    soup = BeautifulSoup(html_content, "html.parser")

    # Remove unnecessary HTML elements
    for element in soup(["script", "style", "nav", "footer"]):
        element.decompose()

    # Convert HTML to Markdown
    content = markdownify(
        str(soup),
        heading_style="ATX",
        bullets="-"
    )

    markdown_content = f"""# {title}

Article URL: {url}

{content}
"""

    return markdown_content
