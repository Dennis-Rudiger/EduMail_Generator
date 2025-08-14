import time
import os
import re
import string
import random
import sys
import colorama
import json
from pathlib import Path
import argparse
from dataclasses import dataclass
from faker import Faker
import requests

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.firefox.service import Service as FirefoxService
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from selenium.webdriver.edge.service import Service as EdgeService
from selenium.webdriver.edge.options import Options as EdgeOptions

from __banner.myBanner import bannerTop
from __colors__.colors import fc, fg, fw, fr, fb, fy, fm, sd, sb
from __constants.const import (
    start_url,
    clg_ids,
    allColleges,
    country_codes,
)

from pages import LandingPage, scroll_into_view as _scroll_into_view, wait_for_page_ready as _wait_for_page_ready


@dataclass
class UserProfile:
    first_name: str
    last_name: str
    address: str
    birth_month: int
    birth_day: int
    birth_year: int
    edu_day: int
    edu_year: int

    @classmethod
    def generate(cls) -> "UserProfile":
        fake = Faker('en_US')
        parts = fake.name().split(' ')
        first = parts[0]
        last = parts[-1]
        addr = fake.address()
        month = random.randint(1, 12)
        day = random.randint(1, 27)
        year = random.randint(1996, 1999)
        edu_day = random.randint(1, 27)
        edu_year = random.choice([2019, 2020])
        return cls(first, last, addr, month, day, year, edu_day, edu_year)


def postFix(n: int) -> str:
    """Return a numeric string of length n."""
    return ''.join(random.choice(string.digits) for _ in range(n))


def random_phone_num_generator() -> str:
    """Generate a US-style phone number string like 415-555-0198."""
    # avoid leading 0/1 in area and exchange by using range(200-999)
    area = random.randint(200, 999)
    exchange = random.randint(200, 999)
    subscriber = random.randint(1000, 9999)
    return f"{area}-{exchange}-{subscriber}"


    


def _default_output_path(out_file: str | None) -> Path:
    if out_file:
        return Path(out_file).expanduser().resolve()
    # Prefer per-user local app data on Windows, fallback to home
    base = os.environ.get('LOCALAPPDATA') or os.environ.get('APPDATA') or str(Path.home())
    # Prefer local, non-synced path to avoid OneDrive controlled folder access issues
    out_dir = Path(base) / 'EduMailGenerator'
    out_dir.mkdir(parents=True, exist_ok=True)
    return out_dir / 'accounts.ndjson'


