"""Google Gemini API를 사용한 블로그 이미지 생성 모듈 (image-guide 스킬 적용)"""
import re
import time
from io import BytesIO
from pathlib import Path

from PIL import Image
from google import genai
from google.genai import types

from config import Config

# Gemini 이미지 생성 모델 (우선순위 순 폴백 체인)
GEMINI_IMAGE_MODELS = [
    "gemini-2.5-flash-image",
    "gemini-2.0-flash-exp-image-generation",
    "gemini-3-pro-image-preview",
]

# 카테고리별 스타일 가이드 (image-guide.md 기반)
CATEGORY_STYLES = {
    "맛집": {
        "colors": "warm tones with orange, brown, and cream",
        "lighting": "natural warm lighting, golden hour food photography",
        "composition": "food-centered, 45-degree angle, close-up details",
        "mood": "delicious, cozy, appetizing, Instagram-worthy",
    },
    "여행": {
        "colors": "vibrant colors with sky blue and green",
        "lighting": "golden hour, bright daylight, dramatic sky",
        "composition": "panoramic, wide landscape, scenic views",
        "mood": "exciting, adventurous, wanderlust, breathtaking",
    },
    "육아": {
        "colors": "pastel tones with pink, mint, and yellow",
        "lighting": "bright and soft, natural daylight",
        "composition": "safe and warm feeling, gentle angles",
        "mood": "lovely, happy, heartwarming, family-friendly",
    },
    "재테크": {
        "colors": "professional tones with blue, gold, and black",
        "lighting": "clean modern lighting, studio style",
        "composition": "organized grid layout, structured",
        "mood": "trustworthy, professional, growth, success",
    },
    "IT": {
        "colors": "tech-inspired with blue, purple, and neon accents",
        "lighting": "futuristic glow, clean digital lighting",
        "composition": "modern tech layout, geometric patterns",
        "mood": "innovative, cutting-edge, clean, digital",
    },
    "건강": {
        "colors": "fresh green, white, and light blue",
        "lighting": "bright natural light, clean atmosphere",
        "composition": "balanced, healthy lifestyle imagery",
        "mood": "refreshing, energetic, healthy, motivating",
    },
    "일반": {
        "colors": "modern balanced color palette",
        "lighting": "clean professional lighting",
        "composition": "well-balanced, visually appealing",
        "mood": "professional, engaging, informative",
    },
}


def _create_gemini_client() -> genai.Client:
    """Gemini API 클라이언트를 생성합니다."""
    return genai.Client(api_key=Config.GEMINI_API_KEY)


def _generate_single_image(client: genai.Client, prompt: str, output_path: Path,
                           model: str, retry_count: int = 3) -> bool:
    """Gemini로 단일 이미지를 생성하고 JPG로 저장합니다.
    429 할당량 초과 시 지수 백오프로 재시도합니다."""
    for attempt in range(retry_count + 1):
        try:
            response = client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_modalities=["IMAGE"],
                ),
            )

            # 응답에서 이미지 추출
            if response.candidates:
                for part in response.candidates[0].content.parts:
                    if part.inline_data is not None:
                        image = Image.open(BytesIO(part.inline_data.data))
                        if image.mode != "RGB":
                            image = image.convert("RGB")
                        # 네이버 블로그 최적 크기로 리사이즈
                        image = image.resize((1200, 630), Image.LANCZOS)
                        image.save(output_path, "JPEG", quality=92)
                        return True

            print(f"    [경고] 이미지 데이터 없음 (시도 {attempt + 1}/{retry_count + 1})")

        except Exception as e:
            error_msg = str(e)
            is_rate_limit = "429" in error_msg or "RESOURCE_EXHAUSTED" in error_msg

            if is_rate_limit and attempt < retry_count:
                wait_time = min(10 * (2 ** attempt), 60)
                print(f"    [대기] 할당량 초과 - {wait_time}초 대기 후 재시도... "
                      f"({attempt + 1}/{retry_count + 1})")
                time.sleep(wait_time)
                continue
            else:
                print(f"    [오류] 생성 실패 (시도 {attempt + 1}/{retry_count + 1}): "
                      f"{error_msg[:150]}")

        if attempt < retry_count:
            time.sleep(3)

    return False


