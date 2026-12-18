import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # App
    APP_NAME: str = "menuDinamico"
    APP_TITLE: str = "Municipalidad de 9 de Julio"
    APP_SUBTITLE: str = "Sistema de Gestión por Oficinas"
    APP_BG_IMAGE: str = "/static/imagenes/fondo.png"

    # Mails
    MAIL_USERNAME: str = ""
    MAIL_PASSWORD: str = ""
    MAIL_FROM: str = "sistemas@9dejulio.gov.ar"
    MAIL_SERVER: str = "172.16.0.249"
    MAIL_PORT: int = 25
    MAIL_TLS: bool = False
    MAIL_SSL: bool = False

    # AUTH / SESSION
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    TOKEN_SECONDS_EXP: int = 14400
    REFRESH_THRESHOLD: int = 30

    class Config:
        env_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")
        extra = "ignore"


settings = Settings()
