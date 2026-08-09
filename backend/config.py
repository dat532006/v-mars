"""V-MARS application configuration."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Visual Embedding
    openclip_model: str = "ViT-L-14"
    openclip_pretrained: str = "laion2b_s32b_b82k"
    siglip_model: str = "ViT-B-16-SigLIP-256"
    siglip_pretrained: str = "webli"

    # Paths
    faiss_index_path: str = "data/indexes/openclip_sample_v001_v001.faiss"
    siglip_index_path: str = "data/indexes/siglip_sample_v001_v001.faiss"
    frame_dir: str = "data/frames"
    thumbnail_dir: str = "data/thumbnails"
    metadata_dir: str = "data/metadata"
    audio_dir: str = "data/audio"
    video_dir: str = "data/raw"  # static mount root for /api/video/{id}/preview (W4)
    embedding_dir: str = "data/embeddings"
    db_path: str = "data/vmars.db"
    submission_dir: str = "submissions"  # root for submission export/validate file paths

    # Search
    top_k: int = 20

    # Dataset
    dataset_release: str = "sample_v001"
    default_scope_id: str = "all"

    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = True
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    # External API
    enable_external_api: bool = False

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
