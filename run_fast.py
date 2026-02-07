"""빠른 실행: Pillow 대체 이미지로 즉시 미리보기 + 블로그 게시"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from config import Config
from image_generator import _build_prompts, _create_fallback_image, _safe_filename


def generate_fallback_images(research_data: dict, keyword: str) -> list:
    """Gemini 없이 Pillow로 10장의 대체 이미지를 빠르게 생성합니다."""
    print("\n[이미지] Pillow로 10장의 대체 이미지 생성 중...")

    Config.ensure_dirs()
    target_keyword = research_data.get("target_keyword", keyword)
    safe_keyword = _safe_filename(target_keyword)
    img_dir = Config.OUTPUT_DIR / safe_keyword
    img_dir.mkdir(parents=True, exist_ok=True)

    prompts = _build_prompts(research_data, keyword)
    results = []

    for i, item in enumerate(prompts, 1):
        output_path = img_dir / item["filename"]
        print(f"  [{i}/10] {item['label']} -> {item['filename']}")
        _create_fallback_image(item["label"], keyword, output_path)
        results.append({
            "path": output_path,
            "alt": item["alt"],
            "label": item["label"],
        })

    print(f"\n[이미지] 완료! 10장 생성됨: {img_dir}")
    return results


def main():
    keyword = "오늘 날씨"

    # 1. 캐시 로드
    print("=" * 60)
    print("  1단계: 조사 결과 로드")
    print("=" * 60)

    cache_path = Config.OUTPUT_DIR / "오늘_날씨_research.json"
    with open(cache_path, "r", encoding="utf-8") as f:
        research_data = json.load(f)

    title = research_data["title"]
    print(f"  제목: {title}")
    print(f"  섹션: {len(research_data.get('sections', []))}개")

    # 2. Pillow 이미지 생성
    print("\n" + "=" * 60)
    print("  2단계: 이미지 생성 (Pillow 대체)")
    print("=" * 60)

    image_results = generate_fallback_images(research_data, keyword)

    # 3. 미리보기
    print("\n" + "=" * 60)
    print("  3단계: HTML 미리보기")
    print("=" * 60)

    from html_preview import generate_preview, open_preview
    preview_path = generate_preview(research_data, image_results)
    open_preview(preview_path)

    print(f"\n  미리보기: {preview_path}")
    print(f"  이미지 폴더: {image_results[0]['path'].parent}")

    # 4. 블로그 게시
    print("\n" + "=" * 60)
    print("  4단계: 네이버 블로그 게시")
    print("=" * 60)

    proceed = input("\n블로그에 게시하시겠습니까? (y/n): ").strip().lower()
    if proceed != "y":
        print("[취소] 게시 취소됨")
        return

    from blog_poster import SeleniumBlogPoster
    poster = SeleniumBlogPoster()
    success = poster.post(research_data, image_results)

    if success:
        print("\n" + "=" * 60)
        print("  블로그 게시 완료!")
        print("=" * 60)


if __name__ == "__main__":
    main()
