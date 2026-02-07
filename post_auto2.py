"""네이버 블로그 완전 자동 게시 v2 - 발행 버튼 개선, 브라우저 유지"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from config import Config
from image_generator import _build_prompts, _safe_filename

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager


def create_driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    options.add_argument("--disable-infobars")
    options.add_argument("--start-maximized")
    # 브라우저가 스크립트 종료 후에도 남아있도록 설정
    options.add_experimental_option("detach", True)

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.execute_cdp_cmd(
        "Page.addScriptToEvaluateOnNewDocument",
        {"source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"},
    )
    driver.implicitly_wait(10)
    return driver


def login(driver):
    print("[1] 네이버 로그인...")
    driver.get("https://blog.naver.com/workout_sean")
    time.sleep(3)

    try:
        driver.find_element(By.CSS_SELECTOR, ".buddy_name, .area_user")
        print("  이미 로그인됨")
        return True
    except Exception:
        pass

    driver.get("https://nid.naver.com/nidlogin.login")
    time.sleep(2)

    try:
        driver.find_element(By.ID, "id").click()
        time.sleep(0.3)
        driver.execute_script(
            "document.getElementById('id').value = arguments[0];", Config.NAVER_ID
        )
        time.sleep(0.3)
        driver.find_element(By.ID, "pw").click()
        time.sleep(0.3)
        driver.execute_script(
            "document.getElementById('pw').value = arguments[0];", Config.NAVER_PW
        )
        time.sleep(0.5)
        driver.find_element(By.ID, "log.login").click()
        time.sleep(4)

        if "nidlogin" not in driver.current_url:
            print("  로그인 성공!")
            return True
        else:
            print("  CAPTCHA 대기... 30초")
            for i in range(30):
                time.sleep(1)
                if "nidlogin" not in driver.current_url:
                    return True
            return False
    except Exception as e:
        print(f"  로그인 오류: {e}")
        return False


def type_text(driver, text):
    active = driver.switch_to.active_element
    for line in text.split("\n"):
        stripped = line.strip()
        if stripped:
            active.send_keys(stripped)
        active.send_keys(Keys.ENTER)
        time.sleep(0.05)


def upload_image(driver, img_path):
    try:
        selectors = [
            "button.se-image-toolbar-button",
            "button[data-name='image']",
        ]
        for sel in selectors:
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


def write_post(driver, research_data, image_paths):
    print("\n[2] 글쓰기 페이지 진입...")
    driver.get("https://blog.naver.com/workout_sean?Redirect=Write&")
    time.sleep(7)

    title = research_data.get("title", "")
    print(f"[3] 제목 입력: {title[:40]}...")

    # 제목 입력 (JavaScript)
    driver.execute_script("""
        var el = document.querySelector('.se-title-text .se-text-paragraph');
        if (!el) el = document.querySelector('.se-title-text');
        if (el) {
            el.focus();
            el.textContent = arguments[0];
            el.dispatchEvent(new Event('input', {bubbles: true}));
        }
    """, title)
    time.sleep(1)
    print("  제목 입력 완료!")

    # 본문 영역 클릭
    print("\n[4] 본문 입력...")
    try:
        content_el = driver.find_element(By.CSS_SELECTOR, ".se-content .se-text-paragraph")
        content_el.click()
    except Exception:
        try:
            content_el = driver.find_element(By.CSS_SELECTOR, ".se-content")
            content_el.click()
        except Exception:
            ActionChains(driver).send_keys(Keys.TAB).perform()
    time.sleep(0.5)

    # 이미지1 + 도입부
    if image_paths:
        print("  이미지 1 업로드...")
        upload_image(driver, image_paths[0])

    print("  도입부...")
    type_text(driver, research_data.get("introduction", ""))
    time.sleep(0.3)

    if len(image_paths) > 1:
        print("  이미지 2 업로드...")
        upload_image(driver, image_paths[1])

    # 섹션
    for i, section in enumerate(research_data.get("sections", [])):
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

        img_idx = i + 2
        if img_idx < len(image_paths) and img_idx < 7:
            print(f"  이미지 {img_idx+1} 업로드...")
            upload_image(driver, image_paths[img_idx])

        type_text(driver, content)

        if tip:
            active = driver.switch_to.active_element
            active.send_keys(Keys.ENTER)
            active.send_keys(f"TIP: {tip}")
            active.send_keys(Keys.ENTER)
        time.sleep(0.2)

    # 추가 이미지
    for idx in [7, 8]:
        if idx < len(image_paths):
            print(f"  이미지 {idx+1} 업로드...")
            upload_image(driver, image_paths[idx])

    # 결론
    print("  결론...")
    active = driver.switch_to.active_element
    active.send_keys(Keys.ENTER)
    active.send_keys(Keys.ENTER)
    active.send_keys("마무리")
    active.send_keys(Keys.ENTER)
    active.send_keys(Keys.ENTER)
    type_text(driver, research_data.get("conclusion", ""))

    if len(image_paths) > 9:
        print("  이미지 10 업로드...")
        upload_image(driver, image_paths[9])

    # 상호작용
    interaction = research_data.get("interaction_prompt", "")
    if interaction:
        active = driver.switch_to.active_element
        active.send_keys(Keys.ENTER)
        active.send_keys(Keys.ENTER)
        active.send_keys(interaction)

    print("  본문 입력 완료!")
    return True


def publish(driver, research_data):
    print("\n[5] 발행...")
    time.sleep(2)

    # 모든 버튼을 JavaScript로 검색
    found = driver.execute_script("""
        // 상단 발행 버튼 찾기
        var buttons = document.querySelectorAll('button');
        for (var i = 0; i < buttons.length; i++) {
            var text = buttons[i].textContent.trim();
            if (text === '발행' || text.indexOf('발행') >= 0) {
                console.log('Found publish button:', text, buttons[i].className);
                return {
                    text: text,
                    className: buttons[i].className,
                    index: i
                };
            }
        }
        return null;
    """)

    if found:
        print(f"  발행 버튼 발견: '{found['text']}' (class: {found['className']})")

        # 발견된 인덱스로 클릭
        driver.execute_script("""
            var buttons = document.querySelectorAll('button');
            buttons[arguments[0]].click();
        """, found['index'])
        time.sleep(3)

        # 태그 입력
        tags = research_data.get("tags", [])
        if tags:
            try:
                tag_inputs = driver.find_elements(By.CSS_SELECTOR, "input[type='text']")
                for inp in tag_inputs:
                    placeholder = inp.get_attribute("placeholder") or ""
                    if "태그" in placeholder or "tag" in placeholder.lower():
                        for tag in tags[:10]:
                            inp.clear()
                            inp.send_keys(tag)
                            inp.send_keys(Keys.ENTER)
                            time.sleep(0.3)
                        print(f"  태그 {len(tags[:10])}개 입력!")
                        break
            except Exception:
                print("  태그 입력 건너뜀")

        time.sleep(1)

        # 최종 발행 버튼 (팝업 내)
        final_found = driver.execute_script("""
            var buttons = document.querySelectorAll('button');
            var candidates = [];
            for (var i = 0; i < buttons.length; i++) {
                var text = buttons[i].textContent.trim();
                var cls = buttons[i].className;
                if ((text === '발행' || text.indexOf('발행') >= 0) &&
                    (cls.indexOf('confirm') >= 0 ||
                     buttons[i].getAttribute('data-testid') === 'seOnePublishBtn' ||
                     buttons[i].getAttribute('data-click-area'))) {
                    return {index: i, text: text, className: cls};
                }
            }
            // Fallback: 두 번째 발행 버튼 (첫 번째는 이미 클릭함)
            var publishBtns = [];
            for (var i = 0; i < buttons.length; i++) {
                if (buttons[i].textContent.trim().indexOf('발행') >= 0) {
                    publishBtns.push({index: i, text: buttons[i].textContent.trim()});
                }
            }
            if (publishBtns.length >= 2) return publishBtns[publishBtns.length - 1];
            return null;
        """)

        if final_found:
            print(f"  최종 발행 버튼: '{final_found['text']}'")
            driver.execute_script("""
                var buttons = document.querySelectorAll('button');
                buttons[arguments[0]].click();
            """, final_found['index'])
            time.sleep(5)

            url = driver.current_url
            if "workout_sean" in url and "Redirect" not in url:
                print(f"  발행 성공! {url}")
                return True
            print(f"  발행 클릭 완료 (URL: {url})")
            return True
        else:
            print("  최종 발행 버튼 미발견")
    else:
        print("  발행 버튼을 찾을 수 없음")

    print("\n  브라우저가 열려있습니다. 수동으로 발행 버튼을 클릭해주세요.")
    return False


def main():
    keyword = "오늘 날씨"

    cache_path = Config.OUTPUT_DIR / "오늘_날씨_research.json"
    with open(cache_path, "r", encoding="utf-8") as f:
        research_data = json.load(f)

    print(f"제목: {research_data['title']}")

    # 이미지 경로
    target_keyword = research_data.get("target_keyword", keyword)
    safe_keyword = _safe_filename(target_keyword)
    img_dir = Config.OUTPUT_DIR / safe_keyword
    prompts = _build_prompts(research_data, keyword)
    image_paths = [img_dir / item["filename"] for item in prompts]

    driver = create_driver()

    if not login(driver):
        print("로그인 실패!")
        return

    write_post(driver, research_data, image_paths)
    result = publish(driver, research_data)

    if result:
        print(f"\n블로그 게시 완료!")
    else:
        print(f"\n글 작성은 완료되었습니다. 브라우저에서 수동으로 '발행' 버튼을 클릭해주세요.")

    # detach=True이므로 브라우저는 열려있음 (driver.quit() 하지 않음)
    print("스크립트 종료. 브라우저는 열려있습니다.")


if __name__ == "__main__":
    main()
