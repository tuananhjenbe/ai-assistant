
from pathlib import Path
import os

from dotenv import load_dotenv
from openai import OpenAI

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

vector_store_id = (
    BASE_DIR / "vector_store_id.txt"
).read_text(encoding="utf-8").strip()

SYSTEM_PROMPT = """You are OptiBot, the customer-support bot for OptiSigns.com.

• Tone: helpful, factual, concise.
• Only answer using the uploaded docs.
• Max 5 bullet points; else link to the doc.
• Cite up to 3 "Article URL:" lines per reply.
"""


def main():
    question = "How do I add a YouTube video?"

    response = client.responses.create(
        model="gpt-4.1-mini",
        instructions=SYSTEM_PROMPT,
        input=question,
        tools=[
            {
                "type": "file_search",
                "vector_store_ids": [vector_store_id],
                "max_num_results": 10,
            }
        ],
        include=["file_search_call.results"],
    )

    print("\n========== OPTIBOT RESPONSE ==========\n")
    print(response.output_text)

    print("\n========== FILE SEARCH RESULTS ==========")

    for item in response.output:
        if item.type == "file_search_call":
            print("Status:", item.status)

            # for result in item.results:
            #     print("\n========== RETRIEVED RESULT ==========")
            #     print(result.model_dump_json(indent=2))

    print("\n========== CITATIONS ==========")

    citation_count = 0

    for item in response.output:
        if item.type == "message":
            for content in item.content:
                if content.type == "output_text":
                    for annotation in content.annotations:
                        print(annotation.model_dump())
                        citation_count += 1

    if citation_count == 0:
        print("No citations returned.")


if __name__ == "__main__":
    main()
