"""설정 관리 모듈"""
import os
from pathlib import Path
from dotenv import load_dotenv

# .env 파일 로드
env_path = Path(__file__).parent / ".env"
load_dotenv(env_path)


class Config:
    """애플리케이션 설정"""

    # Claude API
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")

    # Google Gemini API
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")

    # Naver Open API
    NAVER_CLIENT_ID: str = os.getenv("NAVER_CLIENT_ID", "")
    NAVER_CLIENT_SECRET: str = os.getenv("NAVER_CLIENT_SECRET", "")
    NAVER_REDIRECT_URI: str = os.getenv("NAVER_REDIRECT_URI", "http://localhost:8888/callback")

    # Imgur API
    IMGUR_CLIENT_ID: str = os.getenv("IMGUR_CLIENT_ID", "")

    # 네이버 로그인
    NAVER_ID: str = os.getenv("NAVER_ID", "")
    NAVER_PW: str = os.getenv("NAVER_PW", "")

    # 블로그 설정
    NAVER_BLOG_ID: str = os.getenv("NAVER_BLOG_ID", "")

    # 경로 설정
    BASE_DIR: Path = Path(__file__).parent
    OUTPUT_DIR: Path = BASE_DIR / "output"
    TOKEN_FILE: Path = BASE_DIR / ".naver_token.json"

    @classmethod
    def validate(cls) -> list[str]:
        """필수 설정값 검증. 누락된 항목 목록 반환."""
        missing = []
        if not cls.ANTHROPIC_API_KEY:
            missing.append("ANTHROPIC_API_KEY")
        if not cls.GEMINI_API_KEY:
            missing.append("GEMINI_API_KEY")
        if not cls.NAVER_CLIENT_ID:
            missing.append("NAVER_CLIENT_ID")
        if not cls.NAVER_CLIENT_SECRET:
            missing.append("NAVER_CLIENT_SECRET")
        return missing

    @classmethod
    def ensure_dirs(cls):
        """필요한 디렉토리 생성"""
        cls.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