def _detect_working_model(client: genai.Client) -> str:
    """사용 가능한 이미지 생성 모델을 탐색합니다."""
    print("[이미지] 사용 가능한 Gemini 이미지 모델 탐색 중...")

    for model_name in GEMINI_IMAGE_MODELS:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents="Generate a simple blue square on white background.",
                config=types.GenerateContentConfig(
                    response_modalities=["IMAGE"],
                ),
            )
            if response.candidates:
                for part in response.candidates[0].content.parts:
                    if part.inline_data is not None:
                        print(f"[이미지] 활성 모델: {model_name}")
                        return model_name

        except Exception as e:
            error_msg = str(e)
            if "429" in error_msg or "RESOURCE_EXHAUSTED" in error_msg:
                print(f"[이미지] 모델 확인됨 (할당량 초과 대기 필요): {model_name}")
                return model_name
            continue

    print(f"[이미지] 기본 모델 사용: {GEMINI_IMAGE_MODELS[0]}")
    return GEMINI_IMAGE_MODELS[0]


def _safe_filename(text: str) -> str:
    """SEO 최적화된 안전한 파일명 생성 (image-guide.md: [주제]-[세부내용]-[특징].jpg)"""
    # 한글, 영문, 숫자, 하이픈만 허용
    cleaned = re.sub(r'[^\w가-힣\s-]', '', text)
    cleaned = re.sub(r'\s+', '-', cleaned.strip())
    cleaned = re.sub(r'-+', '-', cleaned)
    return cleaned[:50] if cleaned else "image"


def _get_category_style(research_data: dict) -> dict:
    """research_data에서 카테고리 스타일 정보를 추출합니다."""
    image_style = research_data.get("image_style", {})
    category = image_style.get("category", "일반")
    style = CATEGORY_STYLES.get(category, CATEGORY_STYLES["일반"])

    # researcher에서 제공한 color_scheme, mood가 있으면 오버라이드
    custom_colors = image_style.get("color_scheme", "")
    custom_mood = image_style.get("mood", "")
    if custom_colors:
        style = {**style, "colors": custom_colors}
    if custom_mood:
        style = {**style, "mood": custom_mood}

    return style


