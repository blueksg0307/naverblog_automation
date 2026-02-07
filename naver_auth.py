"""네이버 OAuth 2.0 인증 모듈"""
import json
import secrets
import threading
import time
import webbrowser
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlencode, urlparse, parse_qs
from datetime import datetime, timedelta

import requests

from config import Config


class OAuthCallbackHandler(BaseHTTPRequestHandler):
    """OAuth 콜백을 수신하는 HTTP 핸들러"""

    auth_code: str | None = None
    auth_state: str | None = None
    error: str | None = None

    def do_GET(self):
        """GET 요청 처리 (OAuth 콜백)"""
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)

        if "code" in params:
            OAuthCallbackHandler.auth_code = params["code"][0]
            OAuthCallbackHandler.auth_state = params.get("state", [None])[0]
            self._send_response(
                "<html><body style='font-family:sans-serif;text-align:center;padding:50px;'>"
                "<h1>인증 성공!</h1>"
                "<p>이 창을 닫고 프로그램으로 돌아가세요.</p>"
                "</body></html>"
            )
        elif "error" in params:
            OAuthCallbackHandler.error = params["error"][0]
            self._send_response(
                "<html><body style='font-family:sans-serif;text-align:center;padding:50px;'>"
                f"<h1>인증 실패</h1><p>{OAuthCallbackHandler.error}</p>"
                "</body></html>"
            )
        else:
            self._send_response("<html><body><p>잘못된 요청입니다.</p></body></html>")

    def _send_response(self, html: str):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(html.encode("utf-8"))

    def log_message(self, format, *args):
        """서버 로그 억제"""
        pass


class NaverAuth:
    """네이버 OAuth 2.0 인증 관리"""

    AUTHORIZE_URL = "https://nid.naver.com/oauth2.0/authorize"
    TOKEN_URL = "https://nid.naver.com/oauth2.0/token"

    def __init__(self):
        self.client_id = Config.NAVER_CLIENT_ID
        self.client_secret = Config.NAVER_CLIENT_SECRET
        self.redirect_uri = Config.NAVER_REDIRECT_URI
        self.token_file = Config.TOKEN_FILE
        self._token_data: dict | None = None

    def get_access_token(self) -> str:
        """유효한 액세스 토큰을 반환합니다. 필요시 갱신하거나 새로 발급합니다."""
        # 1. 저장된 토큰 확인
        saved = self._load_token()
        if saved:
            if self._is_token_valid(saved):
                print("[인증] 저장된 토큰 사용")
                return saved["access_token"]
            # 리프레시 토큰으로 갱신 시도
            if "refresh_token" in saved:
                print("[인증] 토큰 갱신 중...")
                refreshed = self._refresh_token(saved["refresh_token"])
                if refreshed:
                    return refreshed["access_token"]

        # 2. 새로운 OAuth 인증 플로우
        print("[인증] 새로운 네이버 인증이 필요합니다.")
        token_data = self._authorize()
        return token_data["access_token"]

    def _authorize(self) -> dict:
        """OAuth 2.0 인증 플로우를 실행합니다."""
        state = secrets.token_urlsafe(16)

        # 콜백 서버 시작
        parsed = urlparse(self.redirect_uri)
        port = parsed.port or 8888

        OAuthCallbackHandler.auth_code = None
        OAuthCallbackHandler.auth_state = None
        OAuthCallbackHandler.error = None

        server = HTTPServer(("localhost", port), OAuthCallbackHandler)
        server_thread = threading.Thread(target=server.handle_request, daemon=True)
        server_thread.start()

        # 인증 URL 열기
        auth_params = {
            "response_type": "code",
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "state": state,
        }
        auth_url = f"{self.AUTHORIZE_URL}?{urlencode(auth_params)}"

        print(f"\n[인증] 브라우저에서 네이버 로그인 페이지가 열립니다...")
        print(f"[인증] 자동으로 열리지 않으면 다음 URL을 직접 열어주세요:")
        print(f"       {auth_url}\n")

        webbrowser.open(auth_url)

        # 콜백 대기 (최대 120초)
        print("[인증] 네이버 로그인을 완료해주세요... (최대 2분 대기)")
        timeout = 120
        start = time.time()
        while time.time() - start < timeout:
            if OAuthCallbackHandler.auth_code or OAuthCallbackHandler.error:
                break
            time.sleep(0.5)

        server.server_close()

        if OAuthCallbackHandler.error:
            raise RuntimeError(f"인증 실패: {OAuthCallbackHandler.error}")

        if not OAuthCallbackHandler.auth_code:
            raise TimeoutError("인증 시간 초과 (120초)")

        if OAuthCallbackHandler.auth_state != state:
            raise RuntimeError("state 값 불일치 - CSRF 공격 가능성")

        # 토큰 교환
        print("[인증] 인증 코드 수신, 토큰 교환 중...")
        token_data = self._exchange_code(OAuthCallbackHandler.auth_code)
        return token_data

    def _exchange_code(self, code: str) -> dict:
        """인증 코드를 액세스 토큰으로 교환합니다."""
        params = {
            "grant_type": "authorization_code",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "code": code,
            "redirect_uri": self.redirect_uri,
        }

        resp = requests.post(self.TOKEN_URL, data=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()

        if "error" in data:
            raise RuntimeError(f"토큰 교환 실패: {data['error_description']}")

        # 만료 시간 추가
        data["expires_at"] = (
            datetime.now() + timedelta(seconds=int(data.get("expires_in", 3600)))
        ).isoformat()

        self._save_token(data)
        self._token_data = data
        print("[인증] 토큰 발급 완료!")
        return data

    def _refresh_token(self, refresh_token: str) -> dict | None:
        """리프레시 토큰으로 액세스 토큰을 갱신합니다."""
        params = {
            "grant_type": "refresh_token",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "refresh_token": refresh_token,
        }

        try:
            resp = requests.post(self.TOKEN_URL, data=params, timeout=30)
            resp.raise_for_status()
            data = resp.json()

            if "error" in data:
                print(f"[인증] 토큰 갱신 실패: {data.get('error_description', '')}")
                return None

            data["expires_at"] = (
                datetime.now() + timedelta(seconds=int(data.get("expires_in", 3600)))
            ).isoformat()

            # refresh_token이 응답에 없으면 기존 것 유지
            if "refresh_token" not in data:
                data["refresh_token"] = refresh_token

            self._save_token(data)
            self._token_data = data
            print("[인증] 토큰 갱신 완료!")
            return data

        except Exception as e:
            print(f"[인증] 토큰 갱신 중 오류: {e}")
            return None

    def _is_token_valid(self, token_data: dict) -> bool:
        """토큰이 유효한지 확인합니다."""
        expires_at = token_data.get("expires_at")
        if not expires_at:
            return False
        try:
            expiry = datetime.fromisoformat(expires_at)
            return datetime.now() < expiry - timedelta(minutes=5)
        except ValueError:
            return False

    def _save_token(self, token_data: dict):
        """토큰을 파일에 저장합니다."""
        with open(self.token_file, "w", encoding="utf-8") as f:
            json.dump(token_data, f, indent=2, ensure_ascii=False)

    def _load_token(self) -> dict | None:
        """저장된 토큰을 로드합니다."""
        if not self.token_file.exists():
            return None
        try:
            with open(self.token_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return None
