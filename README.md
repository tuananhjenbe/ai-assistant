
## Running with Docker

Run the scraper and vector-store upload from the repository root:

```powershell
docker compose run --build --rm assistant
```

Docker Compose mounts `data/` and `vector_store_id.txt` from the host, so the
article manifest and Vector Store ID survive when the container is removed.
The first run with these mounts uploads all articles and writes the manifest;
subsequent runs skip unchanged articles.

## Chunking Strategy

The scraper collects 30 OptiSigns support articles and converts them into clean Markdown files.

For vector store ingestion, each article is split locally into chunks of approximately 650 tokens using `tiktoken` (`cl100k_base` encoding).

- Chunk size: 650 tokens.
- Chunk overlap: 0 tokens.
- Each chunk is saved as a separate Markdown file.
- OpenAI uses static chunking with a maximum of 800 tokens and 0 overlap. Since each uploaded file is already below this limit, each file represents one embedded chunk.

This approach gives us explicit control over chunk creation and allows us to log the number of chunks submitted and successfully embedded.

### Embedding Log

Latest successful run:

| Metric | Result |
|---|---:|
| Source articles | 30 |
| Chunks created | 150 |
| Chunk files submitted | 150 |
| Chunks embedded successfully | 150 |
| Failed chunks | 0 |
| Batch status | completed |
