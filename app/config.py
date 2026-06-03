"""App config. Reads from env / .env, falls back to placeholders.

Don't commit real secrets here; pull them from Key Vault in prod.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Nuvraxis RAG API"

    # Azure Document Intelligence
    azure_doc_endpoint: str = "https://<your-di>.cognitiveservices.azure.com/"
    azure_doc_key: str = "<azure-doc-intelligence-key>"

    # Azure OpenAI
    azure_openai_url: str = "https://<your-openai>.openai.azure.com/"
    azure_openai_key: str = "<azure-openai-key>"
    azure_openai_api_version: str = "2024-10-21"
    embed_model: str = "text-embedding-3-small"
    chat_model: str = "gpt-4o"

    # Azure Service Bus
    service_bus_conn: str = "Endpoint=sb://<your-sb>.servicebus.windows.net/;..."
    queue_name: str = "document-ingestion"

    # Qdrant
    qdrant_url: str = "http://localhost:6333"
    collection: str = "documents"
    vector_dim: int = 1536

    # Postgres
    postgres_dsn: str = "postgresql://user:pass@localhost/ragdb"

    # Azure Blob Storage (where uploads land before the worker reads them)
    blob_conn: str = "DefaultEndpointsProtocol=https;AccountName=...;AccountKey=...;EndpointSuffix=core.windows.net"
    blob_container: str = "ingest-docs"

    # Auth / CORS
    api_key: str = "demo-secret-key"  # use a secrets manager in prod
    cors_origins: list[str] = ["http://localhost:3000"]


settings = Settings()
