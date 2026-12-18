## Prerequisites

- Python 3.12+
- Docker Desktop
- OpenAI API key with access to Vector Stores
- Git

## Setup

Clone the repository:

```bash
git clone https://github.com/tuananhjenbe/ai-assistant.git
cd ai-assistant
```

Create a `.env` file from the sample:

```bash
cp .env.sample .env
```

Add your OpenAI API key to `.env`:

```env
API_KEY=your_openai_api_key
```

Do not commit `.env` or expose your API key.

## Running with Docker

Run the scraper and vector-store upload from the repository root:

```powershell
docker compose run --build --rm assistant
```

Docker Compose mounts the local `data/` directory to `/app/data`, allowing the article manifest, Vector Store ID, and downloaded articles to persist when the container is removed.

The application uses SHA-256 hashes to detect new or updated articles. Unchanged articles are skipped, while new or updated content is chunked and uploaded to the existing Vector Store.

## Chunking Strategy

The scraper collects 30 OptiSigns support articles and converts them into clean Markdown files.

For vector store ingestion, each article is split locally into chunks of approximately 650 tokens using `tiktoken` (`cl100k_base` encoding).

- Chunk size: 650 tokens.
- Chunk overlap: 0 tokens.
- Each chunk is saved as a separate Markdown file.
- OpenAI uses static chunking with a maximum of 800 tokens and 0 overlap. Since each uploaded file is below this limit, each file represents one embedded chunk.

This approach provides explicit control over chunk creation and allows the application to log the number of chunks submitted and successfully embedded.

### Embedding Log

Latest successful initial upload:

| Metric | Result |
|---|---:|
| Source articles | 30 |
| Chunks created | 150 |
| Chunk files submitted | 150 |
| Chunks embedded successfully | 150 |
| Failed chunks | 0 |
| Batch status | completed |

### Incremental Update Log

Latest successful Railway run:

| Metric | Result |
|---|---:|
| Articles fetched | 30 |
| Added | 0 |
| Updated | 0 |
| Skipped | 30 |
| Old chunks removed | 0 |
| Cron Job status | EXITED |
## Screenshots

### YouTube Query (No Relevant Documentation)

![YouTube Query](screenshots/optibot-youtube.png)

### Microsoft Teams Rooms Query

![Microsoft Teams Rooms Response](screenshots/opti_team1.png)

![Microsoft Teams Rooms Response - Continued](screenshots/opti_team3.png)

![Microsoft Teams Rooms Response - Continued](screenshots/opti_team2.png)

## Daily Job Logs

The scraper runs daily at 02:00 UTC using Railway Cron.

- Schedule: `0 2 * * *`
- Platform: Railway
- [View Railway Job Logs](https://railway.com/project/822542ab-52a0-4199-aaf4-4dd914ebfb56/service/03b5fb8e-4b19-4a14-b667-58ba6e734429?environmentId=1d214dd9-1458-49a5-87ed-d238d1bde50d&id=af68821a-2804-4c9f-a8e1-447933d69482)