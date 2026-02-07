"""네이버 블로그 게시 v3 - 안정적 실행, 이미지 간 대기 강화"""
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
    options.add_experimental_option("detach", True)

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.execute_cdp_cmd(
        "Page.addScriptToEvaluateOnNewDocument",
        {"source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"},
    )
    driver.implicitly_wait(10)
    return driver


def safe_send(driver, text):
    """안전하게 텍스트를 입력 (에러 시 무시)"""
    try:
        active = driver.switch_to.active_element
        for line in text.split("\n"):
            stripped = line.strip()
            if stripped:
                active.send_keys(stripped)
            active.send_keys(Keys.ENTER)
            time.sleep(0.05)
    except Exception as e:
        print(f"    텍스트 입력 오류: {str(e)[:80]}")


def safe_upload(driver, img_path):
    """안전하게 이미지 업로드"""
    try:
        btn = driver.find_element(By.CSS_SELECTOR, "button.se-image-toolbar-button")
        btn.click()
        time.sleep(1.5)
        file_input = driver.find_element(By.CSS_SELECTOR, "input[type='file']")
        file_input.send_keys(str(img_path.resolve()))
        time.sleep(4)  # 이미지 업로드 대기 시간 늘림
        return True
    except Exception as e:
        print(f"    이미지 업로드 실패: {str(e)[:60]}")
        return False


