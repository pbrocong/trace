from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql://trace:trace@localhost:5432/trace_local"
    cloud_database_url: str = ""
    clova_api_key: str = ""
    clova_api_gateway: str = ""
    clova_request_id: str = ""
    naver_client_id: str = ""
    naver_client_secret: str = ""
    ncp_access_key: str = ""
    ncp_secret_key: str = ""
    ncp_bucket: str = "trace-reports"
    ncp_endpoint: str = "https://kr.object.ncloudstorage.com"

def get_settings() -> Settings:
    return Settings()