def start_bot(start_url, email, college, collegeID, headless=False, timeout=30, browser=None, redact=False, out_file=None, dry_run=False, private_window=False):
    profile = UserProfile.generate()
    studentPhone = random_phone_num_generator()

    ex_split = profile.address.split("\n")

    streetAddress = ex_split[0]

    if(re.compile(',').search(ex_split[1]) != None):
        ex_split1 = ex_split[1].split(', ')
        cityAddress = ex_split1[0]
        ex_split2 = ex_split1[1].split(' ')
        stateAddress = ex_split2[0]
        postalCode = ex_split2[1]
    else:
        ex_split3 = ex_split[1].split(' ')
        cityAddress = ex_split3[0]
        stateAddress = ex_split3[1]
        postalCode = ex_split3[2]

    random.seed()

    letters = string.ascii_uppercase
    middleName = random.choice(letters)

    # Determine browser type: CLI override > prefBrowser.txt
    typex = None
    if browser:
        typex = browser.strip().lower()
    else:
        if not os.path.exists('prefBrowser.txt'):
            print(fr + 'Error - prefBrowser.txt not found. Run setup.py first to select a browser or pass --browser.')
            sys.exit(1)
        with open('prefBrowser.txt', 'r') as fp:
            typex = fp.read().strip().lower()

    # Ensure no process-level proxies are set (service may block VPN/proxy)
    for k in (
        'HTTP_PROXY','HTTPS_PROXY','http_proxy','https_proxy','ALL_PROXY','all_proxy','NO_PROXY','no_proxy'
    ):
        os.environ.pop(k, None)

    try:
        # For Chrome (Selenium Manager resolves driver)
        if typex == 'chrome':
            c_opts = ChromeOptions()
            # pragmatic stability switches
            c_opts.add_argument('--disable-gpu')
            c_opts.add_argument('--disable-dev-shm-usage')
            c_opts.add_argument('--no-sandbox')
            c_opts.add_argument('--start-maximized')
            # force direct connection (no proxy)
            c_opts.add_argument('--proxy-server=direct://')
            c_opts.add_argument('--proxy-bypass-list=*')
            c_opts.add_argument('--no-proxy-server')
            # reduce obvious automation flags
            c_opts.add_experimental_option('excludeSwitches', ['enable-automation'])
            c_opts.add_experimental_option('useAutomationExtension', False)
            c_opts.add_argument('--disable-blink-features=AutomationControlled')
            c_opts.add_argument('--lang=en-US,en')
            if private_window:
                c_opts.add_argument('--incognito')
            # allow running in environments with limited resources
            if headless:
                # New headless mode
                c_opts.add_argument('--headless=new')
            driver = webdriver.Chrome(service=ChromeService(), options=c_opts)
            # mask navigator.webdriver and a few common checks
            try:
                driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
                    'source': (
                        'Object.defineProperty(navigator, "webdriver", {get: () => undefined});'
                        'window.chrome = { runtime: {} };'
                        'Object.defineProperty(navigator, "languages", {get: () => ["en-US","en"]});'
                        'Object.defineProperty(navigator, "plugins", {get: () => [1,2,3,4,5]});'
                    )
                })
                # Override user agent & timezone to look like a typical desktop
                ua = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36'
                try:
                    driver.execute_cdp_cmd('Network.enable', {})
                except Exception:
                    pass
                try:
                    driver.execute_cdp_cmd('Network.setUserAgentOverride', {'userAgent': ua, 'platform': 'Windows'})
                except Exception:
                    pass
                try:
                    driver.execute_cdp_cmd('Emulation.setTimezoneOverride', {'timezoneId': 'America/Los_Angeles'})
                except Exception:
                    pass
            except Exception:
                pass
        # For Firefox (Selenium Manager resolves driver)
        elif typex == 'firefox':
            f_opts = FirefoxOptions()
            f_opts.set_preference('dom.webnotifications.enabled', False)
            # direct connection, no proxy
            f_opts.set_preference('network.proxy.type', 0)
            # try to reduce webdriver flag visibility
            try:
                f_opts.set_preference('dom.webdriver.enabled', False)
            except Exception:
                pass
            try:
                f_opts.set_preference('general.useragent.override', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:126.0) Gecko/20100101 Firefox/126.0')
                f_opts.set_preference('intl.accept_languages', 'en-US, en')
            except Exception:
                pass
            if headless:
                f_opts.add_argument('-headless')
            driver = webdriver.Firefox(service=FirefoxService(), options=f_opts)
        elif typex == 'edge':
            e_opts = EdgeOptions()
            e_opts.add_argument('--disable-gpu')
            e_opts.add_argument('--disable-dev-shm-usage')
            e_opts.add_argument('--no-sandbox')
            e_opts.add_argument('--start-maximized')
            e_opts.add_argument('--proxy-server=direct://')
            e_opts.add_argument('--proxy-bypass-list=*')
            e_opts.add_argument('--no-proxy-server')
            e_opts.add_experimental_option('excludeSwitches', ['enable-automation'])
            e_opts.add_experimental_option('useAutomationExtension', False)
            e_opts.add_argument('--disable-blink-features=AutomationControlled')
            e_opts.add_argument('--lang=en-US,en')
            if private_window:
                e_opts.add_argument('--inprivate')
            if headless:
                # Edge is Chromium-based; supports the same headless flag
                e_opts.add_argument('--headless=new')
            driver = webdriver.Edge(service=EdgeService(), options=e_opts)
            try:
                driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
                    'source': (
                        'Object.defineProperty(navigator, "webdriver", {get: () => undefined});'
                        'window.chrome = { runtime: {} };'
                        'Object.defineProperty(navigator, "languages", {get: () => ["en-US","en"]});'
                        'Object.defineProperty(navigator, "plugins", {get: () => [1,2,3,4,5]});'
                    )
                })
                ua = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36 Edg/126.0.0.0'
                try:
                    driver.execute_cdp_cmd('Network.enable', {})
                except Exception:
                    pass
                try:
                    driver.execute_cdp_cmd('Network.setUserAgentOverride', {'userAgent': ua, 'platform': 'Windows'})
                except Exception:
                    pass
                try:
                    driver.execute_cdp_cmd('Emulation.setTimezoneOverride', {'timezoneId': 'America/Los_Angeles'})
                except Exception:
                    pass
            except Exception:
                pass
        elif typex == '':
            print(fr + 'Error - Run setup.py first')
            exit()
    except Exception as e:
        time.sleep(0.4)
        print('\n' + fr + 'Error - '+ str(e))
        exit()
    
    # Ensure the window is suitable for interactions
    try:
        driver.maximize_window()
    except Exception:
        pass

    # Dry-run: validate WebDriver launches, then exit before any navigation
    if dry_run:
        try:
            caps = getattr(driver, 'capabilities', {})
            br_name = caps.get('browserName') or type(driver).__name__
            br_ver = caps.get('browserVersion') or caps.get('version')
            print(fg + f" WebDriver OK: {br_name} {br_ver} (headless={'yes' if headless else 'no'})")
        except Exception:
            print(fg + ' WebDriver OK (capabilities not available)')
        try:
            driver.quit()
        except Exception:
            pass
        return

    driver.get(start_url)

    _wait_for_page_ready(driver, timeout=timeout)

    def _dismiss_banners(d):
        # Try common cookie/consent banners to prevent click interception
        try:
            for by, sel in [
                (By.XPATH, "//button[contains(translate(., 'ACEPTGRI', 'aceptgri'), 'accept') or contains(translate(., 'ACEPTGRI', 'aceptgri'), 'agree') or contains(translate(., 'ACEPTGRI', 'aceptgri'), 'consent')][1]"),
                (By.XPATH, "//*[contains(translate(text(), 'ACEPTGRI', 'aceptgri'), 'accept') or contains(translate(text(), 'ACEPTGRI', 'aceptgri'), 'agree')][self::button or self::a]")
            ]:
                try:
                    btn = WebDriverWait(d, 2).until(EC.element_to_be_clickable((by, sel)))
                    _scroll_into_view(d, btn)
                    time.sleep(0.2)
                    btn.click()
                    break
                except Exception:
                    continue
        except Exception:
            pass

    _dismiss_banners(driver)

    # Use LandingPage POM to reach Create Account / Start Application
    clicked = LandingPage(driver, timeout=min(60, max(10, timeout))).go_to_create_or_start(start_url)

    if not clicked:
        try:
            with open('debug_landing.html', 'w', encoding='utf-8') as f:
                f.write(driver.page_source)
            driver.save_screenshot('debug_landing.png')
            print(fc + sd + '[' + fm + sb + '*' + fc + sd + '] ' + fy + 'Saved debug_landing.html and debug_landing.png for review')
        except Exception:
            pass
        print(fr + 'Error - Could not find an entry point link (Create Account/Start Application). The page may have changed.')
        driver.quit()
        return

    time.sleep(1)

    WebDriverWait(driver, 60).until(
        EC.presence_of_element_located((By.ID, "accountFormSubmit"))
    ).click()

    print(fc + sd + '[' + fm + sb + '*' + fc + sd + '] ' + fy + 'Account Progress - 1/3', end='')

    WebDriverWait(driver, 60).until(
        EC.presence_of_element_located((By.ID, "inputFirstName"))
    ).send_keys(profile.first_name)

    time.sleep(0.7)

    WebDriverWait(driver, 60).until(
        EC.presence_of_element_located((By.ID, "inputMiddleName"))
    ).send_keys(middleName)
    
    time.sleep(0.7)

    WebDriverWait(driver, 60).until(
        EC.presence_of_element_located((By.ID, "inputLastName"))
    ).send_keys(profile.last_name)

    time.sleep(0.7)

    driver.find_element(By.XPATH, '//*[@id="hasOtherNameNo"]').click()

    driver.find_element(By.XPATH, '//*[@id="hasPreferredNameNo"]').click()

    time.sleep(0.7)

    WebDriverWait(driver, 60).until(
        EC.element_to_be_clickable(
            (By.CSS_SELECTOR, '#inputBirthDateMonth option[value="' + str(profile.birth_month) + '"]'))
    ).click()

    time.sleep(0.7)

    WebDriverWait(driver, 60).until(
        EC.element_to_be_clickable(
            (By.CSS_SELECTOR, '#inputBirthDateDay option[value="' + str(profile.birth_day) + '"]'))
    ).click()

    time.sleep(0.7)

    WebDriverWait(driver, 60).until(
        EC.presence_of_element_located((By.ID, 'inputBirthDateYear'))
    ).send_keys(profile.birth_year)

    time.sleep(0.7)

    WebDriverWait(driver, 60).until(
        EC.element_to_be_clickable(
            (By.CSS_SELECTOR, '#inputBirthDateMonthConfirm option[value="' + str(profile.birth_month) + '"]'))
    ).click()

    time.sleep(0.7)

    WebDriverWait(driver, 60).until(
        EC.element_to_be_clickable(
            (By.CSS_SELECTOR, '#inputBirthDateDayConfirm option[value="' + str(profile.birth_day) + '"]'))
    ).click()

    time.sleep(0.7)

    WebDriverWait(driver, 60).until(
        EC.presence_of_element_located((By.ID, 'inputBirthDateYearConfirm'))
    ).send_keys(profile.birth_year)

    time.sleep(0.7)

    WebDriverWait(driver, 60).until(
        EC.element_to_be_clickable((By.ID, '-have-ssn-no'))
    ).click()

    time.sleep(4)

    element = driver.find_element(By.ID, 'accountFormSubmit')
    _scroll_into_view(driver, element)

    time.sleep(1)

    element.click()

    print(fg + ' (Success)')

    print(fc + sd + '[' + fm + sb + '*' + fc + sd + '] ' + fy + 'Account Progress - 2/3', end='')

    time.sleep(0.7)

    WebDriverWait(driver, 60).until(
        EC.presence_of_element_located((By.ID, 'inputEmail'))
    ).send_keys(email)

    time.sleep(0.7)

    WebDriverWait(driver, 60).until(
        EC.presence_of_element_located((By.ID, 'inputEmailConfirm'))
    ).send_keys(email)

    time.sleep(0.7)

    WebDriverWait(driver, 60).until(
        EC.presence_of_element_located((By.ID, 'inputSmsPhone'))
    ).send_keys(studentPhone)

    time.sleep(0.7)

    WebDriverWait(driver, 60).until(
        EC.presence_of_element_located((By.ID, 'inputStreetAddress1'))
    ).send_keys(streetAddress)

    time.sleep(0.7)

    WebDriverWait(driver, 60).until(
        EC.presence_of_element_located((By.ID, 'inputCity'))
    ).send_keys(cityAddress)

    time.sleep(0.7)

    WebDriverWait(driver, 60).until(
        EC.element_to_be_clickable(
            (By.CSS_SELECTOR, '#inputState option[value="' + stateAddress + '"]'))
    ).click()

    time.sleep(0.7)

    WebDriverWait(driver, 60).until(
        EC.presence_of_element_located((By.ID, 'inputPostalCode'))
    ).send_keys(postalCode)

    time.sleep(2)

    WebDriverWait(driver, 60).until(
        EC.presence_of_element_located((By.ID, 'accountFormSubmit'))
    ).click()

    # driver.find_element(By.XPATH, '//*[@id="accountFormSubmit"]').click()

    try:
        time.sleep(1)
        driver.find_element(By.XPATH, '//*[@id="messageFooterLabel"]').click()

        opError = True

        while opError != False:
            chkInputPhone = driver.find_element(By.ID, 'inputSmsPhone')
            chkError = chkInputPhone.get_attribute('class')
            if chkError == 'portlet-form-input-field error':
                print('\n' + fc + sd + '[' + fm + sb + '*' + fc + sd + '] ' + fr + 'Invalid Number, Retrying....')
                chkInputPhone.clear()
                studentPhone = random_phone_num_generator()
                chkInputPhone.send_keys(studentPhone)
                time.sleep(0.4)
                WebDriverWait(driver, 60).until(
                    EC.presence_of_element_located((By.ID, 'inputAlternatePhone_auth_txt'))
                ).click()

                try:
                    time.sleep(2)
                    WebDriverWait(driver, 10).until(
                        EC.presence_of_element_located((By.XPATH, '//*[@id="messageFooterLabel"]'))
                    ).click()
                except:
                    opError = False
            else:
                opError = False
                break

    except Exception as e:
        print(e)
    
    time.sleep(4)

    WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.ID, 'accountFormSubmit'))
    ).click()

    try:
        time.sleep(1)
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.ID, 'messageFooterLabel'))
        ).click()

        time.sleep(0.7)

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable((By.ID, 'inputAddressValidationOverride'))
        ).click()

        time.sleep(2)
        
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.ID, 'accountFormSubmit'))
        ).click()

    except:
        pass

    print(fg + ' (Success)')

    userName = profile.first_name + str(postFix(7))
    pwd = profile.last_name + str(postFix(5))
    pin = postFix(4)

    WebDriverWait(driver, 60).until(
        EC.presence_of_element_located((By.ID, 'inputUserId'))
    ).send_keys(userName)

    time.sleep(0.7)

    WebDriverWait(driver, 60).until(
        EC.presence_of_element_located((By.ID, 'inputPasswd'))
    ).send_keys(pwd)

    time.sleep(0.7)

    WebDriverWait(driver, 60).until(
        EC.presence_of_element_located((By.ID, 'inputPasswdConfirm'))
    ).send_keys(pwd)

    time.sleep(0.7)

    WebDriverWait(driver, 60).until(
        EC.presence_of_element_located((By.ID, 'inputPin'))
    ).send_keys(pin)

    time.sleep(0.7)

    WebDriverWait(driver, 60).until(
        EC.presence_of_element_located((By.ID, 'inputPinConfirm'))
    ).send_keys(pin)

    time.sleep(0.7)

    ######### Question 1 #########

    WebDriverWait(driver, 60).until(
        EC.element_to_be_clickable(
            (By.CSS_SELECTOR, '#inputSecurityQuestion1 option[value="5"]'))
    ).click()

    time.sleep(1)

    WebDriverWait(driver, 60).until(
        EC.presence_of_element_located((By.ID, 'inputSecurityAnswer1'))
    ).send_keys("John")

    time.sleep(1)

    ######### Question 2 #########

    WebDriverWait(driver, 60).until(
        EC.element_to_be_clickable(
            (By.CSS_SELECTOR, '#inputSecurityQuestion2 option[value="6"]'))
    ).click()

    time.sleep(1)


    WebDriverWait(driver, 60).until(
        EC.presence_of_element_located((By.ID, 'inputSecurityAnswer2'))
    ).send_keys(profile.last_name)

    time.sleep(1)

    ######### Question 3 #########

    WebDriverWait(driver, 60).until(
        EC.element_to_be_clickable(
            (By.CSS_SELECTOR, '#inputSecurityQuestion3 option[value="7"]'))
    ).click()
    time.sleep(1)

    WebDriverWait(driver, 60).until(
        EC.presence_of_element_located((By.ID, 'inputSecurityAnswer3'))
    ).send_keys("Doe")

    print(fc + sd + '[' + fm + sb + '*' + fc + sd + '] ' + fr + 'Please solve the captcha in the browser window to proceed...')

    solved = 0
    try:
        WebDriverWait(driver, max(60, timeout * 3)).until(
            lambda d: (d.find_element(By.NAME, 'captchaResponse').get_attribute('value') or '').strip() != ''
        )
        print(fc + sd + '[' + fm + sb + '*' + fc + sd + '] ' + fg + 'Captcha detected as solved, continuing')
        solved = 1
    except Exception:
        solved = 0

    if solved:
        time.sleep(2)
        
        element = driver.find_element(By.ID, 'accountFormSubmit')
        _scroll_into_view(driver, element)

        time.sleep(1)

        WebDriverWait(driver, 60).until(
            EC.presence_of_element_located((By.ID, "accountFormSubmit"))
        ).click()

        print(fc + sd + '[' + fm + sb + '*' + fc + sd + '] ' + fy + 'Account Progress - 3/3' + fg + ' (Success)')
        birthDay = f"{profile.birth_month}/{profile.birth_day}/{profile.birth_year}"
        record = {
            'email': email,
            'password': pwd,
            'username': userName,
            'firstName': profile.first_name,
            'middleName': middleName,
            'lastName': profile.last_name,
            'college': college,
            'pin': str(pin),
            'birthday': birthDay,
            'createdAt': int(time.time())
        }
        out_path = _default_output_path(out_file)
        with open(out_path, 'a', encoding='utf-8') as fp:
            fp.write(json.dumps(record) + '\n')
        msg_path = str(out_path)
        if redact:
            print(fc + sd + '[' + fm + sb + '*' + fc + sd + '] ' + fg + f'Account created; details saved to {msg_path} (redacted in console). Continuing to application...')
        else:
            print(fc + sd + '[' + fm + sb + '*' + fc + sd + '] ' + fg + f'Account created; details saved to {msg_path}. Continuing to application...')

        time.sleep(1)

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable((By.XPATH, '//*[@id="registrationSuccess"]/main/div[2]/div/div/button'))
        ).click()

        time.sleep(0.7)

        print(fc + sd + '[' + fm + sb + '*' + fc + sd + '] ' + fy + 'Details Progress - 1/8', end='')

        WebDriverWait(driver, 60).until(
            EC.presence_of_element_located((By.NAME, 'application.termId'))
        )

        dropdown_menu = Select(driver.find_element(By.NAME, 'application.termId'))
        dropdown_menu.select_by_index(1)

        time.sleep(0.7)

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, '#inputEduGoal option[value="B"]'))
        ).click()

        time.sleep(2)

        dropdown_menu = Select(driver.find_element(By.ID, 'inputMajorId'))
        dropdown_menu.select_by_index(random.randint(1, 7))

        time.sleep(2.5)
        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable((By.NAME, '_eventId_continue'))
        ).click()

        print(fg + ' (Success)')

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable((By.ID, 'inputAddressSame'))
        ).click()

        time.sleep(2.5)

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable((By.XPATH, '//*[@id="column2"]/div[6]/ol/li[2]/button'))
        ).click()

        # Page 2

        dropdown_menu = Select(driver.find_element(By.NAME, 'appEducation.enrollmentStatus'))
        dropdown_menu.select_by_index(1)

        time.sleep(0.7)

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, '#inputHsEduLevel option[value="4"]'))
        ).click()

        time.sleep(0.7)

        rndPassYear = [3, 4]

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, '#inputHsCompMM option[value="' + str(random.choice(rndPassYear)) + '"]'))
        ).click()

        time.sleep(0.7)

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, '#inputHsCompDD option[value="' + str(profile.edu_day) + '"]'))
        ).click()

        time.sleep(0.7)

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable((By.ID, 'inputHsCompYYYY'))
        ).send_keys(profile.edu_year)

        time.sleep(1)

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable((By.ID, 'inputCaHsGradYes'))
        ).click()

        time.sleep(1)

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable((By.ID, 'inputCaHs3yearNo'))
        ).click()

        time.sleep(0.7)

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable((By.ID, 'inputHsAttendance1'))
        ).click()

        time.sleep(0.7)

        bad_states = ['AA', 'AE', 'AP']

        if stateAddress in bad_states:
            stateAddress = 'CA'

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, '#hs-input-sf-state option[value="' + stateAddress + '"]'))
        ).click()

        search = driver.find_element(By.ID, 'hs-school-name')
        search.clear()
        search.send_keys('high')
        auto_complete = WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable((By.ID, 'hs-suggestions'))
        )
        time.sleep(2)

        parentElement = driver.find_element(By.CLASS_NAME, 'autocomplete-menu')
        it = parentElement.find_elements(By.TAG_NAME, 'li')

        if len(it) < 5:
            print(fc + sd + '[' + fm + sb + '*' + fc + sd + '] ' + fr + 'Changing State....')
            Select(driver.find_element(By.ID, 'hs-input-sf-state')).select_by_value('CA')

            search.clear()
            search.send_keys('high', Keys.ENTER)
            auto_complete = WebDriverWait(driver, 60).until(
                EC.element_to_be_clickable((By.ID, 'hs-suggestions'))
            )
            time.sleep(2)

            parentElement = driver.find_element(By.CLASS_NAME, 'autocomplete-menu')
            it = parentElement.find_elements(By.TAG_NAME, 'li')
            if len(it) > 5:
                print(fc + sd + '[' + fm + sb + '*' + fc + sd + '] ' + fy + 'State Changed, Resuming')

        try:
            time.sleep(1)
            it[random.randint(4, 8)].click()
        except Exception as e:
            print(fc + sd + '[' + fm + sb + '*' + fc + sd + '] ' + fr + str(e), 'can\'t click')

        time.sleep(0.4)

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable((By.ID, 'inputGPA'))
        ).send_keys(Keys.BACKSPACE, '400')

        time.sleep(0.4)

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, '#inputHighestEnglishCourse option[value="4"]'))
        ).click()

        time.sleep(0.7)

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, '#inputHighestEnglishGrade option[value="A"]'))
        ).click()

        time.sleep(0.7)

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, '#inputHighestMathCourseTaken option[value="7"]'))
        ).click()

        time.sleep(0.7)

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, '#inputHighestMathTakenGrade option[value="A"]'))
        ).click()

        time.sleep(1)

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable((By.ID, 'inputGPA'))
        ).send_keys(Keys.BACKSPACE, '400')

        print(fc + sd + '[' + fm + sb + '*' + fc + sd + '] ' + fy + 'Details Progress - 2/8' + fg + ' (Success)')

        print(fc + sd + '[' + fm + sb + '*' + fc + sd + '] ' + fy + 'Details Progress - 3/8', end='')

        # Military

        time.sleep(4)

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, '#inputCitizenshipStatus option[value="1"]'))
        ).click()

        time.sleep(1)

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, '#inputMilitaryStatus option[value="1"]'))
        ).click()

        time.sleep(1)

        WebDriverWait(driver, 60).until(
            EC.presence_of_element_located((By.XPATH, '//*[@id="column2"]/div[6]/ol/li[2]/button'))
        ).click()

        print(fg + ' (Success)')

        print(fc + sd + '[' + fm + sb + '*' + fc + sd + '] ' + fy + 'Details Progress - 4/8', end='')

        # Residency

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable((By.ID, 'inputCaRes2YearsYes'))
        ).click()

        time.sleep(1)

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable((By.ID, 'inputHomelessYouthNo'))
        ).click()

        time.sleep(1)

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable((By.ID, 'inputIsEverInFosterCareNo'))
        ).click()

        time.sleep(4)

        WebDriverWait(driver, 60).until(
            EC.presence_of_element_located((By.XPATH, '//*[@id="column2"]/div[7]/ol/li[2]/button'))
        ).click()

        print(fg + ' (Success)')

        print(fc + sd + '[' + fm + sb + '*' + fc + sd + '] ' + fy + 'Details Progress - 5/8', end='')

        # Interests

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable((By.ID, 'inputEnglishYes'))
        ).click()

        time.sleep(2)

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable((By.ID, 'inputFinAidInfoNo'))
        ).click()

        time.sleep(1)

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable((By.ID, 'inputAssistanceNo'))
        ).click()

        time.sleep(1)

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable((By.ID, 'inputAthleticInterest1'))
        ).click()

        time.sleep(1)

        parentElement = driver.find_elements(By.CLASS_NAME, 'ccc-form-layout')[5]
        element = parentElement
        _scroll_into_view(driver, element)

        allElements = parentElement.find_elements(By.TAG_NAME, 'li')

        rndList = [2, 1, 2, 2]

        occurance = 0
        inputChecked = False

        while occurance < 2:
            for elementxx in allElements:
                myRandom = random.choice(rndList)
                time.sleep(0.4)
                xx = elementxx.find_element(By.CLASS_NAME, 'portlet-form-input-checkbox')
                if xx.get_attribute('id') == 'inputOnlineClasses' and inputChecked == False:
                    myRandom = 1
                    inputChecked = True
                if myRandom == 1:
                    occurance += 1
                    element = xx
                    _scroll_into_view(driver, element)
                    time.sleep(0.4)
                    xx.click()

        time.sleep(2)

        WebDriverWait(driver, 60).until(
            EC.presence_of_element_located((By.XPATH, '//*[@id="column2"]/div[9]/ol/li[2]/button'))
        ).click()

        print(fg + ' (Success)')

        print(fc + sd + '[' + fm + sb + '*' + fc + sd + '] ' + fy + 'Details Progress - 6/8', end='')

        # Demographic 

        time.sleep(4)

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, '#inputGender option[value="Male"]'))
        ).click()
        time.sleep(1)

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, '#inputTransgender option[value="No"]'))
        ).click()

        time.sleep(1)

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, '#inputOrientation option[value="StraightHetrosexual"]'))
        ).click()

        time.sleep(1)

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, '#inputParentGuardianEdu1 option[value="6"]'))
        ).click()

        time.sleep(1)

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, '#inputParentGuardianEdu2 option[value="2"]'))
        ).click()

        time.sleep(1)

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable((By.ID, 'inputHispanicNo'))
        ).click()

        time.sleep(1)

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable((By.ID, 'inputRaceEthnicity800'))
        ).click()

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable((By.ID, 'inputRaceEthnicity' + str(random.randint(801, 809))))
        ).click()

        time.sleep(4)

        WebDriverWait(driver, 60).until(
            EC.presence_of_element_located((By.XPATH, '//*[@id="column2"]/div[7]/ol/li[2]/button'))
        ).click()

        print(fg + ' (Success)')

        print(fc + sd + '[' + fm + sb + '*' + fc + sd + '] ' + fy + 'Details Progress - 7/8', end='')

        # Supplemental

        if collegeID == 1:

            WebDriverWait(driver, 60).until(
                EC.element_to_be_clickable(
                    (By.CSS_SELECTOR, '#_supp_MENU_1 option[value="AAAS"]'))
            ).click()

            time.sleep(0.7)

            WebDriverWait(driver, 60).until(
                EC.element_to_be_clickable(
                    (By.CSS_SELECTOR, '#_supp_MENU_2 option[value="HS"]'))
            ).click()

            time.sleep(0.7)

            WebDriverWait(driver, 60).until(
                EC.element_to_be_clickable(
                    (By.CSS_SELECTOR, '#_supp_MENU_3 option[value="6"]'))
            ).click()

            time.sleep(0.7)

            WebDriverWait(driver, 60).until(
                EC.element_to_be_clickable(
                    (By.CSS_SELECTOR, '#_supp_MENU_4 option[value="H"]'))
            ).click()

            time.sleep(0.7)

            WebDriverWait(driver, 60).until(
                EC.element_to_be_clickable((By.ID, 'YESNO_1_no'))
            ).click()

            time.sleep(4)

            WebDriverWait(driver, 60).until(
                EC.presence_of_element_located((By.XPATH, '//*[@id="applyForm"]/main/div[3]/div[5]/ol/li[2]/button'))
            ).click()

        elif collegeID == 2:
            pass

        elif collegeID == 3:

            try:
                element = WebDriverWait(driver, 60).until(
                    EC.presence_of_element_located((By.ID, '_supp_MENU_1'))
                )
            except:
                pass
            Select(driver.find_element(By.ID, '_supp_MENU_1')).select_by_value('ENG')
            time.sleep(2)
            Select(driver.find_element(By.ID, '_supp_MENU_5')).select_by_value('N')
            Select(driver.find_element(By.ID, '_supp_MENU_6')).select_by_value('N')
            Select(driver.find_element(By.ID, '_supp_MENU_4')).select_by_value('OPT2')
            driver.find_element(By.ID, '_supp_CHECK_5').click()
            time.sleep(2)
            driver.find_element(By.NAME, '_eventId_continue').click()

        elif collegeID == 4:

            time.sleep(2)
            driver.find_element(By.ID, 'YESNO_1_yes').click()
            driver.find_element(By.ID, 'YESNO_2_yes').click()
            time.sleep(2)
            driver.find_element(By.ID, '_supp_TEXT_1').send_keys(studentPhone.replace('-', ''))
            time.sleep(2)

            GPA = Select(driver.find_element(By.ID, '_supp_MENU_2'))
            GPA.select_by_value('4')
            time.sleep(2)

            units = Select(driver.find_element(By.ID, '_supp_MENU_8'))
            units.select_by_value('4')
            time.sleep(2)

            money = Select(driver.find_element(By.ID, '_supp_MENU_3'))
            money.select_by_value('30')
            time.sleep(2)

            house = Select(driver.find_element(By.ID, '_supp_MENU_4'))
            house.select_by_value('1')
            time.sleep(2)

            house = Select(driver.find_element(By.ID, '_supp_MENU_5'))
            house.select_by_value('B')
            time.sleep(2)

            driver.find_element(By.ID, 'YESNO_4_yes').click()
            driver.find_element(By.ID, 'YESNO_5_yes').click()
            time.sleep(2)
            driver.find_element(By.ID, 'YESNO_6_yes').click()
            driver.find_element(By.ID, 'YESNO_7_no').click()
            time.sleep(2)
            driver.find_element(By.ID, 'YESNO_8_yes').click()
            driver.find_element(By.ID, 'YESNO_9_no').click()
            driver.find_element(By.ID, 'YESNO_10_no').click()
            time.sleep(1)
            driver.find_element(By.ID, 'YESNO_11_yes').click()
            time.sleep(1)
            driver.find_element(By.ID, 'YESNO_12_no').click()
            time.sleep(2)
            driver.find_element(By.ID, 'YESNO_13_no').click()
            driver.find_element(By.ID, 'YESNO_14_yes').click()

            question = Select(driver.find_element(By.ID, '_supp_MENU_6'))
            question.select_by_value('What school did you attend for sixth grade?')
            time.sleep(2)
            question = Select(driver.find_element(By.ID, '_supp_MENU_7'))
            question.select_by_value(
                'What is the first name of your least favorite relative?')
            time.sleep(1)
            driver.find_element(By.ID, '_supp_TEXT_3').send_keys('Nulled')
            driver.find_element(By.ID, '_supp_TEXT_4').send_keys('Nulled')
            time.sleep(2)

            driver.find_element(By.NAME, '_eventId_continue').click()

        print(fg + ' (Success)')

        print(fc + sd + '[' + fm + sb + '*' + fc + sd + '] ' + fy + 'Details Progress - 8/8', end='')

        # Submission

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable((By.ID, 'inputConsentYes'))
        ).click()

        time.sleep(1)

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable((By.ID, 'inputESignature'))
        ).click()

        time.sleep(1)

        WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable((By.ID, 'inputFinancialAidAck'))
        ).click()

        time.sleep(1)

        print(fg + ' (Success)')

        print(fc + sd + '[' + fm + sb + '*' + fc + sd + '] ' + fy + 'Sleeping for 30 seconds, HOLD ON !!')

        time.sleep(30)

        element = WebDriverWait(driver, 60).until(
            EC.element_to_be_clickable((By.ID, 'submit-application-button'))
        )
        _scroll_into_view(driver, element)
        time.sleep(1)
        element.click()

        time.sleep(2)

        confirmedText = driver.find_element(By.CLASS_NAME, 'mypath-confirmation-text').text

        print(fc + sd + '[' + fm + sb + '*' + fc + sd + '] ' + fg + confirmedText)

        driver.close()

    else:
        print(fc + sd + '[' + fm + sb + '*' + fc + sd + '] ' + fr + 'Timeout while Checking for captcha')