def _build_prompts(research_data: dict, keyword: str) -> list[dict]:
    """조사 결과를 바탕으로 10개의 이미지 생성 프롬프트를 만듭니다.
    image-guide.md 스킬의 카테고리별 스타일과 프롬프트 구조를 적용합니다."""
    title = research_data.get("title", keyword)
    sections = research_data.get("sections", [])
    image_themes = research_data.get("image_themes", [])
    target_keyword = research_data.get("target_keyword", keyword)
    style = _get_category_style(research_data)

    while len(image_themes) < 10:
        image_themes.append(f"{keyword} related information")

    # 스타일 문자열
    style_str = (
        f"Color scheme: {style['colors']}. "
        f"Lighting: {style['lighting']}. "
        f"Mood: {style['mood']}. "
    )

    prompts = []

    # 1. 대표 썸네일 이미지 (1200x630px, 키워드 포함)
    prompts.append({
        "filename": _safe_filename(f"{target_keyword}-대표-썸네일") + ".jpg",
        "label": "대표 썸네일",
        "alt": research_data.get("meta_description", f"{target_keyword} 대표 이미지")[:15],
        "prompt": (
            f"Create a vibrant, professional blog thumbnail image about '{keyword}'. "
            f"Theme: '{image_themes[0]}'. "
            f"Modern minimalist design with bold visual elements representing '{title}'. "
            f"{style_str}"
            f"Composition: {style['composition']}. "
            f"DO NOT include any text or letters in the image. "
            f"Aspect ratio: 16:9 landscape, high quality, suitable for blog header. "
            f"Professional look, eye-catching for search results."
        ),
    })

    # 2. 핵심 개요 인포그래픽
    prompts.append({
        "filename": _safe_filename(f"{target_keyword}-핵심개요-인포그래픽") + ".jpg",
        "label": "핵심 개요",
        "alt": f"{target_keyword} 핵심 개요"[:15],
        "prompt": (
            f"Create an informative infographic-style illustration about '{keyword}'. "
            f"Theme: '{image_themes[1]}'. "
            f"Show a visual overview with icons representing key concepts. "
            f"Clean modern flat design, organized layout with visual hierarchy. "
            f"{style_str}"
            f"DO NOT include any text or letters in the image. "
            f"Professional infographic illustration, easy to understand."
        ),
    })

    # 3-7. 섹션별 이미지 (5개 - researcher.py가 정확히 5섹션 생성)
    for i in range(min(5, len(sections))):
        sec = sections[i]
        heading = sec.get("heading", f"섹션 {i + 1}")
        img_desc = sec.get("image_description", heading)
        img_alt = sec.get("image_alt", f"{target_keyword} {heading}"[:15])

        prompts.append({
            "filename": _safe_filename(f"{target_keyword}-{heading[:10]}") + ".jpg",
            "label": f"섹션 {i + 1}: {heading[:20]}",
            "alt": img_alt[:15],
            "prompt": (
                f"{img_desc}. "
                f"In the context of '{keyword}', representing '{heading}'. "
                f"{style_str}"
                f"Composition: {style['composition']}. "
                f"DO NOT include any text or letters in the image. "
                f"High quality, detailed, suitable for a blog article. "
                f"Professional illustration style."
            ),
        })

    # 8. 비교표/정리 이미지
    prompts.append({
        "filename": _safe_filename(f"{target_keyword}-비교표-정리") + ".jpg",
        "label": "비교표/정리",
        "alt": f"{target_keyword} 비교 정리"[:15],
        "prompt": (
            f"Create a clean comparison or summary visual about '{keyword}'. "
            f"Theme: '{image_themes[7] if len(image_themes) > 7 else keyword + ' comparison'}'. "
            f"Show organized categories, icons, or visual elements for comparison. "
            f"{style_str}"
            f"DO NOT include any text or letters in the image. "
            f"Clean organized layout, professional and easy to read."
        ),
    })

    # 9. 팁/체크리스트 이미지
    prompts.append({
        "filename": _safe_filename(f"{target_keyword}-팁-체크리스트") + ".jpg",
        "label": "팁/체크리스트",
        "alt": f"{target_keyword} 실용 팁"[:15],
        "prompt": (
            f"Create a visually appealing illustration representing practical tips about '{keyword}'. "
            f"Theme: '{image_themes[8] if len(image_themes) > 8 else keyword + ' tips'}'. "
            f"Show visual metaphors for helpful advice - lightbulb, checklist icons, helpful elements. "
            f"{style_str}"
            f"DO NOT include any text or letters in the image. "
            f"Friendly, encouraging, bright color palette."
        ),
    })

    # 10. 마무리 분위기 이미지
    prompts.append({
        "filename": _safe_filename(f"{target_keyword}-마무리-결론") + ".jpg",
        "label": "마무리",
        "alt": f"{target_keyword} 마무리"[:15],
        "prompt": (
            f"Create a professional closing illustration for a blog about '{keyword}'. "
            f"Theme: '{image_themes[9] if len(image_themes) > 9 else keyword + ' conclusion'}'. "
            f"Convey completion, satisfaction, and encouragement. "
            f"Beautiful, inspiring imagery with a sense of positive conclusion. "
            f"{style_str}"
            f"DO NOT include any text or letters in the image. "
            f"High quality, landscape orientation, warm and uplifting."
        ),
    })

    return prompts


