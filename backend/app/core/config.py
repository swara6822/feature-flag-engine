from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "Feature Flag Engine"
    database_url: str = "sqlite:///./feature_flags.db"


settings = Settings()