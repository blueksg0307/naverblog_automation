"""로컬 HTML 미리보기 생성 모듈 (blog-template.html 스타일 적용)"""
import webbrowser
from pathlib import Path

from config import Config


def generate_preview(research_data: dict, image_results: list[dict]) -> Path:
    """블로그 글의 로컬 HTML 미리보기를 생성합니다.
    blog-template.html 스타일(TOC, #4285f4 블루 악센트, 팁 박스, CTA 등) 적용."""
    print("\n[미리보기] HTML 미리보기 생성 중...")

    title = research_data.get("title", "제목 없음")
    introduction = research_data.get("introduction", "")
    sections = research_data.get("sections", [])
    conclusion = research_data.get("conclusion", "")
    tags = research_data.get("tags", [])
    interaction_prompt = research_data.get("interaction_prompt", "")
    target_keyword = research_data.get("target_keyword", "")
    search_intent = research_data.get("search_intent", "")
    lsi_keywords = research_data.get("lsi_keywords", [])
    meta_description = research_data.get("meta_description", "")
    category_recommendation = research_data.get("category_recommendation", "")
    best_upload_time = research_data.get("best_upload_time", "")

    # 이미지 태그 생성 (로컬 file:// 참조)
    def img_tag(idx: int, alt: str = "") -> str:
        if idx < len(image_results):
            item = image_results[idx]
            path = item["path"]
            alt_text = alt or item.get("alt", "")
            if path.exists():
                src = path.as_posix()
                return (
                    f'<div style="text-align:center;margin:25px 0;">'
                    f'<img src="file:///{src}" alt="{alt_text}" '
                    f'style="max-width:100%;border-radius:8px;'
                    f'box-shadow:0 2px 8px rgba(0,0,0,0.1);" />'
                    f'<p style="font-size:13px;color:#666;margin-top:8px;">'
                    f'{alt_text}</p>'
                    f'</div>'
                )
        return ""

    html_parts = [
        "<!DOCTYPE html>",
        '<html lang="ko">',
        "<head>",
        '<meta charset="UTF-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1.0">',
        f"<title>{title}</title>",
        f'<meta name="description" content="{meta_description}">',
        "<style>",
        # blog-template.html 기반 스타일
        "  * { box-sizing: border-box; }",
        "  body { font-family: 'Malgun Gothic', 'Apple SD Gothic Neo', sans-serif;",
        "         max-width: 860px; margin: 0 auto; padding: 20px;",
        "         background: #f5f5f5; color: #333; line-height: 1.8; }",
        "  .container { background: white; padding: 40px; border-radius: 12px;",
        "               box-shadow: 0 2px 10px rgba(0,0,0,0.1); }",
        "  h1 { color: #222; font-size: 28px; margin-bottom: 10px; }",
        # blog-template: H2 with #4285f4 bottom border
        "  h2 { font-size: 24px; color: #222; border-bottom: 3px solid #4285f4;",
        "       padding-bottom: 10px; margin: 50px 0 20px; }",
        "  h3 { font-size: 20px; color: #333; margin: 25px 0 15px; }",
        "  p { margin: 10px 0 15px; }",
        "  hr { border: none; border-top: 1px solid #eee; margin: 30px 0; }",
        # blog-template: TOC 스타일
        "  .toc { background-color: #f8f9fa; padding: 20px; margin-bottom: 30px;",
        "         border-left: 4px solid #4285f4; border-radius: 4px; }",
        "  .toc h3 { margin-top: 0; color: #4285f4; border: none; font-size: 18px; }",
        "  .toc ol { margin: 10px 0; padding-left: 20px; }",
        "  .toc li { margin-bottom: 5px; }",
        "  .toc a { color: #333; text-decoration: none; }",
        "  .toc a:hover { color: #4285f4; }",
        # blog-template: 팁 박스
        "  .tip-box { background-color: #fff3cd; padding: 15px; margin: 20px 0;",
        "             border-left: 4px solid #ffc107; border-radius: 4px; }",
        "  .tip-box strong { color: #856404; }",
        "  .tip-box span { color: #856404; }",
        # blog-template: 상호작용 CTA
        "  .cta-box { background-color: #fff0f0; padding: 20px; margin: 30px 0;",
        "             border-radius: 8px; text-align: center; }",
        "  .cta-box p { font-size: 16px; color: #d32f2f; margin: 0; }",
        # blog-template: 태그 섹션
        "  .tags-section { margin-top: 40px; padding: 20px; background-color: #f8f9fa;",
        "                   border-radius: 8px; }",
        "  .tags-section p { margin: 0; color: #666; }",
        "  .tag { background: #ecf0f1; padding: 4px 12px; border-radius: 20px;",
        "         margin-right: 8px; display: inline-block; margin-bottom: 5px;",
        "         color: #3498db; font-size: 14px; }",
        # 메타 정보 배너
        "  .meta-banner { background: linear-gradient(135deg, #4285f4, #34a853);",
        "                  color: white; padding: 20px; border-radius: 8px;",
        "                  margin-bottom: 25px; }",
        "  .meta-banner h4 { margin: 0 0 10px; font-size: 14px; opacity: 0.9; }",
        "  .meta-banner .info { font-size: 13px; opacity: 0.85; }",
        "  .meta-banner .info span { margin-right: 15px; }",
        "</style>",
        "</head>",
        "<body>",
        '<div class="container">',
    ]

    # === 메타 정보 배너 (미리보기 전용) ===
    html_parts.append('<div class="meta-banner">')
    html_parts.append(f'<h4>네이버 블로그 미리보기 | C-RANK/DIA+ 최적화</h4>')
    html_parts.append('<div class="info">')
    if target_keyword:
        html_parts.append(f'<span>타겟 키워드: {target_keyword}</span>')
    if search_intent:
        html_parts.append(f'<span>검색 의도: {search_intent}</span>')
    if category_recommendation:
        html_parts.append(f'<span>추천 카테고리: {category_recommendation}</span>')
    if best_upload_time:
        html_parts.append(f'<span>최적 업로드: {best_upload_time}</span>')
    html_parts.append('</div>')
    if lsi_keywords:
        html_parts.append(
            f'<div class="info" style="margin-top:8px;">LSI 키워드: '
            f'{", ".join(lsi_keywords)}</div>'
        )
    html_parts.append('</div>')

    # === 제목 ===
    html_parts.append(f"<h1>{title}</h1>")
    if meta_description:
        html_parts.append(
            f'<p style="color:#666;font-size:14px;margin-bottom:20px;">'
            f'{meta_description}</p>'
        )
    html_parts.append("<hr>")

    # === 대표 이미지 ===
    html_parts.append(img_tag(0, f"{target_keyword} 대표 이미지"))

    # === 인트로 ===
    html_parts.append('<div style="margin:20px 0 40px;">')
    for para in introduction.split("\n"):
        if para.strip():
            html_parts.append(f"<p>{para.strip()}</p>")
    html_parts.append("</div>")

    # === 개요 이미지 ===
    html_parts.append(img_tag(1, f"{target_keyword} 핵심 개요"))

    # === 목차 (TOC) - blog-template 스타일 ===
    if sections:
        html_parts.append('<div class="toc">')
        html_parts.append('<h3>목차</h3>')
        html_parts.append("<ol>")
        for i, sec in enumerate(sections):
            heading = sec.get("heading", f"섹션 {i+1}")
            html_parts.append(
                f'<li><a href="#section{i+1}">{heading}</a></li>'
            )
        html_parts.append("</ol></div>")

    # === 섹션들 - blog-template 스타일 ===
    for i, section in enumerate(sections):
        heading = section.get("heading", f"섹션 {i+1}")
        content = section.get("content", "")
        tip = section.get("tip", "")
        img_alt = section.get("image_alt", heading)

        html_parts.append(f'<div id="section{i+1}" style="margin:50px 0;">')

        # H2: #4285f4 하단 보더
        html_parts.append(f"<h2>{heading}</h2>")

        # 섹션 이미지 (인덱스 2~6)
        img_idx = i + 2
        html_parts.append(img_tag(img_idx, img_alt))

        # 본문
        html_parts.append('<div style="margin:10px 0;">')
        for para in content.split("\n"):
            if para.strip():
                html_parts.append(f"<p>{para.strip()}</p>")
        html_parts.append("</div>")

        # 팁 박스 (blog-template 스타일)
        if tip:
            html_parts.append(
                f'<div class="tip-box">'
                f'<strong>TIP:</strong> <span>{tip}</span>'
                f'</div>'
            )

        html_parts.append("</div>")

    # === 비교표/정리 이미지 ===
    html_parts.append(img_tag(7, f"{target_keyword} 비교 정리"))

    # === 팁/체크리스트 이미지 ===
    html_parts.append(img_tag(8, f"{target_keyword} 팁"))

    # === 결론 ===
    html_parts.append('<div style="margin:50px 0;">')
    html_parts.append("<h2>마무리</h2>")
    html_parts.append('<div style="margin:10px 0;">')
    for para in conclusion.split("\n"):
        if para.strip():
            html_parts.append(f"<p>{para.strip()}</p>")
    html_parts.append("</div></div>")

    # === 마무리 이미지 ===
    html_parts.append(img_tag(9, f"{target_keyword} 마무리"))

    # === 상호작용 유도 CTA (blog-template: 핑크 배경) ===
    if interaction_prompt:
        html_parts.append(
            f'<div class="cta-box">'
            f'<p><strong>{interaction_prompt}</strong></p>'
            f'</div>'
        )

    # === 태그 섹션 (blog-template 스타일) ===
    if tags:
        html_parts.append('<div class="tags-section">')
        html_parts.append('<p><strong>태그:</strong></p>')
        html_parts.append('<div style="margin-top:8px;">')
        for tag in tags:
            html_parts.append(f'<span class="tag">#{tag}</span>')
        html_parts.append("</div></div>")

    # === 글자수 통계 (미리보기 전용) ===
    total_chars = len(introduction)
    total_chars += sum(len(s.get("content", "")) for s in sections)
    total_chars += len(conclusion)
    section_count = len(sections)

    html_parts.append('<div style="margin-top:30px;padding:15px;background:#f0f0f0;'
                      'border-radius:8px;font-size:13px;color:#666;">')
    html_parts.append(f'<strong>C-RANK 체크:</strong> '
                      f'총 {total_chars}자 | 섹션 {section_count}개 | '
                      f'이미지 {len(image_results)}장 | '
                      f'태그 {len(tags)}개')
    if total_chars < 1500:
        html_parts.append(
            ' | <span style="color:#d32f2f;">경고: 1,500자 미만 (C-RANK 최적화 권장)</span>'
        )
    elif total_chars >= 3000:
        html_parts.append(
            ' | <span style="color:#34a853;">우수: 3,000자 이상</span>'
        )
    else:
        html_parts.append(
            ' | <span style="color:#4285f4;">적합: 1,500~3,000자</span>'
        )
    html_parts.append('</div>')

    html_parts.extend(["</div>", "</body>", "</html>"])

    # 파일 저장
    preview_path = Config.OUTPUT_DIR / "preview.html"
    preview_path.write_text("\n".join(html_parts), encoding="utf-8")

    print(f"[미리보기] 저장됨: {preview_path}")
    return preview_path


def open_preview(preview_path: Path):
    """미리보기 HTML을 브라우저에서 엽니다."""
    webbrowser.open(f"file:///{preview_path.as_posix()}")
    print("[미리보기] 브라우저에서 열렸습니다.")