def generate_images(research_data: dict, keyword: str) -> list[dict]:
    """Gemini API를 사용하여 10장의 블로그 이미지를 생성합니다.
    반환값: [{"path": Path, "alt": str, "label": str}, ...]"""
    print("\n[이미지] Gemini API로 10장의 블로그 이미지 생성 중...")

    image_style = research_data.get("image_style", {})
    category = image_style.get("category", "일반")
    print(f"[이미지] 카테고리: {category} | 색상: {image_style.get('color_scheme', 'auto')}")

    if not Config.GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY가 설정되지 않았습니다. .env 파일을 확인하세요.")

    Config.ensure_dirs()

    # SEO 최적화된 디렉토리명
    target_keyword = research_data.get("target_keyword", keyword)
    safe_keyword = _safe_filename(target_keyword)
    img_dir = Config.OUTPUT_DIR / safe_keyword
    img_dir.mkdir(parents=True, exist_ok=True)

    client = _create_gemini_client()

    # 사용 가능한 모델 자동 탐색
    model = _detect_working_model(client)
    prompts = _build_prompts(research_data, keyword)

    image_results: list[dict] = []
    success_count = 0

    for i, item in enumerate(prompts, 1):
        print(f"  [{i}/10] {item['label']} 생성 중...")
        output_path = img_dir / item["filename"]

        if _generate_single_image(client, item["prompt"], output_path, model):
            image_results.append({
                "path": output_path,
                "alt": item["alt"],
                "label": item["label"],
            })
            success_count += 1
            print(f"  [{i}/10] 완료! → {item['filename']}")
        else:
            print(f"  [{i}/10] Gemini 실패 → Pillow 대체 이미지 생성")
            fallback_path = _create_fallback_image(
                item["label"], keyword, output_path
            )
            image_results.append({
                "path": fallback_path,
                "alt": item["alt"],
                "label": item["label"],
            })

        # API 속도 제한 방지
        if i < len(prompts):
            time.sleep(2)

    print(f"\n[이미지] 완료! Gemini: {success_count}장, Pillow 대체: {len(image_results) - success_count}장")
    print(f"[이미지] 저장 위치: {img_dir}")
    return image_results


def _create_fallback_image(label: str, keyword: str, output_path: Path) -> Path:
    """Gemini 실패 시 Pillow로 간단한 대체 이미지를 생성합니다."""
    from PIL import ImageDraw, ImageFont
    import os
    import platform

    img = Image.new("RGB", (1200, 630))
    draw = ImageDraw.Draw(img)

    # 그라디언트 배경
    for y in range(630):
        ratio = y / 630
        r = int(41 + (44 - 41) * ratio)
        g = int(128 + (62 - 128) * ratio)
        b = int(185 + (80 - 185) * ratio)
        draw.line([(0, y), (1200, y)], fill=(r, g, b))

    # 폰트 찾기
    font = None
    system = platform.system()
    candidates = {
        "Windows": ["C:/Windows/Fonts/malgunbd.ttf", "C:/Windows/Fonts/malgun.ttf"],
        "Darwin": ["/System/Library/Fonts/AppleSDGothicNeo.ttc"],
    }.get(system, ["/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf"])

    for fp in candidates:
        if os.path.exists(fp):
            try:
                font = ImageFont.truetype(fp, 40)
                break
            except OSError:
                pass
    if font is None:
        font = ImageFont.load_default()

    # 텍스트
    text = f"{keyword} - {label}"
    try:
        bbox = font.getbbox(text)
        tw = bbox[2] - bbox[0]
    except AttributeError:
        tw = font.getlength(text)
    x = (1200 - tw) // 2
    draw.text((x, 280), text, fill=(255, 255, 255), font=font)

    img.save(output_path, "JPEG", quality=92)
    return output_path
