from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    database_url: str = "sqlite:///./app.db"
    secret_key: str = "change_this_secret_key_in_production"
    frontend_url: str = "http://localhost:5173"
    debug: bool = True
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    # Intent learning config
    intent_learning_enabled: bool = True
    intent_model_dir: str = "./backend/data/intent_models"
    intent_auto_retrain_enabled: bool = False
    intent_retrain_min_new_examples: int = 25
    intent_auto_accept_high_confidence: bool = False
    intent_pseudo_label_min_confidence: float = 0.95
    intent_min_examples_per_intent: int = 5
    intent_vendor_model_min_examples: int = 50
    openai_fine_tuning_enabled: bool = False

    class Config:
        env_file = ".env"
        extra = "ignore"

@lru_cache()
def get_settings() -> Settings:
    return Settings()

settings = get_settings()