def _network_precheck(redact=False):
    try:
        ip = None
        country = None
        org = None
        try:
            r = requests.get('https://api.ipify.org?format=json', timeout=5)
            if r.ok:
                ip = r.json().get('ip')
        except Exception:
            pass
        try:
            r2 = requests.get('https://ipinfo.io/json', timeout=5)
            if r2.ok:
                data = r2.json()
                country = data.get('country')
                org = data.get('org')
                if not ip:
                    ip = data.get('ip')
        except Exception:
            pass
        ip_msg = '[redacted]' if redact else (ip or 'unknown')
        msg = f"Network: IP={ip_msg}"
        if country:
            msg += f", Country={country}"
        if org:
            msg += f", Org={org}"
        print(fc + sd + '[' + fm + sb + '*' + fc + sd + '] ' + fg + msg)
        warn_asns = ['AMAZON', 'GOOGLE', 'MICROSOFT', 'AZURE', 'DIGITALOCEAN', 'HETZNER', 'OVH', 'LINODE', 'VULTR', 'ORACLE', 'ALIBABA']
        if country and country != 'US':
            print(fc + sd + '[' + fm + sb + '*' + fc + sd + '] ' + fr + 'Warning: non-US IPs are frequently blocked by CCCApply')
        if org and any(k in org.upper() for k in warn_asns):
            print(fc + sd + '[' + fm + sb + '*' + fc + sd + '] ' + fr + 'Warning: datacenter/VPN ASN detected; try a residential US connection')
    except Exception:
        pass


