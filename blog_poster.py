"""네이버 블로그 포스팅 모듈 (blog-template.html + naver-blog-auth 스킬 적용)"""
import html
import time
from pathlib import Path

import requests

from config import Config
from naver_auth import NaverAuth
from image_uploader import ImageUploader


def _build_blog_html(research_data: dict, image_urls: list[str],
                     image_alts: list[str]) -> str:
    """blog-template.html 스타일을 적용한 네이버 블로그 HTML을 생성합니다.

    C-RANK/DIA+ 최적화:
    - 목차 (TOC) 포함
    - #4285f4 블루 악센트 컬러
    - 팁 박스, 비교표, 뉴스 섹션
    - 상호작용 유도 CTA
    - 태그 섹션
    """
    title = research_data.get("title", "")
    introduction = research_data.get("introduction", "")
    sections = research_data.get("sections", [])
    conclusion = research_data.get("conclusion", "")
    tags = research_data.get("tags", [])
    interaction_prompt = research_data.get("interaction_prompt", "")
    meta_description = research_data.get("meta_description", "")

    def esc(text: str) -> str:
        return html.escape(text)

    def img_html(idx: int, alt_text: str = "") -> str:
        if idx < len(image_urls) and image_urls[idx]:
            alt = esc(alt_text or (image_alts[idx] if idx < len(image_alts) else ""))
            return (
                f'<div style="text-align:center;margin:25px 0;">'
                f'<img src="{esc(image_urls[idx])}" alt="{alt}" '
                f'style="max-width:100%;height:auto;border-radius:8px;" />'
                f'</div>'
            )
        return ""

    def format_paragraphs(text: str) -> str:
        paras = []
        for p in text.split("\n"):
            stripped = p.strip()
            if stripped:
                paras.append(f'<p style="margin-bottom:15px;">{esc(stripped)}</p>')
        return "\n".join(paras)

    parts = []

    # === 메인 컨테이너 시작 ===
    parts.append(
        '<div style="font-family:\'Malgun Gothic\',sans-serif;line-height:1.8;color:#333;">'
    )

    # === 목차 (TOC) ===
    if sections:
        parts.append(
            '<div style="background-color:#f8f9fa;padding:20px;margin-bottom:30px;'
            'border-left:4px solid #4285f4;">'
        )
        parts.append('<h3 style="margin-top:0;color:#4285f4;">목차</h3>')
        parts.append('<ol style="margin:10px 0;padding-left:20px;">')
        for i, sec in enumerate(sections):
            heading = esc(sec.get("heading", f"섹션 {i+1}"))
            parts.append(
                f'<li style="margin-bottom:5px;">'
                f'<a href="#section{i+1}" style="color:#333;text-decoration:none;">'
                f'{heading}</a></li>'
            )
        parts.append('</ol></div>')

    # === 인트로 ===
    parts.append('<div style="margin-bottom:40px;">')
    parts.append(format_paragraphs(introduction))
    parts.append('</div>')

    # === 대표 이미지 ===
    parts.append(img_html(0, f"{research_data.get('target_keyword', '')} 대표 이미지"))

    # === 개요 이미지 ===
    parts.append(img_html(1, f"{research_data.get('target_keyword', '')} 핵심 개요"))

    # === 섹션들 (blog-template.html 스타일) ===
    for i, section in enumerate(sections):
        heading = section.get("heading", f"섹션 {i+1}")
        content = section.get("content", "")
        tip = section.get("tip", "")

        # 섹션 컨테이너
        parts.append(f'<div id="section{i+1}" style="margin:50px 0;">')

        # H2 제목: #4285f4 하단 보더
        parts.append(
            f'<h2 style="font-size:24px;color:#222;border-bottom:3px solid #4285f4;'
            f'padding-bottom:10px;margin-bottom:20px;">{esc(heading)}</h2>'
        )

        # 섹션 이미지 (인덱스: 2~6)
        img_idx = i + 2
        if img_idx < len(image_urls):
            alt_text = section.get("image_alt", heading)
            parts.append(img_html(img_idx, alt_text))

        # 본문
        parts.append(format_paragraphs(content))

        # 팁 박스 (blog-template.html: 노란색 배경 + 좌측 보더)
        if tip:
            parts.append(
                '<div style="background-color:#fff3cd;padding:15px;margin:20px 0;'
                'border-left:4px solid #ffc107;border-radius:4px;">'
                f'<strong style="color:#856404;">TIP:</strong> '
                f'<span style="color:#856404;">{esc(tip)}</span>'
                '</div>'
            )

        parts.append('</div>')  # 섹션 닫기

    # === 비교표/정리 이미지 (8번째) ===
    parts.append(img_html(7, f"{research_data.get('target_keyword', '')} 비교 정리"))

    # === 팁/체크리스트 이미지 (9번째) ===
    parts.append(img_html(8, f"{research_data.get('target_keyword', '')} 팁"))

    # === 결론 섹션 ===
    parts.append('<div style="margin:50px 0;">')
    parts.append(
        '<h2 style="font-size:24px;color:#222;border-bottom:3px solid #4285f4;'
        'padding-bottom:10px;margin-bottom:20px;">마무리</h2>'
    )
    parts.append(format_paragraphs(conclusion))
    parts.append('</div>')

    # === 마무리 이미지 (10번째) ===
    parts.append(img_html(9, f"{research_data.get('target_keyword', '')} 마무리"))

    # === 상호작용 유도 CTA (blog-template.html: 핑크 배경) ===
    if interaction_prompt:
        parts.append(
            '<div style="background-color:#fff0f0;padding:20px;margin:30px 0;'
            'border-radius:8px;text-align:center;">'
            f'<p style="font-size:16px;color:#d32f2f;margin:0;">'
            f'<strong>{esc(interaction_prompt)}</strong>'
            f'</p></div>'
        )

    # === 태그 섹션 (blog-template.html 스타일) ===
    if tags:
        tag_html = " ".join(f"#{esc(t)}" for t in tags)
        parts.append(
            '<div style="margin-top:40px;padding:20px;background-color:#f8f9fa;'
            'border-radius:8px;">'
            f'<p style="margin:0;color:#666;">'
            f'<strong>태그:</strong> {tag_html}</p></div>'
        )

    # === 메인 컨테이너 닫기 ===
    parts.append('</div>')

    return "\n".join(parts)


