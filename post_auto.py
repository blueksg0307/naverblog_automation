"""네이버 블로그 완전 자동 게시 스크립트 (input() 없이 자동 실행)"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from config import Config
from image_generator import _build_prompts, _safe_filename

# Selenium imports
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager


def create_driver():
    """Chrome 드라이버 생성"""
    options = webdriver.ChromeOptions()
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    options.add_argument("--disable-infobars")
    options.add_argument("--start-maximized")

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.execute_cdp_cmd(
        "Page.addScriptToEvaluateOnNewDocument",
        {"source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"},
    )
    driver.implicitly_wait(10)
    return driver


def login(driver):
    """네이버 로그인"""
    print("[1] 네이버 로그인 중...")

    # 블로그 접속하여 로그인 상태 확인
    driver.get("https://blog.naver.com/workout_sean")
    time.sleep(3)

    try:
        driver.find_element(By.CSS_SELECTOR, ".buddy_name, .area_user")
        print("  이미 로그인되어 있습니다.")
        return True
    except Exception:
        pass

    # 로그인 페이지
    driver.get("https://nid.naver.com/nidlogin.login")
    time.sleep(2)

    naver_id = Config.NAVER_ID
    naver_pw = Config.NAVER_PW

    if not naver_id or not naver_pw:
        print("  [오류] NAVER_ID/NAVER_PW가 설정되지 않았습니다.")
        return False

    try:
        # JavaScript 값 설정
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
        time.sleep(0.5)

        # 로그인 버튼
        driver.find_element(By.ID, "log.login").click()
        time.sleep(4)

        if "nidlogin" not in driver.current_url:
            print("  로그인 성공!")
            return True
        else:
            print("  로그인 실패 (CAPTCHA 또는 2차 인증)")
            print("  30초 내에 브라우저에서 수동 로그인해주세요...")
            for i in range(30):
                time.sleep(1)
                if "nidlogin" not in driver.current_url:
                    print("  수동 로그인 감지됨!")
                    return True
            return False

    except Exception as e:
        print(f"  로그인 오류: {e}")
        return False


def write_blog_post(driver, research_data, image_paths):
    """SmartEditor ONE에서 글 작성"""
    print("\n[2] 글쓰기 페이지 진입...")

    write_url = "https://blog.naver.com/workout_sean?Redirect=Write&"
    driver.get(write_url)
    time.sleep(6)

    wait = WebDriverWait(driver, 20)

    # === 제목 입력 ===
    title = research_data.get("title", "")
    print(f"[3] 제목 입력: {title[:40]}...")

    try:
        # SmartEditor ONE 제목 영역 - 여러 셀렉터 시도
        title_selectors = [
            ".se-title-text .se-text-paragraph",
            ".se-title-text",
            "[contenteditable='true'][data-placeholder]",
            ".se-documentTitle .se-text-paragraph",
        ]

        title_el = None
        for sel in title_selectors:
            try:
                title_el = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, sel)))
                title_el.click()
                time.sleep(0.5)
                break
            except Exception:
                continue

        if title_el:
            # ActionChains 사용하여 입력
            from selenium.webdriver.common.action_chains import ActionChains
            actions = ActionChains(driver)
            actions.click(title_el).send_keys(title).perform()
            time.sleep(0.5)
            print("  제목 입력 완료!")
        else:
            # JavaScript로 직접 입력 시도
            print("  CSS 셀렉터 실패 -> JavaScript로 시도...")
            driver.execute_script("""
                var titleEl = document.querySelector('.se-title-text .se-text-paragraph');
                if (!titleEl) titleEl = document.querySelector('.se-title-text');
                if (titleEl) {
                    titleEl.focus();
                    titleEl.textContent = arguments[0];
                    titleEl.dispatchEvent(new Event('input', {bubbles: true}));
                }
            """, title)
            time.sleep(0.5)
            print("  JavaScript로 제목 입력 완료!")

    except Exception as e:
        print(f"  제목 입력 실패: {e}")

    # === 본문 입력 ===
    print("\n[4] 본문 입력 중...")

    try:
        # 본문 영역 클릭
        content_selectors = [
            ".se-content .se-text-paragraph",
            ".se-content",
            ".se-component-content",
        ]

        content_el = None
        for sel in content_selectors:
            try:
                content_el = driver.find_element(By.CSS_SELECTOR, sel)
                content_el.click()
                time.sleep(0.5)
                break
            except Exception:
                continue

        if not content_el:
            # Tab으로 본문 영역 이동
            from selenium.webdriver.common.action_chains import ActionChains
            ActionChains(driver).send_keys(Keys.TAB).perform()
            time.sleep(0.5)

        active = driver.switch_to.active_element

        # 이미지 업로드 함수
        def upload_image(img_path):
            try:
                # 이미지 버튼 찾기
                img_btn_selectors = [
                    "button.se-image-toolbar-button",
                    "button[data-name='image']",
                    ".se-toolbar button[data-command='image']",
                ]
                for sel in img_btn_selectors:
                    try:
                        btn = driver.find_element(By.CSS_SELECTOR, sel)
                        btn.click()
                        time.sleep(1)

                        file_input = driver.find_element(By.CSS_SELECTOR, "input[type='file']")
                        file_input.send_keys(str(img_path.resolve()))
                        time.sleep(3)
                        return True
                    except Exception:
                        continue
                return False
            except Exception:
                return False

        # 텍스트 입력 함수
        def type_text(text):
            active = driver.switch_to.active_element
            for line in text.split("\n"):
                stripped = line.strip()
                if stripped:
                    active.send_keys(stripped)
                active.send_keys(Keys.ENTER)
                time.sleep(0.05)

        # --- 대표 이미지 ---
        if image_paths:
            print("  이미지 1 (대표 썸네일) 업로드...")
            upload_image(image_paths[0])

        # --- 도입부 ---
        print("  도입부 입력...")
        type_text(research_data.get("introduction", ""))
        time.sleep(0.3)

        # --- 개요 이미지 ---
        if len(image_paths) > 1:
            print("  이미지 2 (핵심 개요) 업로드...")
            upload_image(image_paths[1])

        # --- 섹션별 입력 ---
        sections = research_data.get("sections", [])
        for i, section in enumerate(sections):
            heading = section.get("heading", "")
            content = section.get("content", "")
            tip = section.get("tip", "")

            print(f"  섹션 {i+1}: {heading[:25]}...")

            active = driver.switch_to.active_element
            active.send_keys(Keys.ENTER)
            active.send_keys(Keys.ENTER)
            active.send_keys(heading)
            active.send_keys(Keys.ENTER)
            active.send_keys(Keys.ENTER)
            time.sleep(0.2)

            # 섹션 이미지
            img_idx = i + 2
            if img_idx < len(image_paths) and img_idx < 7:
                print(f"  이미지 {img_idx+1} (섹션 {i+1}) 업로드...")
                upload_image(image_paths[img_idx])

            type_text(content)

            if tip:
                active = driver.switch_to.active_element
                active.send_keys(Keys.ENTER)
                active.send_keys(f"TIP: {tip}")
                active.send_keys(Keys.ENTER)

            time.sleep(0.2)

        # --- 비교표/팁 이미지 ---
        if len(image_paths) > 7:
            print("  이미지 8 (비교표) 업로드...")
            upload_image(image_paths[7])

        if len(image_paths) > 8:
            print("  이미지 9 (팁) 업로드...")
            upload_image(image_paths[8])

        # --- 결론 ---
        print("  결론 입력...")
        active = driver.switch_to.active_element
        active.send_keys(Keys.ENTER)
        active.send_keys(Keys.ENTER)
        active.send_keys("마무리")
        active.send_keys(Keys.ENTER)
        active.send_keys(Keys.ENTER)
        type_text(research_data.get("conclusion", ""))

        # --- 마무리 이미지 ---
        if len(image_paths) > 9:
            print("  이미지 10 (마무리) 업로드...")
            upload_image(image_paths[9])

        # --- 상호작용 유도 ---
        interaction = research_data.get("interaction_prompt", "")
        if interaction:
            active = driver.switch_to.active_element
            active.send_keys(Keys.ENTER)
            active.send_keys(Keys.ENTER)
            active.send_keys(interaction)

        print("  본문 입력 완료!")

    except Exception as e:
        print(f"  본문 입력 오류: {e}")

    return True


def publish_post(driver, research_data):
    """발행 처리"""
    print("\n[5] 발행 처리 중...")

    wait = WebDriverWait(driver, 15)

    try:
        # 상단 발행 버튼 클릭
        publish_selectors = [
            "button.publish_btn__Y5M08",
            "button[data-testid='seOnePublishTopBtn']",
            "button.btn_publish",
        ]

        for sel in publish_selectors:
            try:
                btn = driver.find_element(By.CSS_SELECTOR, sel)
                btn.click()
                print("  상단 발행 버튼 클릭!")
                break
            except Exception:
                continue
        else:
            # XPath fallback
            try:
                btn = driver.find_element(By.XPATH, "//button[contains(text(), '발행')]")
                btn.click()
                print("  상단 발행 버튼 클릭 (XPath)!")
            except Exception:
                print("  발행 버튼을 찾을 수 없습니다.")
                return False

        time.sleep(2)

        # 태그 입력
        tags = research_data.get("tags", [])
        if tags:
            try:
                tag_selectors = [
                    "input.tag_input__nMKXx",
                    "input[placeholder*='태그']",
                    ".tag_area input",
                ]
                for sel in tag_selectors:
                    try:
                        tag_input = driver.find_element(By.CSS_SELECTOR, sel)
                        for tag in tags[:10]:
                            tag_input.clear()
                            tag_input.send_keys(tag)
                            tag_input.send_keys(Keys.ENTER)
                            time.sleep(0.3)
                        print(f"  태그 {len(tags[:10])}개 입력 완료!")
                        break
                    except Exception:
                        continue
            except Exception:
                print("  태그 입력 건너뜀")

        time.sleep(1)

        # 최종 발행 버튼
        final_selectors = [
            "button.confirm_btn__WEaBq",
            "button[data-testid='seOnePublishBtn']",
            "button[data-click-area='tpb*i.publish']",
        ]

        for sel in final_selectors:
            try:
                final_btn = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, sel)))
                final_btn.click()
                print("  최종 발행 버튼 클릭!")
                time.sleep(4)

                current_url = driver.current_url
                if "workout_sean" in current_url and "Redirect" not in current_url:
                    print(f"  발행 성공! URL: {current_url}")
                    return True
                return True
            except Exception:
                continue

        print("  최종 발행 버튼을 찾을 수 없습니다.")
        print("  브라우저에서 수동으로 발행해주세요.")
        print("  60초 대기 중...")
        time.sleep(60)
        return True

    except Exception as e:
        print(f"  발행 오류: {e}")
        return False


def main():
    keyword = "오늘 날씨"

    # Research 데이터 로드
    cache_path = Config.OUTPUT_DIR / "오늘_날씨_research.json"
    with open(cache_path, "r", encoding="utf-8") as f:
        research_data = json.load(f)

    print(f"=" * 50)
    print(f"  네이버 블로그 자동 게시")
    print(f"  제목: {research_data['title']}")
    print(f"=" * 50)

    # 이미지 경로 복원
    target_keyword = research_data.get("target_keyword", keyword)
    safe_keyword = _safe_filename(target_keyword)
    img_dir = Config.OUTPUT_DIR / safe_keyword

    prompts = _build_prompts(research_data, keyword)
    image_paths = [img_dir / item["filename"] for item in prompts]

    existing = sum(1 for p in image_paths if p.exists())
    print(f"  이미지: {existing}/{len(image_paths)}장 준비됨")

    # 브라우저 시작
    driver = create_driver()

    try:
        # 로그인
        if not login(driver):
            print("로그인 실패!")
            return

        # 글 작성
        write_blog_post(driver, research_data, image_paths)

        # 발행
        publish_post(driver, research_data)

        print(f"\n{'=' * 50}")
        print("  작업 완료!")
        print(f"{'=' * 50}")

        # 결과 확인을 위해 잠시 대기
        time.sleep(10)

    except Exception as e:
        print(f"오류: {e}")

    finally:
        driver.quit()
        print("브라우저 종료됨.")


if __name__ == "__main__":
    main()
