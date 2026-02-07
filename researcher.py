"""Claude API를 사용한 주제 조사 모듈 (C-RANK/DIA+ 스킬 통합)"""
import json
import anthropic
from config import Config


RESEARCH_PROMPT = """당신은 네이버 블로그 SEO 전문가이자 C-RANK/DIA+ 알고리즘 최적화 전문 블로그 작가입니다.

주어진 키워드에 대해 네이버 블로그에 게시할 SEO 최적화된 고품질 글을 작성해주세요.

키워드: {keyword}

## 필수 적용 사항 (C-RANK & DIA+ 알고리즘 최적화)

### C-RANK 요구사항
- 최소 1,500~3,000자 독창적 내용
- 개인 경험/의견 30% 이상 포함 (직접 경험한 것처럼 자연스럽게)
- 구체적 사례, 수치, 데이터 포함
- 3-4줄마다 줄바꿈으로 가독성 확보
- 소제목 5개 이상으로 구조화

### DIA+ 요구사항
- 타겟 키워드를 제목 앞쪽에 배치
- 첫 문단에 타겟 키워드 자연스럽게 포함
- 본문 키워드 밀도 1-2% 유지
- LSI(연관) 키워드 5-10개를 본문에 자연스럽게 배치
- 검색 의도(정보성/거래성/네비게이션)에 맞는 콘텐츠 구조

다음 JSON 형식으로 정확히 응답해주세요 (JSON만 출력, 다른 텍스트 없이):
{{
    "title": "블로그 글 제목 (35자 이내, 타겟 키워드 앞쪽 배치, 숫자/특수문자 활용)",
    "search_intent": "정보성|거래성|네비게이션 중 하나",
    "target_keyword": "메인 타겟 키워드",
    "lsi_keywords": ["LSI키워드1", "LSI키워드2", "LSI키워드3", "LSI키워드4", "LSI키워드5", "LSI키워드6", "LSI키워드7"],
    "meta_description": "글 요약 (150자 이내, 검색 노출용)",
    "introduction": "도입부 (150-200자, 첫 문장에 타겟 키워드 포함, 독자 공감 유도, 글의 방향 제시)",
    "sections": [
        {{
            "heading": "소제목 (키워드 포함, 이모지 활용)",
            "content": "본문 내용 (500-800자, 구체적 정보, 개인 경험 30% 이상, 3-4줄마다 줄바꿈\\n\\n으로 구분, LSI 키워드 자연스럽게 포함)",
            "image_description": "이 섹션에 어울리는 이미지 상세 설명 (영어, 40단어 이상)",
            "image_alt": "이미지 ALT 텍스트 (10-15자, 키워드 포함)",
            "tip": "유용한 팁 한 줄 (없으면 빈 문자열)"
        }}
    ],
    "conclusion": "결론 (150-200자, 타겟 키워드로 전체 요약, 실천 제안, 긍정적 마무리)",
    "interaction_prompt": "상호작용 유도 문구 (댓글/공감 유도 질문)",
    "tags": ["메인키워드", "연관1", "연관2", "연관3", "연관4", "지역/시기1", "지역/시기2"],
    "category_recommendation": "추천 블로그 카테고리",
    "best_upload_time": "최적 업로드 시간 추천",
    "news_search_queries": ["뉴스 검색어1", "뉴스 검색어2"],
    "image_themes": [
        "대표 썸네일 이미지 주제 (영어 프롬프트 설명)",
        "핵심 개요 인포그래픽 주제",
        "섹션1 이미지 주제",
        "섹션2 이미지 주제",
        "섹션3 이미지 주제",
        "섹션4 이미지 주제",
        "섹션5 이미지 주제",
        "비교표/정리 이미지 주제",
        "팁/체크리스트 이미지 주제",
        "마무리 분위기 이미지 주제"
    ],
    "image_style": {{
        "color_scheme": "추천 색상 (예: warm orange and brown / blue and gold)",
        "mood": "분위기 (예: cozy, professional, vibrant)",
        "category": "맛집|여행|육아|재테크|IT|건강|일반 중 하나"
    }}
}}

요구사항:
1. sections는 정확히 5개 작성 (인트로+5섹션+결론 = 총 1,500-3,000자 목표)
2. 각 섹션 content는 반드시 500-800자 (\\n\\n으로 문단 구분)
3. 개인 경험을 자연스럽게 녹여내기 ("제가 직접 해봤는데...", "실제로 사용해보니..." 등)
4. LSI 키워드 7개를 sections 전체에 자연스럽게 분산 배치
5. image_themes는 정확히 10개 (영어로, Gemini 이미지 생성 프롬프트용)
6. tags는 5-10개 (메인1 + 연관3-4 + 지역/시기2-3)
7. 비교표, 체크리스트, FAQ 등 구조화된 정보 적극 활용
"""


def research_topic(keyword: str) -> dict:
    """키워드에 대해 Claude를 사용하여 C-RANK/DIA+ 최적화 블로그 콘텐츠를 생성합니다."""
    print(f"\n[조사] '{keyword}' 주제를 Claude Opus로 조사 중...")
    print("[조사] C-RANK/DIA+ 알고리즘 최적화 적용 중...")

    client = anthropic.Anthropic(api_key=Config.ANTHROPIC_API_KEY)

    message = client.messages.create(
        model="claude-opus-4-20250514",
        max_tokens=8192,
        messages=[
            {
                "role": "user",
                "content": RESEARCH_PROMPT.format(keyword=keyword),
            }
        ],
    )

    response_text = message.content[0].text.strip()

    # JSON 파싱 (코드 블록 감싸기 처리)
    if response_text.startswith("```"):
        lines = response_text.split("\n")
        response_text = "\n".join(lines[1:-1])

    try:
        result = json.loads(response_text)
    except json.JSONDecodeError as e:
        print(f"[오류] JSON 파싱 실패: {e}")
        print(f"[디버그] 응답 원문:\n{response_text[:500]}")
        raise

    # 결과 검증
    required_keys = ["title", "introduction", "sections", "conclusion", "tags", "image_themes"]
    for key in required_keys:
        if key not in result:
            raise ValueError(f"조사 결과에 '{key}' 필드가 없습니다.")

    # 글자수 검증
    total_chars = len(result.get("introduction", ""))
    total_chars += sum(len(s.get("content", "")) for s in result.get("sections", []))
    total_chars += len(result.get("conclusion", ""))

    print(f"[조사] 완료!")
    print(f"  제목: {result['title']}")
    print(f"  검색 의도: {result.get('search_intent', 'N/A')}")
    print(f"  타겟 키워드: {result.get('target_keyword', keyword)}")
    print(f"  LSI 키워드: {', '.join(result.get('lsi_keywords', []))}")
    print(f"  섹션: {len(result.get('sections', []))}개")
    print(f"  총 글자수: 약 {total_chars}자")
    print(f"  태그: {', '.join(result.get('tags', []))}")
    print(f"  추천 카테고리: {result.get('category_recommendation', 'N/A')}")
    print(f"  최적 업로드 시간: {result.get('best_upload_time', 'N/A')}")

    if total_chars < 1500:
        print(f"  [경고] 글자수가 1,500자 미만입니다. C-RANK 최적화를 위해 1,500자 이상을 권장합니다.")

    return result