class NaverBlogPoster:
    """네이버 블로그에 API로 글을 게시합니다."""

    WRITE_POST_URL = "https://openapi.naver.com/blog/writePost.json"

    def __init__(self):
        self.auth = NaverAuth()

    def create_html_content(self, research_data: dict, image_urls: list[str]) -> str:
        """조사 결과와 이미지 URL로 blog-template 스타일 HTML 콘텐츠를 생성합니다."""
        image_alts = []
        sections = research_data.get("sections", [])
        target_kw = research_data.get("target_keyword", "")

        # ALT 텍스트 수집: 대표, 개요, 섹션5개, 비교표, 팁, 마무리
        image_alts.append(f"{target_kw} 대표 이미지")
        image_alts.append(f"{target_kw} 핵심 개요")
        for sec in sections:
            image_alts.append(sec.get("image_alt", target_kw))
        image_alts.append(f"{target_kw} 비교 정리")
        image_alts.append(f"{target_kw} 팁")
        image_alts.append(f"{target_kw} 마무리")

        return _build_blog_html(research_data, image_urls, image_alts)

    def post(self, research_data: dict, image_urls: list[str]) -> dict:
        """네이버 블로그에 글을 게시합니다."""
        print("\n[블로그] 네이버 블로그에 글 게시 중...")

        access_token = self.auth.get_access_token()
        title = research_data.get("title", "제목 없음")
        contents = self.create_html_content(research_data, image_urls)

        print(f"[블로그] 제목: {title}")
        print(f"[블로그] 콘텐츠 길이: {len(contents)}자")

        headers = {"Authorization": f"Bearer {access_token}"}
        data = {"title": title, "contents": contents}

        resp = requests.post(self.WRITE_POST_URL, headers=headers, data=data, timeout=30)

        if resp.status_code == 401:
            print("[블로그] 토큰이 만료되었습니다. 재인증 중...")
            if Config.TOKEN_FILE.exists():
                Config.TOKEN_FILE.unlink()
            access_token = self.auth.get_access_token()
            headers["Authorization"] = f"Bearer {access_token}"
            resp = requests.post(self.WRITE_POST_URL, headers=headers, data=data, timeout=30)

        resp.raise_for_status()
        result = resp.json()

        if "message" in result and result["message"] == "success":
            post_url = result.get("result", {}).get("blogUrl", "")
            print(f"[블로그] 게시 완료!")
            if post_url:
                print(f"[블로그] URL: {post_url}")
            return result
        else:
            error_msg = result.get("errorMessage", str(result))
            raise RuntimeError(f"블로그 게시 실패: {error_msg}")

    def post_with_local_images(self, research_data: dict,
                               image_results: list[dict]) -> dict:
        """이미지를 업로드한 후 블로그에 게시합니다."""
        image_paths = [r["path"] for r in image_results]

        if Config.IMGUR_CLIENT_ID:
            uploader = ImageUploader()
            image_urls = uploader.upload_all(image_paths)
        else:
            print("[경고] IMGUR_CLIENT_ID가 설정되지 않았습니다.")
            print("[경고] 이미지 없이 텍스트만 게시합니다.")
            image_urls = [""] * len(image_paths)

        return self.post(research_data, image_urls)


