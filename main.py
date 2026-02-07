"""
네이버 블로그 자동 포스팅 프로그램 (C-RANK/DIA+ 최적화)
===================================================
키워드 입력 -> Claude Opus 조사 (C-RANK/DIA+) -> Gemini 이미지 10장 -> 네이버 블로그 자동 게시

사용법:
    python main.py                                      # 대화형 모드
    python main.py --keyword "키워드"                    # 키워드 직접 지정
    python main.py --keyword "키워드" --preview-only     # 미리보기만
    python main.py --keyword "키워드" --method selenium  # Selenium 방식
"""
import argparse
import json
import sys
from pathlib import Path

# 프로젝트 루트를 PATH에 추가
sys.path.insert(0, str(Path(__file__).parent))

from config import Config
from researcher import research_topic
from image_generator import generate_images
from html_preview import generate_preview, open_preview


def print_banner():
    print("=" * 60)
    print("   네이버 블로그 자동 포스팅 프로그램")
    print("   C-RANK/DIA+ 알고리즘 최적화 적용")
    print("   키워드 -> 조사 -> 이미지 생성 -> 블로그 게시")
    print("=" * 60)


def check_config() -> bool:
    """설정값 검증"""
    missing = Config.validate()
    if missing:
        print("\n[설정 오류] 다음 환경변수가 설정되지 않았습니다:")
        for m in missing:
            print(f"  - {m}")
        print(f"\n  .env 파일을 생성해주세요. 예시: .env.example")
        print(f"  위치: {Config.BASE_DIR / '.env'}")
        return False
    return True


def save_research_cache(keyword: str, data: dict):
    """조사 결과를 캐시 파일로 저장"""
    Config.ensure_dirs()
    safe_keyword = "".join(c if c.isalnum() or c in "가-힣" else "_" for c in keyword)
    cache_path = Config.OUTPUT_DIR / f"{safe_keyword}_research.json"
    with open(cache_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"[캐시] 조사 결과 저장됨: {cache_path}")
    return cache_path


