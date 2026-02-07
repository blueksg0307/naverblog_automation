"""오늘 날씨 블로그 포스팅 실행 스크립트
캐시된 research 데이터 사용, 이미지 생성 후 Selenium으로 블로그 게시"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from config import Config
from image_generator import generate_images
from html_preview import generate_preview, open_preview


def main():
    keyword = "오늘 날씨"

    # 1. 캐시된 research 데이터 로드
    print("=" * 60)
    print("  1단계: 조사 결과 로드 (캐시)")
    print("=" * 60)

    cache_path = Config.OUTPUT_DIR / "오늘_날씨_research.json"
    if not cache_path.exists():
        print(f"[오류] 캐시 파일이 없습니다: {cache_path}")
        sys.exit(1)

    with open(cache_path, "r", encoding="utf-8") as f:
        research_data = json.load(f)

    print(f"[캐시] 제목: {research_data['title']}")
    print(f"[캐시] 타겟 키워드: {research_data.get('target_keyword', keyword)}")
    print(f"[캐시] 섹션: {len(research_data.get('sections', []))}개")

    # 2. 이미지 생성
    print("\n" + "=" * 60)
    print("  2단계: 이미지 생성 (Gemini API)")
    print("=" * 60)

    try:
        image_results = generate_images(research_data, keyword)
    except Exception as e:
        print(f"[오류] 이미지 생성 실패: {e}")
        sys.exit(1)

    # 3. 미리보기 생성
    print("\n" + "=" * 60)
    print("  3단계: HTML 미리보기 생성")
    print("=" * 60)

    Config.ensure_dirs()
    preview_path = generate_preview(research_data, image_results)
    open_preview(preview_path)

    # 4. 블로그 게시 여부 확인
    print("\n" + "=" * 60)
    print("  4단계: 네이버 블로그 게시")
    print("=" * 60)

    proceed = input("\n블로그에 게시하시겠습니까? (y/n): ").strip().lower()
    if proceed != "y":
        print("[취소] 게시가 취소되었습니다.")
        print(f"  미리보기: {preview_path}")
        print(f"  이미지: {image_results[0]['path'].parent}")
        return

    from blog_poster import SeleniumBlogPoster
    poster = SeleniumBlogPoster()
    success = poster.post(research_data, image_results)

    if success:
        print("\n[완료] 블로그 게시 완료!")
    else:
        print("\n[실패] 게시에 실패했습니다.")

    print(f"  미리보기: {preview_path}")
    print(f"  이미지: {image_results[0]['path'].parent}")


if __name__ == "__main__":
    main()
