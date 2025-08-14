import time
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


def scroll_into_view(driver, element):
    try:
        driver.execute_script("arguments[0].scrollIntoView({block: 'center', inline: 'nearest'});", element)
    except Exception:
        try:
            desired_y = (element.size.get('height', 0) / 2) + element.location.get('y', 0)
            window_h = driver.execute_script('return window.innerHeight')
            window_y = driver.execute_script('return window.pageYOffset')
            current_y = (window_h / 2) + window_y
            driver.execute_script("window.scrollBy(0, arguments[0]);", desired_y - current_y)
        except Exception:
            pass


def wait_for_page_ready(driver, timeout=30):
    end = time.time() + timeout
    while time.time() < end:
        try:
            ready = driver.execute_script("return document.readyState")
            if ready == 'complete':
                return True
        except Exception:
            pass
        time.sleep(0.2)
    return False


def _click_first(driver, candidates, timeout=10):
    for by, sel in candidates:
        try:
            el = WebDriverWait(driver, timeout).until(
                EC.element_to_be_clickable((by, sel))
            )
            scroll_into_view(driver, el)
            try:
                el.click()
            except Exception:
                driver.execute_script("arguments[0].click();", el)
            return True
        except Exception:
            continue
    return False


def _click_link_by_keywords(driver, keywords=("create", "account", "apply", "start", "begin", "continue")):
    try:
        anchors = driver.find_elements(By.TAG_NAME, 'a')
        for a in anchors:
            txt = (a.text or "").strip().lower()
            title = (a.get_attribute('title') or "").lower()
            aria = (a.get_attribute('aria-label') or "").lower()
            href = (a.get_attribute('href') or "").lower()
            haystack = " ".join([txt, title, aria, href])
            if all(k in haystack for k in ("create", "account")) or any(k in haystack for k in keywords):
                try:
                    scroll_into_view(driver, a)
                    a.click()
                    return True
                except Exception:
                    try:
                        driver.execute_script("arguments[0].click();", a)
                        return True
                    except Exception:
                        continue
    except Exception:
        pass
    return False


def _search_and_click_by_text(driver, phrases=(
    "create an account", "create account", "start application", "apply now", "begin application", "continue"
)):
    lowered = [p.lower() for p in phrases]
    try:
        nodes = driver.find_elements(By.XPATH, "//*[(self::a or self::button or self::span or self::div) and normalize-space(string(.))!='']")
        for n in nodes:
            try:
                txt = (n.text or "").strip().lower()
                title = (n.get_attribute('title') or "").lower()
                aria = (n.get_attribute('aria-label') or "").lower()
                hay = " ".join([txt, title, aria])
                if any(p in hay for p in lowered):
                    try:
                        candidate = n.find_element(By.XPATH, "ancestor-or-self::a | ancestor-or-self::button")
                    except Exception:
                        candidate = n
                    scroll_into_view(driver, candidate)
                    try:
                        candidate.click()
                    except Exception:
                        driver.execute_script("arguments[0].click();", candidate)
                    return True
            except Exception:
                continue
    except Exception:
        pass
    return False


def dismiss_banners(driver):
    try:
        for by, sel in [
            (By.XPATH, "//button[contains(translate(., 'ACEPTGRI', 'aceptgri'), 'accept') or contains(translate(., 'ACEPTGRI', 'aceptgri'), 'agree') or contains(translate(., 'ACEPTGRI', 'aceptgri'), 'consent')][1]"),
            (By.XPATH, "//*[contains(translate(text(), 'ACEPTGRI', 'aceptgri'), 'accept') or contains(translate(text(), 'ACEPTGRI', 'aceptgri'), 'agree')][self::button or self::a]")
        ]:
            try:
                btn = WebDriverWait(driver, 2).until(EC.element_to_be_clickable((by, sel)))
                scroll_into_view(driver, btn)
                btn.click()
                break
            except Exception:
                continue
    except Exception:
        pass


class LandingPage:
    def __init__(self, driver, timeout=15):
        self.driver = driver
        self.timeout = timeout

    def go_to_create_or_start(self, start_url):
        # assume driver is already at start_url
        wait_for_page_ready(self.driver, self.timeout)
        dismiss_banners(self.driver)

        clicked = _click_first(self.driver, [
            (By.XPATH, "//a[contains(., 'Create an Account') or contains(., 'Create Account')] | //button[contains(., 'Create an Account') or contains(., 'Create Account') ]"),
            (By.XPATH, "//a[contains(., 'Start') and contains(., 'Application')] | //button[contains(., 'Start') and contains(., 'Application')]"),
            (By.XPATH, "//a[contains(., 'Begin') and contains(., 'Application')] | //button[contains(., 'Begin') and contains(., 'Application')]"),
            (By.XPATH, "//a[contains(., 'Continue')] | //button[contains(., 'Continue')]"),
            (By.XPATH, "//a[contains(., 'Apply Now')] | //button[contains(., 'Apply Now')]")
        ], timeout=8)

        if not clicked:
            clicked = _click_first(self.driver, [
                (By.CSS_SELECTOR, "a[href*='create'][href*='account'], a[href*='account/create'], a[href*='createaccount'], a[href*='account/new']"),
                (By.CSS_SELECTOR, "a[href*='apply'], a[href*='start']"),
            ], timeout=5)

        if not clicked:
            clicked = _search_and_click_by_text(self.driver)

        if not clicked:
            try:
                iframes = self.driver.find_elements(By.TAG_NAME, 'iframe')
                for f in iframes[:4]:
                    try:
                        self.driver.switch_to.frame(f)
                        if _search_and_click_by_text(self.driver) or _click_link_by_keywords(self.driver):
                            clicked = True
                            self.driver.switch_to.default_content()
                            break
                    except Exception:
                        pass
                    finally:
                        try:
                            self.driver.switch_to.default_content()
                        except Exception:
                            pass
            except Exception:
                pass

        if not clicked and 'opencccapply.net/gateway/apply' in start_url:
            try:
                base = start_url.split('?')[0]
                qs = start_url.split('?')[1] if '?' in start_url else ''
                direct = base.replace('/apply', '/accountCreate') + (('?' + qs) if qs else '')
                self.driver.get(direct)
                wait_for_page_ready(self.driver, 15)
                clicked = True
            except Exception:
                pass

        return clicked