def load_research_cache(keyword: str) -> dict | None:
    """캐시된 조사 결과 로드"""
    safe_keyword = "".join(c if c.isalnum() or c in "가-힣" else "_" for c in keyword)
    cache_path = Config.OUTPUT_DIR / f"{safe_keyword}_research.json"
    if cache_path.exists():
        with open(cache_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


def print_research_summary(research_data: dict):
    """C-RANK/DIA+ 조사 결과 상세 요약 출력"""
    print(f"\n  {'─' * 50}")
    print(f"  제목: {research_data['title']}")
    print(f"  검색 의도: {research_data.get('search_intent', 'N/A')}")
    print(f"  타겟 키워드: {research_data.get('target_keyword', 'N/A')}")

    lsi = research_data.get('lsi_keywords', [])
    if lsi:
        print(f"  LSI 키워드: {', '.join(lsi)}")

    print(f"  섹션: {len(research_data.get('sections', []))}개")

    # 글자수 계산
    total_chars = len(research_data.get("introduction", ""))
    total_chars += sum(len(s.get("content", "")) for s in research_data.get("sections", []))
    total_chars += len(research_data.get("conclusion", ""))
    print(f"  총 글자수: 약 {total_chars}자", end="")
    if total_chars < 1500:
        print(" (경고: 1,500자 미만)")
    elif total_chars >= 3000:
        print(" (우수)")
    else:
        print(" (적합)")

    tags = research_data.get('tags', [])
    if tags:
        print(f"  태그: {', '.join(tags)}")

    # 새 필드들
    category = research_data.get('category_recommendation', '')
    if category:
        print(f"  추천 카테고리: {category}")

    upload_time = research_data.get('best_upload_time', '')
    if upload_time:
        print(f"  최적 업로드 시간: {upload_time}")

    image_style = research_data.get('image_style', {})
    if image_style:
        cat = image_style.get('category', '')
        color = image_style.get('color_scheme', '')
        mood = image_style.get('mood', '')
        print(f"  이미지 스타일: {cat} | {color} | {mood}")

    print(f"  {'─' * 50}")


def run(keyword: str, method: str = "api", preview_only: bool = False,
        use_cache: bool = False):
    """메인 실행 함수"""

    # 1단계: 주제 조사 (C-RANK/DIA+ 최적화)
    print("\n" + "=" * 60)
    print("  1단계: 주제 조사 (Claude Opus + C-RANK/DIA+)")
    print("=" * 60)

    research_data = None
    if use_cache:
        research_data = load_research_cache(keyword)
        if research_data:
            print(f"[캐시] 이전 조사 결과를 사용합니다: {research_data['title']}")

    if not research_data:
        research_data = research_topic(keyword)
        save_research_cache(keyword, research_data)

    # 상세 요약 출력
    print_research_summary(research_data)

    # 2단계: 이미지 생성 (카테고리별 스타일 적용)
    print("\n" + "=" * 60)
    print("  2단계: 블로그 이미지 생성 (Gemini + 카테고리별 스타일)")
    print("=" * 60)

    image_results = generate_images(research_data, keyword)

    # 3단계: 미리보기 (blog-template 스타일)
    print("\n" + "=" * 60)
    print("  3단계: 미리보기 (blog-template 스타일)")
    print("=" * 60)

    preview_path = generate_preview(research_data, image_results)
    open_preview(preview_path)

    if preview_only:
        print("\n[완료] 미리보기 모드 종료")
        print(f"  미리보기: {preview_path}")
        print(f"  이미지: {image_results[0]['path'].parent}")
        return

    # 4단계: 블로그 게시
    print("\n" + "=" * 60)
    print("  4단계: 네이버 블로그 게시")
    print("=" * 60)

    proceed = input("\n미리보기를 확인하셨나요? 블로그에 게시하시겠습니까? (y/n): ").strip().lower()
    if proceed != "y":
        print("[취소] 게시가 취소되었습니다.")
        print(f"  조사 결과: {Config.OUTPUT_DIR}")
        print(f"  나중에 --use-cache 옵션으로 재사용할 수 있습니다.")
        return

    if method == "selenium":
        from blog_poster import SeleniumBlogPoster
        poster = SeleniumBlogPoster()
        success = poster.post(research_data, image_results)
        if success:
            print("\n[완료] 블로그 게시 완료!")
    else:
        from blog_poster import NaverBlogPoster
        poster = NaverBlogPoster()
        try:
            result = poster.post_with_local_images(research_data, image_results)
            print("\n[완료] 블로그 게시 완료!")
            print(f"  결과: {json.dumps(result, ensure_ascii=False, indent=2)}")
        except Exception as e:
            print(f"\n[오류] API 방식 게시 실패: {e}")
            print("[안내] --method selenium 옵션으로 Selenium 방식을 시도해보세요.")
            fallback = input("\nSelenium 방식으로 재시도하시겠습니까? (y/n): ").strip().lower()
            if fallback == "y":
                from blog_poster import SeleniumBlogPoster
                selenium_poster = SeleniumBlogPoster()
                selenium_poster.post(research_data, image_results)

    # 완료 요약
    print("\n" + "=" * 60)
    print("  실행 완료!")
    print("=" * 60)
    print(f"  키워드: {keyword}")
    print(f"  제목: {research_data['title']}")
    print(f"  이미지: {image_results[0]['path'].parent}")
    print(f"  미리보기: {preview_path}")


def main():
    print_banner()

    parser = argparse.ArgumentParser(description="네이버 블로그 자동 포스팅 (C-RANK/DIA+ 최적화)")
    parser.add_argument("--keyword", "-k", type=str, help="검색할 키워드")
    parser.add_argument(
        "--method", "-m", choices=["api", "selenium"], default="selenium",
        help="게시 방식 (api: 네이버 API, selenium: 브라우저 자동화) [기본: selenium]"
    )
    parser.add_argument(
        "--preview-only", "-p", action="store_true",
        help="미리보기만 생성 (블로그 게시 안 함)"
    )
    parser.add_argument(
        "--use-cache", "-c", action="store_true",
        help="이전 조사 결과 캐시 사용"
    )
    args = parser.parse_args()

    # 설정 검증
    if not args.preview_only and not check_config():
        sys.exit(1)

    # 키워드 입력
    keyword = args.keyword
    if not keyword:
        keyword = input("\n블로그 주제 키워드를 입력하세요: ").strip()
        if not keyword:
            print("[오류] 키워드를 입력해주세요.")
            sys.exit(1)

    print(f"\n  선택된 키워드: {keyword}")
    print(f"  게시 방식: {args.method}")
    print(f"  미리보기만: {'예' if args.preview_only else '아니오'}")

    run(
        keyword=keyword,
        method=args.method,
        preview_only=args.preview_only,
        use_cache=args.use_cache,
    )


if __name__ == "__main__":
    main()
