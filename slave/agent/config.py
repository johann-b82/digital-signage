from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SIGNAGE_", env_file=".env", extra="ignore")

    master_url: str = "http://localhost:8000"
    device_token: str = ""
    pairing_code: str = ""  # used on first boot to obtain a token
    data_dir: Path = Path("./slave-data")
    poll_interval_s: float = 10.0

    @property
    def cache_dir(self) -> Path:
        return self.data_dir / "media"

    @property
    def state_path(self) -> Path:
        return self.data_dir / "state.json"

    @property
    def token_path(self) -> Path:
        return self.data_dir / "token"


settings = Settings()
settings.data_dir.mkdir(parents=True, exist_ok=True)
settings.cache_dir.mkdir(parents=True, exist_ok=True)