def main():
    keyword = "오늘 날씨"

    cache_path = Config.OUTPUT_DIR / "오늘_날씨_research.json"
    with open(cache_path, "r", encoding="utf-8") as f:
        rd = json.load(f)

    target_keyword = rd.get("target_keyword", keyword)
    safe_keyword = _safe_filename(target_keyword)
    img_dir = Config.OUTPUT_DIR / safe_keyword
    prompts = _build_prompts(rd, keyword)
    image_paths = [img_dir / item["filename"] for item in prompts]

    print(f"Title: {rd['title']}")
    print(f"Images: {sum(1 for p in image_paths if p.exists())}/10")

    driver = create_driver()

    # === LOGIN ===
    print("\n[1] Login...")
    driver.get("https://nid.naver.com/nidlogin.login")
    time.sleep(2)
    driver.execute_script("document.getElementById('id').value = arguments[0];", Config.NAVER_ID)
    time.sleep(0.3)
    driver.execute_script("document.getElementById('pw').value = arguments[0];", Config.NAVER_PW)
    time.sleep(0.5)
    driver.find_element(By.ID, "log.login").click()
    time.sleep(4)

    if "nidlogin" in driver.current_url:
        print("  CAPTCHA detected - waiting 30s for manual login...")
        for i in range(30):
            time.sleep(1)
            if "nidlogin" not in driver.current_url:
                break
    print("  Logged in!")

    # === WRITE PAGE ===
    print("\n[2] Opening editor...")
    driver.get("https://blog.naver.com/workout_sean?Redirect=Write&")
    time.sleep(8)

    # === TITLE ===
    print("[3] Setting title...")
    driver.execute_script("""
        var el = document.querySelector('.se-title-text .se-text-paragraph');
        if (!el) el = document.querySelector('.se-title-text');
        if (el) { el.focus(); el.textContent = arguments[0]; el.dispatchEvent(new Event('input', {bubbles:true})); }
    """, rd["title"])
    time.sleep(1)

    # === BODY ===
    print("\n[4] Writing body...")

    # 본문 클릭
    try:
        el = driver.find_element(By.CSS_SELECTOR, ".se-content .se-text-paragraph")
        el.click()
    except Exception:
        try:
            driver.find_element(By.CSS_SELECTOR, ".se-content").click()
        except Exception:
            ActionChains(driver).send_keys(Keys.TAB).perform()
    time.sleep(1)

    # 대표 이미지 + 도입부
    print("  [img 1] thumbnail")
    safe_upload(driver, image_paths[0])
    time.sleep(1)

    print("  [text] intro")
    safe_send(driver, rd.get("introduction", ""))
    time.sleep(1)

    # 개요 이미지
    print("  [img 2] overview")
    safe_upload(driver, image_paths[1])
    time.sleep(1)

    # 5개 섹션
    for i, sec in enumerate(rd.get("sections", [])):
        h = sec.get("heading", "")
        c = sec.get("content", "")
        t = sec.get("tip", "")

        print(f"  [section {i+1}] {h[:30]}")

        try:
            active = driver.switch_to.active_element
            active.send_keys(Keys.ENTER)
            active.send_keys(Keys.ENTER)
            active.send_keys(h)
            active.send_keys(Keys.ENTER)
            active.send_keys(Keys.ENTER)
        except Exception:
            pass
        time.sleep(0.5)

        # 섹션 이미지 (이미지 3~7)
        idx = i + 2
        if idx < 7 and idx < len(image_paths):
            print(f"  [img {idx+1}] section {i+1}")
            safe_upload(driver, image_paths[idx])
            time.sleep(1)

        safe_send(driver, c)

        if t:
            try:
                active = driver.switch_to.active_element
                active.send_keys(Keys.ENTER)
                active.send_keys(f"TIP: {t}")
                active.send_keys(Keys.ENTER)
            except Exception:
                pass
        time.sleep(0.5)

    # 비교표 + 팁 이미지
    for idx in [7, 8]:
        if idx < len(image_paths):
            print(f"  [img {idx+1}]")
            safe_upload(driver, image_paths[idx])
            time.sleep(1)

    # 결론
    print("  [text] conclusion")
    try:
        active = driver.switch_to.active_element
        active.send_keys(Keys.ENTER)
        active.send_keys(Keys.ENTER)
        active.send_keys("마무리")
        active.send_keys(Keys.ENTER)
        active.send_keys(Keys.ENTER)
    except Exception:
        pass
    time.sleep(0.5)
    safe_send(driver, rd.get("conclusion", ""))
    time.sleep(1)

    # 마무리 이미지
    if len(image_paths) > 9:
        print("  [img 10] conclusion")
        safe_upload(driver, image_paths[9])
        time.sleep(1)

    # 상호작용
    interaction = rd.get("interaction_prompt", "")
    if interaction:
        try:
            active = driver.switch_to.active_element
            active.send_keys(Keys.ENTER)
            active.send_keys(Keys.ENTER)
            active.send_keys(interaction)
        except Exception:
            pass

    print("\n  Body input complete!")
    time.sleep(2)

    # === PUBLISH ===
    print("\n[5] Publishing...")

    # JavaScript로 발행 버튼 찾기 + 클릭
    result = driver.execute_script("""
        var btns = document.querySelectorAll('button');
        for (var i = 0; i < btns.length; i++) {
            var t = btns[i].textContent.trim();
            if (t === '발행' || t.indexOf('발행') >= 0) {
                btns[i].click();
                return 'clicked: ' + t + ' (class=' + btns[i].className + ')';
            }
        }
        return 'not_found';
    """)
    print(f"  Top publish: {result}")

    if result != 'not_found':
        time.sleep(3)

        # 태그 입력
        tags = rd.get("tags", [])
        try:
            inputs = driver.find_elements(By.CSS_SELECTOR, "input[type='text']")
            for inp in inputs:
                ph = inp.get_attribute("placeholder") or ""
                if "태그" in ph:
                    for tag in tags[:8]:
                        inp.clear()
                        inp.send_keys(tag)
                        inp.send_keys(Keys.ENTER)
                        time.sleep(0.3)
                    print(f"  Tags: {len(tags[:8])} entered")
                    break
        except Exception:
            pass

        time.sleep(1)

        # 최종 발행
        result2 = driver.execute_script("""
            var btns = document.querySelectorAll('button');
            var found = [];
            for (var i = 0; i < btns.length; i++) {
                var t = btns[i].textContent.trim();
                if (t.indexOf('발행') >= 0) found.push({idx:i, text:t, cls:btns[i].className});
            }
            // 마지막 발행 버튼이 최종 발행 (confirm)
            if (found.length >= 2) {
                var last = found[found.length - 1];
                btns[last.idx].click();
                return 'final_clicked: ' + last.text + ' (class=' + last.cls + ')';
            }
            if (found.length === 1) {
                btns[found[0].idx].click();
                return 'single_clicked: ' + found[0].text;
            }
            return 'not_found';
        """)
        print(f"  Final publish: {result2}")
        time.sleep(5)

        url = driver.current_url
        print(f"  Current URL: {url}")

    print("\n=== Done ===")
    print("Browser is still open (detach=True).")
    print("If publish failed, click the publish button manually in the browser.")


if __name__ == "__main__":
    main()
