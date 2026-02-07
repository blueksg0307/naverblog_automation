"""이미지 업로드 모듈 (Imgur API 사용)"""
import base64
from pathlib import Path

import requests

from config import Config


class ImageUploader:
    """이미지를 Imgur에 업로드하여 URL을 획득합니다."""

    UPLOAD_URL = "https://api.imgur.com/3/image"

    def __init__(self):
        self.client_id = Config.IMGUR_CLIENT_ID

    def upload_image(self, image_path: Path) -> str:
        """단일 이미지를 업로드하고 URL을 반환합니다."""
        with open(image_path, "rb") as f:
            image_data = base64.b64encode(f.read()).decode("utf-8")

        headers = {"Authorization": f"Client-ID {self.client_id}"}
        payload = {
            "image": image_data,
            "type": "base64",
            "title": image_path.stem,
        }

        resp = requests.post(self.UPLOAD_URL, headers=headers, data=payload, timeout=60)
        resp.raise_for_status()
        data = resp.json()

        if not data.get("success"):
            raise RuntimeError(f"Imgur 업로드 실패: {data}")

        url = data["data"]["link"]
        return url

    def upload_all(self, image_paths: list[Path]) -> list[str]:
        """여러 이미지를 업로드하고 URL 목록을 반환합니다."""
        print(f"\n[업로드] {len(image_paths)}장의 이미지를 Imgur에 업로드 중...")
        urls = []

        for i, path in enumerate(image_paths, 1):
            print(f"  [{i}/{len(image_paths)}] {path.name} 업로드 중...")
            try:
                url = self.upload_image(path)
                urls.append(url)
                print(f"  [{i}/{len(image_paths)}] 완료: {url}")
            except Exception as e:
                print(f"  [{i}/{len(image_paths)}] 실패: {e}")
                urls.append("")

        success_count = sum(1 for u in urls if u)
        print(f"[업로드] 완료! {success_count}/{len(image_paths)}장 업로드 성공")
        return urls


def encode_image_base64(image_path: Path) -> str:
    """이미지를 base64 문자열로 인코딩합니다. (Imgur 없이 HTML 인라인용)"""
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")
