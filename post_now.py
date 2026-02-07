"""네이버 블로그 즉시 게시 스크립트 - 생성된 이미지와 research 데이터로 바로 포스팅"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from config import Config
from image_generator import _build_prompts, _safe_filename


def main():
    keyword = "오늘 날씨"

    # Research 데이터 로드
    cache_path = Config.OUTPUT_DIR / "오늘_날씨_research.json"
    with open(cache_path, "r", encoding="utf-8") as f:
        research_data = json.load(f)

    print(f"제목: {research_data['title']}")

    # 이미지 결과 복원
    target_keyword = research_data.get("target_keyword", keyword)
    safe_keyword = _safe_filename(target_keyword)
    img_dir = Config.OUTPUT_DIR / safe_keyword

    prompts = _build_prompts(research_data, keyword)
    image_results = []
    for item in prompts:
        path = img_dir / item["filename"]
        image_results.append({
            "path": path,
            "alt": item["alt"],
            "label": item["label"],
        })

    print(f"이미지: {len(image_results)}장 ({img_dir})")

    # Selenium으로 블로그 게시
    print("\n네이버 블로그에 게시합니다...")
    from blog_poster import SeleniumBlogPoster
    poster = SeleniumBlogPoster()
    success = poster.post(research_data, image_results)

    if success:
        print("\n블로그 게시 완료!")
    else:
        print("\n게시 실패")


if __name__ == "__main__":
    main()