class SeleniumBlogPoster:
    """Selenium을 사용한 네이버 블로그 자동 포스팅 (naver-blog-auth 스킬 적용)"""

    # naver-blog-auth: 블로그 주소
    BLOG_URL = "https://blog.naver.com/workout_sean"
    WRITE_URL = "https://blog.naver.com/workout_sean?Redirect=Write&"

    def __init__(self):
        self._driver = None

    def _init_driver(self):
        """Chrome WebDriver 초기화"""
        from selenium import webdriver
        from selenium.webdriver.chrome.service import Service
        from webdriver_manager.chrome import ChromeDriverManager

        options = webdriver.ChromeOptions()
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)
        options.add_argument("--disable-infobars")
        options.add_argument("--start-maximized")

        service = Service(ChromeDriverManager().install())
        self._driver = webdriver.Chrome(service=service, options=options)
        self._driver.execute_cdp_cmd(
            "Page.addScriptToEvaluateOnNewDocument",
            {"source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"},
        )
        self._driver.implicitly_wait(10)

    def _login(self) -> bool:
        """네이버에 로그인합니다. naver-blog-auth 스킬 워크플로우 적용."""
        from selenium.webdriver.common.by import By

        driver = self._driver

        # naver-blog-auth 1단계: 블로그 접속하여 로그인 상태 확인
        print("[Selenium] 로그인 상태 확인 중...")
        driver.get(self.BLOG_URL)
        time.sleep(3)

        # 로그인 상태 확인 (프로필 영역 존재 여부)
        try:
            driver.find_element(By.CSS_SELECTOR, ".buddy_name, .area_user")
            print("[Selenium] 이미 로그인되어 있습니다.")
            return True
        except Exception:
            pass

        # 로그인 필요
        driver.get("https://nid.naver.com/nidlogin.login")
        time.sleep(2)

        naver_id = Config.NAVER_ID
        naver_pw = Config.NAVER_PW

        if naver_id and naver_pw:
            print("[Selenium] 자동 로그인 시도 중...")
            try:
                # JavaScript로 값 설정 (네이버 send_keys 차단 우회)
                driver.find_element(By.ID, "id").click()
                time.sleep(0.3)
                driver.execute_script(
                    "document.getElementById('id').value = arguments[0];", naver_id
                )
                time.sleep(0.3)

                driver.find_element(By.ID, "pw").click()
                time.sleep(0.3)
                driver.execute_script(
                    "document.getElementById('pw').value = arguments[0];", naver_pw
                )
                time.sleep(0.3)

                # 로그인 버튼 클릭
                driver.find_element(By.ID, "log.login").click()
                time.sleep(3)

                if "nidlogin" not in driver.current_url:
                    print("[Selenium] 자동 로그인 성공!")
                    return True
                else:
                    print("[Selenium] 자동 로그인 실패 (CAPTCHA 또는 2차 인증 필요)")
                    print("[Selenium] 브라우저에서 직접 로그인해주세요.")

            except Exception as e:
                print(f"[Selenium] 자동 로그인 오류: {e}")
                print("[Selenium] 브라우저에서 직접 로그인해주세요.")
        else:
            print("[Selenium] NAVER_ID/NAVER_PW가 설정되지 않았습니다.")
            print("[Selenium] 브라우저에서 직접 로그인해주세요.")

        # 수동 로그인 대기
        print("\n" + "=" * 60)
        print("  브라우저에서 직접 네이버에 로그인해주세요.")
        print("  로그인 완료 후 Enter 키를 눌러주세요.")
        print("=" * 60)
        input("\n[대기] 로그인 완료 후 Enter를 누르세요... ")
        return True

    def _upload_image(self, image_path: Path) -> bool:
        """SmartEditor ONE에 이미지를 업로드합니다."""
        from selenium.webdriver.common.by import By

        driver = self._driver
        try:
            img_btn = driver.find_element(By.CSS_SELECTOR, "button.se-image-toolbar-button")
            img_btn.click()
            time.sleep(1)

            file_input = driver.find_element(By.CSS_SELECTOR, "input[type='file']")
            file_input.send_keys(str(image_path.resolve()))
            time.sleep(2)
            return True
        except Exception:
            return False

    def _enter_text_in_editor(self, text: str):
        """SmartEditor ONE 본문 영역에 텍스트를 입력합니다."""
        from selenium.webdriver.common.keys import Keys

        active = self._driver.switch_to.active_element
        for line in text.split("\n"):
            stripped = line.strip()
            if stripped:
                active.send_keys(stripped)
                active.send_keys(Keys.ENTER)
            else:
                active.send_keys(Keys.ENTER)
            time.sleep(0.1)

    def _click_publish_and_confirm(self, research_data: dict) -> bool:
        """naver-blog-auth 스킬: 발행 버튼 → 설정 확인 → 최종 발행

        워크플로우:
        4단계: 상단 발행 버튼 클릭 → 발행 설정 팝업
        5단계: 설정 확인 (카테고리, 공개, 태그 등)
        6단계: 최종 발행 버튼 (button.confirm_btn__WEaBq)
        """
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC

        driver = self._driver
        wait = WebDriverWait(driver, 15)

        try:
            # 4단계: 상단 초록색 "발행" 버튼 클릭
            print("[Selenium] 상단 발행 버튼 클릭 중...")
            publish_btn_selectors = [
                "button.publish_btn__Y5M08",
                "button[data-testid='seOnePublishTopBtn']",
                "button.btn_publish",
                "//button[contains(text(), '발행')]",
            ]

            clicked = False
            for selector in publish_btn_selectors:
                try:
                    if selector.startswith("//"):
                        btn = driver.find_element(By.XPATH, selector)
                    else:
                        btn = driver.find_element(By.CSS_SELECTOR, selector)
                    btn.click()
                    clicked = True
                    break
                except Exception:
                    continue

            if not clicked:
                print("[Selenium] 발행 버튼을 찾을 수 없습니다.")
                return False

            time.sleep(2)

            # 5단계: 발행 설정 팝업에서 태그 입력
            tags = research_data.get("tags", [])
            if tags:
                try:
                    tag_input_selectors = [
                        "input.tag_input__nMKXx",
                        "input[placeholder*='태그']",
                        ".tag_area input",
                    ]
                    for selector in tag_input_selectors:
                        try:
                            tag_input = driver.find_element(By.CSS_SELECTOR, selector)
                            for tag in tags[:10]:
                                tag_input.clear()
                                tag_input.send_keys(tag)
                                from selenium.webdriver.common.keys import Keys
                                tag_input.send_keys(Keys.ENTER)
                                time.sleep(0.3)
                            print(f"[Selenium] 태그 {len(tags[:10])}개 입력 완료")
                            break
                        except Exception:
                            continue
                except Exception:
                    print("[Selenium] 태그 입력 건너뜀")

            time.sleep(1)

            # 6단계: 최종 발행 버튼 (naver-blog-auth: button.confirm_btn__WEaBq)
            print("[Selenium] 최종 발행 버튼 클릭 중...")
            final_btn_selectors = [
                "button.confirm_btn__WEaBq",
                "button[data-testid='seOnePublishBtn']",
                "button[data-click-area='tpb*i.publish']",
            ]

            for selector in final_btn_selectors:
                try:
                    final_btn = wait.until(
                        EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                    )
                    final_btn.click()
                    print("[Selenium] 최종 발행 완료!")
                    time.sleep(3)

                    # 7단계: 발행 완료 확인
                    current_url = driver.current_url
                    if "workout_sean" in current_url and "Redirect" not in current_url:
                        print(f"[Selenium] 발행 성공! URL: {current_url}")
                        return True
                    return True
                except Exception:
                    continue

            print("[Selenium] 최종 발행 버튼을 찾을 수 없습니다.")
            return False

        except Exception as e:
            print(f"[Selenium] 발행 프로세스 오류: {e}")
            return False

    def post(self, research_data: dict, image_results: list[dict]) -> bool:
        """Selenium으로 네이버 블로그에 글을 게시합니다.
        naver-blog-auth 스킬의 전체 워크플로우를 적용합니다."""
        from selenium.webdriver.common.by import By
        from selenium.webdriver.common.keys import Keys
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC

        image_paths = [r["path"] for r in image_results]

        print("\n[Selenium] 브라우저 기반 블로그 포스팅 시작...")

        try:
            self._init_driver()
            driver = self._driver

            # 1단계: 로그인
            self._login()

            # 2단계: 블로그 글쓰기 페이지로 이동 (naver-blog-auth: Write URL)
            print(f"[Selenium] 글쓰기 페이지로 이동: {self.WRITE_URL}")
            driver.get(self.WRITE_URL)
            time.sleep(5)

            wait = WebDriverWait(driver, 30)

            # 3단계: 제목 입력
            title = research_data.get("title", "")
            print(f"[Selenium] 제목 입력 중: {title[:30]}...")
            try:
                title_area = wait.until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, ".se-title-text"))
                )
                title_area.click()
                time.sleep(0.5)
                active = driver.switch_to.active_element
                active.send_keys(title)
                time.sleep(0.5)
            except Exception as e:
                print(f"[Selenium] 제목 입력 실패: {e}")
                input("[대기] 수동으로 제목 입력 후 Enter를 누르세요... ")

            # 본문 입력
            print("[Selenium] 본문 입력 중...")
            try:
                content_area = wait.until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, ".se-content"))
                )
                content_area.click()
                time.sleep(0.5)

                # 이미지 1: 대표 썸네일
                if image_paths:
                    print("  이미지 1 (대표 썸네일) 업로드 시도...")
                    self._upload_image(image_paths[0])

                # 도입부
                self._enter_text_in_editor(research_data.get("introduction", ""))
                time.sleep(0.3)

                # 이미지 2: 핵심 개요
                if len(image_paths) > 1:
                    print("  이미지 2 (핵심 개요) 업로드 시도...")
                    self._upload_image(image_paths[1])

                # 섹션별 입력
                sections = research_data.get("sections", [])
                for i, section in enumerate(sections):
                    heading = section.get("heading", "")
                    content = section.get("content", "")
                    tip = section.get("tip", "")

                    active = driver.switch_to.active_element
                    active.send_keys(Keys.ENTER)
                    active.send_keys(heading)
                    active.send_keys(Keys.ENTER)
                    active.send_keys(Keys.ENTER)
                    time.sleep(0.2)

                    # 섹션 이미지 (인덱스 2~6)
                    img_idx = i + 2
                    if img_idx < len(image_paths) and img_idx < 7:
                        print(f"  이미지 {img_idx + 1} (섹션 {i + 1}) 업로드 시도...")
                        self._upload_image(image_paths[img_idx])

                    self._enter_text_in_editor(content)

                    # 팁 입력
                    if tip:
                        active = driver.switch_to.active_element
                        active.send_keys(Keys.ENTER)
                        active.send_keys(f"TIP: {tip}")
                        active.send_keys(Keys.ENTER)

                    time.sleep(0.2)

                # 이미지 8: 비교표/정리
                if len(image_paths) > 7:
                    print("  이미지 8 (비교표/정리) 업로드 시도...")
                    self._upload_image(image_paths[7])

                # 이미지 9: 팁/체크리스트
                if len(image_paths) > 8:
                    print("  이미지 9 (팁/체크리스트) 업로드 시도...")
                    self._upload_image(image_paths[8])

                # 결론
                active = driver.switch_to.active_element
                active.send_keys(Keys.ENTER)
                active.send_keys("마무리")
                active.send_keys(Keys.ENTER)
                active.send_keys(Keys.ENTER)
                self._enter_text_in_editor(research_data.get("conclusion", ""))

                # 이미지 10: 마무리
                if len(image_paths) > 9:
                    print("  이미지 10 (마무리) 업로드 시도...")
                    self._upload_image(image_paths[9])

                # 상호작용 유도
                interaction = research_data.get("interaction_prompt", "")
                if interaction:
                    active = driver.switch_to.active_element
                    active.send_keys(Keys.ENTER)
                    active.send_keys(Keys.ENTER)
                    active.send_keys(interaction)

                print("[Selenium] 본문 입력 완료!")

            except Exception as e:
                print(f"[Selenium] 본문 입력 중 오류: {e}")

            # 이미지 위치 안내
            if image_paths:
                print(f"\n[Selenium] 이미지 저장 위치: {image_paths[0].parent}")

            # 발행 방식 선택
            print("\n" + "=" * 60)
            print("  글 내용을 확인해주세요.")
            print("  1) 자동 발행 (Enter)")
            print("  2) 수동 발행 (m 입력 후 Enter)")
            print("=" * 60)
            choice = input("\n[선택] 발행 방식: ").strip().lower()

            if choice == "m":
                print("  수동 발행 모드: '발행' 버튼을 직접 클릭해주세요.")
                input("[대기] 발행 완료 후 Enter를 누르세요... ")
            else:
                # naver-blog-auth 스킬: 자동 발행 플로우
                success = self._click_publish_and_confirm(research_data)
                if not success:
                    print("[Selenium] 자동 발행 실패. 수동으로 발행해주세요.")
                    input("[대기] 발행 완료 후 Enter를 누르세요... ")

            print("[Selenium] 포스팅 완료!")
            return True

        except Exception as e:
            print(f"[Selenium] 오류 발생: {e}")
            return False

        finally:
            if self._driver:
                self._driver.quit()
