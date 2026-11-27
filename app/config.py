from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    database_url: str = "sqlite:///./incidents.db"
    jwt_secret: str = "local-development-secret-change-me"
    api_key: str = "demo-service-key"
    demo_mode: bool = True
    operator_username: str = "operator"
    operator_password: str = "incident-demo"

    def model_post_init(self, __context):
        if not self.demo_mode and (
            self.jwt_secret == "local-development-secret-change-me"
            or self.api_key == "demo-service-key"
            or self.operator_password == "incident-demo"
        ):
            raise ValueError("Set JWT_SECRET, API_KEY, and OPERATOR_PASSWORD before production deployment")

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