def main():
    parser = argparse.ArgumentParser(description='EduMail-Generator automation')
    parser.add_argument('--college-id', type=int, help='1-based college ID from the list', required=False)
    parser.add_argument('--email', type=str, help='Email address to use for the account', required=False)
    parser.add_argument('--browser', type=str, choices=['chrome', 'firefox', 'edge'], help='Browser to use (overrides prefBrowser.txt)', required=False)
    parser.add_argument('--headless', action='store_true', help='Run browser in headless mode')
    parser.add_argument('--timeout', type=int, default=30, help='Base timeout seconds for waits (default: 30)')
    parser.add_argument('--redact', action='store_true', help='Redact sensitive values from console output')
    parser.add_argument('--out-file', type=str, help='Path to save created account records (default: %LOCALAPPDATA%/EduMail-Generator/accounts.ndjson)')
    parser.add_argument('--dry-run', action='store_true', help='Smoke test: launch WebDriver only, skip navigation and form filling')
    parser.add_argument('--private-window', action='store_true', help='Open browser in Incognito/InPrivate')
    parser.add_argument('--skip-netcheck', action='store_true', help='Skip public IP/network pre-check')
    args = parser.parse_args()

    sys.stdout.write(bannerTop())

    bad_colors = ['BLACK', 'WHITE', 'LIGHTBLACK_EX', 'RESET']
    codes = vars(colorama.Fore)
    colors = [codes[color] for color in codes if color not in bad_colors]

    # Determine college
    if args.college_id is None:
        if args.dry_run:
            userInput = 1  # default to first college for smoke
        else:
            print(fc + sd + '[' + fm + sb + '*' + fc + sd + '] ' + fg + 'Select a college from all available colleges to proceed...\n')
            for index, college in enumerate(allColleges):
                print(fc + sd + '[' + fm + sb + '*' + fc + sd + '] ' + fy + str(index + 1) + ' - ' + random.choice(colors) + college)
            print('\n' + fc + sd + '[' + fm + sb + '*' + fc + sd + '] ' + fg + 'Enter college id (e.g., 1 or 2 or 3): ', end='')
            try:
                userInput = int(input().strip())
            except Exception:
                print(fr + 'Error - Invalid input')
                sys.exit(1)
    else:
        userInput = args.college_id

    if userInput < 1 or userInput > len(allColleges):
        print(fr + f'Error - College id must be between 1 and {len(allColleges)}')
        sys.exit(1)

    userIndex = userInput - 1
    print('\n' + fc + sd + '[' + fm + sb + '*' + fc + sd + '] ' + fg + 'Selected College: ' + fy + allColleges[userIndex])

    # Email
    if args.email:
        userEmail = args.email.strip()
    else:
        if args.dry_run:
            userEmail = 'dryrun@example.com'
        else:
            print('\n' + fc + sd + '[' + fm + sb + '*' + fc + sd + '] ' + fg + 'Enter Your Email: ', end='')
            userEmail = input().strip()

    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", userEmail):
        print(fr + 'Error - Invalid email format')
        sys.exit(1)

    if not args.skip_netcheck:
        _network_precheck(redact=args.redact)
    
    if args.dry_run:
        print('\n' + fc + sd + '[' + fm + sb + '*' + fc + sd + '] ' + fg + 'Dry-run: launching WebDriver only...')
    else:
        print('\n' + fc + sd + '[' + fm + sb + '*' + fc + sd + '] ' + fg + 'Starting, keep this terminal visible for instructions...')

    reg_url = start_url + clg_ids[userIndex]

    start_bot(
        reg_url,
        userEmail,
        allColleges[userIndex],
        userIndex + 1,
        headless=args.headless,
        timeout=max(10, args.timeout),
        browser=args.browser,
        redact=args.redact,
        out_file=args.out_file,
    dry_run=args.dry_run,
    private_window=args.private_window,
    )

if __name__ == '__main__':
    main()
