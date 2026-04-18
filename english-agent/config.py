"""Configuration loading and settings for English Agent."""

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv


@dataclass
class Config:
    """Application configuration loaded from environment variables."""
    
    # LM Studio API settings
    api_base: str
    api_key: str
    model: str
    mock_mode: bool
    
    # File paths
    vocab_file: Path
    raw_folder: Path
    logs_folder: Path
    
    @classmethod
    def load(cls, base_dir: Path | None = None) -> "Config":
        """Load configuration from .env file.
        
        Args:
            base_dir: Base directory for relative paths. Defaults to script directory.
            
        Returns:
            Config instance with loaded settings.
        """
        if base_dir is None:
            base_dir = Path(__file__).parent
        
        # Load .env file
        env_path = base_dir / ".env"
        load_dotenv(env_path)
        
        # Parse boolean values
        mock_mode_str = os.getenv("LM_STUDIO_MOCK", "false").lower()
        mock_mode = mock_mode_str in ("true", "1", "yes")
        
        return cls(
            api_base=os.getenv("LM_STUDIO_API_BASE", "http://localhost:1234/v1"),
            api_key=os.getenv("LM_STUDIO_API_KEY", "local-only"),
            model=os.getenv("LM_STUDIO_MODEL", "qwen3.5-9b-instruct"),
            mock_mode=mock_mode,
            vocab_file=base_dir / os.getenv("VOCAB_FILE", "data/vocabulary.json"),
            raw_folder=base_dir / os.getenv("RAW_FOLDER", "raw"),
            logs_folder=base_dir / os.getenv("LOGS_FOLDER", "logs"),
        )


# Global config instance (lazy-loaded)
_config: Config | None = None


def get_config() -> Config:
    """Get the global configuration instance.
    
    Returns:
        Config instance.
    """
    global _config
    if _config is None:
        _config = Config.load()
    return _config


def reset_config() -> None:
    """Reset the global configuration (useful for testing)."""
    global _config
    _config = None
