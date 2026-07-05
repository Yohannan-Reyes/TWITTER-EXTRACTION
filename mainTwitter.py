# -*- coding: utf-8 -*-
"""
Script de autenticación para Twitter/X (Selenium + PyAutoGUI)
Mejorado: Consolidación de importaciones, configuración y manejo de errores.

Settings:
- Chrome Web Driver: https://googlechromelabs.github.io/chrome-for-testing/
- User: Jedi
"""

###############################################################################
# %% Configuración (Constants)
###############################################################################

# Temporizadores y offsets
WEBDRIVER_WAIT = 20
ACTIONS_PAUSE = [0.3, 0.8]
MEDIUM_PAUSE = [1.2, 3]
MOVE_TO = [0.5, 1.2]
TYPE_WRITE_TIME = [0.3, 0.8]
TITLE_BAR_OFFSET = 88
LOGIN_RETRY_MAX = 5
MAX_ERROR_RETRIES = 3
X_POS =[0,241]
Y_POS =[300,968]
BATCH_SIZE = 10

# Credenciales/vi
MAIL = "reyes.a_jm@outlook.com"
PASSWORD = "sdksjh.EWhfDS&*sdd"  # Asegúrate de que la contraseña tenga el mismo nivel de seguridad que el campo
url = "https://x.com/i/jf/onboarding/web?mode=login"
llm_url = "http://127.0.0.1:8081/v1/chat/completions"

EMAIL_SELECTORS = [
    "input[name='username_or_email']",
    "input[autocomplete*='username']",
    "input[id*='username']",
    "input[id*='email']",
]

INVALID_WORDS = [
    "google",
    "apple",
    "phone",
    "facebook",
    "github",
    "microsoft",
    "discord",
    "linkedin",
    "with"
]

VALID_WORDS = [
    "continue",
    "next",
    "ok",
    "okay",
    "submit",
    "verify",
    "proceed",
    "sign in",
    "login",
    "log in"
]

PASSWORD_SELECTORS = [
    "#jf-input-password",                    # Most specific
    "input[name='password']",
    "input[autocomplete='current-password']",
    "input[type='password']",
]

COOKIE_FILE = "x_cookies.pkl"


LIST_OF_ACCOUNTS = ['https://x.com/DrCarlosLomeli',
                    'https://x.com/ea_puerto',
                    'https://x.com/OHarfuch',
                    'https://x.com/RicardoBSalinas',
                    'https://x.com/samuel_garcias',
                    'https://x.com/RicardoBSalinas',
                    'https://x.com/AdrianDeLaGarza',
                    'https://x.com/m_ebrard',
                    'https://x.com/AlvarezMaynez',
                    'https://x.com/colosioriojas',
                    ]

# https://x.com/AnatoliKopadze/status/2068328135611822149

ACCOUNT_LOAD_CHECKS = [
        ("app bar", "[data-testid='app-bar-back']"),
        ("username block", "[data-testid='UserName']"),
        ("avatar", "[data-testid^='UserAvatar-Container']"),
        ("profile description", "[data-testid='UserDescription']"),
        ("profile metadata", "[data-testid='UserProfileHeader_Items']"),
        ("user actions", "[data-testid='userActions']"),
    ]

AD_MARKERS = [
    "Ad",
    "Promoted",
    "Sponsored"
]


SYSTEM_PROMPT = """
You are an expert sentiment analysis model.

Task:
Classify the sentiment of the provided Spanish texts into one of three categories:
Positive, Negative, or Neutral.

Additionally, provide a sentiment intensity score on a continuous scale from
-1.0 (Very Negative) to 1.0 (Very Positive), where 0.0 represents neutrality.

Rules:
1. Positive: 0.1 to 1.0
2. Negative: -1.0 to -0.1
3. Neutral: -0.1 to 0.1
4. Detect sarcasm and irony.
5. If the meaning is ambiguous, infer the overall sentiment.

Return ONLY valid JSON.

Format:

[
  {
    "text": "<original text>",
    "sentiment": "Positive|Negative|Neutral",
    "score": 0.0,
    "reasoning": "<brief explanation>"
  }
]
"""

SUMMARY_SYSTEM_PROMPT = """
You are an expert at summarizing online discussions.

Your task is to continuously update a running summary of a conversation.

The updated summary should:

1. Describe what commenters are collectively telling the original poster.
2. State whether commenters generally support, criticize, disagree with, joke with, or advise the OP.
3. Summarize the dominant themes or arguments.
4. Mention any new topics introduced in the current batch.
5. Describe whether the discussion is shifting direction compared to earlier replies.
6. Describe how the overall tone is evolving (supportive, hostile, sarcastic, polarized, etc.).

Rules:
- Integrate the previous summary with the new replies.
- Do NOT simply list comments.
- Remove redundant information.
- Preserve important trends from earlier batches.
- Keep the summary under 200 words.
- Be concise and objective.

Return ONLY valid JSON.

Format:

{
  "summary": "<updated conversation summary>"
}
"""


###############################################################################
# %% Importaciones
###############################################################################

import undetected_chromedriver as uc
from undetected_chromedriver import Chrome, ChromeOptions
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import NoSuchWindowException
from bs4 import BeautifulSoup
from datetime import datetime, timedelta, timezone
import time, random, pickle, pyautogui, os, json, pandas as pd
import re, math, requests, sys, traceback, gzip

from pathlib import Path
from copy import deepcopy

# from pysentimiento import create_analyzer
# from sentiment_analysis_spanish import sentiment_analysis

###############################################################################
# %% Funciones de Interacción Humanoide
###############################################################################

def human_type(element: WebElement, text: str, min_delay: float = 0.05, max_delay: float = 0.15) -> None:
    """Escribe un texto con pausas aleatorias."""
    if element==None:
        for char in text:
            pyautogui.write(char)
            time.sleep(random.uniform(min_delay, max_delay))
    else:
        if not element.is_displayed():
            print(f"[WARN] Elemento no visible para escribir: {text[:20]}...")
            return
        for char in text:
            element.send_keys(char)
            time.sleep(random.uniform(min_delay, max_delay))


def human_move(x, y, duration=0.7, steps=40):
    start_x, start_y = pyautogui.position()

    # Random control point for a gentle curve
    ctrl_x = (start_x + x) / 2 + random.randint(-80, 80)
    ctrl_y = (start_y + y) / 2 + random.randint(-80, 80)

    for i in range(steps + 1):
        t = i / steps

        # Quadratic Bézier curve
        px = (
            (1 - t) ** 2 * start_x
            + 2 * (1 - t) * t * ctrl_x
            + t ** 2 * x
        )
        py = (
            (1 - t) ** 2 * start_y
            + 2 * (1 - t) * t * ctrl_y
            + t ** 2 * y
        )

        # Tiny hand jitter
        px += random.uniform(-0.7, 0.7)
        py += random.uniform(-0.7, 0.7)

        pyautogui.moveTo(px, py)
        time.sleep(duration / steps)

def move_and_click_element(browser,element,title_bar_offset=TITLE_BAR_OFFSET,
    move_to=MOVE_TO,click=True):
    
    if not element.is_displayed():
        print("[WARN] Elemento no visible para interactuar.")
        return

    rect = element.rect
    window_pos = browser.get_window_position()

    target_x = window_pos["x"] + rect["x"] + rect["width"] // 2
    target_y = (
        window_pos["y"]
        + rect["y"]
        + rect["height"] // 2
        + title_bar_offset
    )

    # Small random variation around the center
    target_x += random.randint(-3, 3)
    target_y += random.randint(-3, 3)

    # Random easing
    tween = random.choice([
        pyautogui.easeInOutQuad,
        pyautogui.easeInOutSine,
        pyautogui.easeOutQuad,
    ])

    duration = random.uniform(*move_to)

    # Occasionally overshoot slightly
    if random.random() < 0.3:
        overshoot_x = target_x + random.randint(-8, 8)
        overshoot_y = target_y + random.randint(-8, 8)

        pyautogui.moveTo(
            overshoot_x,
            overshoot_y,
            duration=duration * 0.8,
            tween=tween,
        )

        pyautogui.moveTo(
            target_x,
            target_y,
            duration=duration * 0.2,
            tween=pyautogui.easeOutQuad,
        )
    else:
        pyautogui.moveTo(
            target_x,
            target_y,
            duration=duration,
            tween=tween,
        )

    if click:
        time.sleep(random.uniform(0.05, 0.2))
        pyautogui.click()

def find_email_input(browser):
    for selector in EMAIL_SELECTORS:
        try:
            element = WebDriverWait(browser,3).until(
                EC.presence_of_element_located((By.CSS_SELECTOR,selector)))

            if element.is_displayed():
                print(f"[OK] Email encontrado: {selector}")
                return element
        except Exception:
            pass

    raise Exception("No se encontró input de email")


def find_continue_button(browser):
    buttons = browser.find_elements(By.XPATH,"//button | //*[@role='button']")
    candidates = []

    for btn in buttons:
        try:
            if not btn.is_displayed():
                continue
            if not btn.is_enabled():
                continue
            text = btn.text.strip()
            if not text:
                continue
            lower = text.lower()

            # quitar proveedores
            if any(word in lower for word in INVALID_WORDS):
                continue
            # buscar acción principal
            if any(word == lower for word in VALID_WORDS):
                candidates.append(btn)

        except Exception:
            pass
    if not candidates:
        raise Exception("No apareció botón Continue/Next")

    # normalmente el primero es el correcto
    btn = candidates[0]

    print(f"[OK] Botón seleccionado: {btn.text}")

    return btn

def find_password_input(browser):
    for selector in PASSWORD_SELECTORS:
        try:
            element = WebDriverWait(browser, 3).until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, selector)
                )
            )

            if element.is_displayed():
                print(f"[OK] Password encontrado: {selector}")
                return element

        except Exception:
            pass

    raise Exception("No se encontró input de contraseña")

def load_cookies(browser):
    browser.get("https://x.com")

    with open(COOKIE_FILE, "rb") as f:
        cookies = pickle.load(f)

    for cookie in cookies:
        try:
            browser.add_cookie(cookie)
        except Exception as e:
            print(f"Skipping cookie {cookie.get('name')}: {e}")
            
    browser.refresh()

def save_cookies(browser):
    with open(COOKIE_FILE, "wb") as f:
        pickle.dump(browser.get_cookies(), f)

def session_is_valid(browser):
    score = 0

    try:
        html = browser.page_source.lower()

        if "/home" in html:
            score += 1

        if "profile" in html:
            score += 1

        if "notifications" in html:
            score += 1

        return score >= 2

    except Exception:
        return False

def wait_for_profile_loaded(browser, timeout=20):
    """
    Wait until X/Twitter profile page is fully loaded.
    """

    found = []
    for name, selector in ACCOUNT_LOAD_CHECKS:
        try:
            element = WebDriverWait(browser, timeout).until(EC.presence_of_element_located(
                    (By.CSS_SELECTOR, selector)))
            if element.is_displayed():
                print(f"[OK] Loaded: {name}")
                found.append(name)
        except Exception:
            print(f"[WAIT] Missing: {name}")
    if len(found) >= 4:
        print("[OK] Profile page confirmed loaded")
        return True
    raise Exception(f"Profile did not load correctly. Found only: {found}")


def extract_metric_from_label(label: str) -> int:
    """
    Extract numeric value from labels like:
    '15 Likes. Like'
    '1.2K reposts. Repost'
    '2M views. View post analytics'
    """

    if not label:
        return 0

    match = re.match(r"([\d.,]+[KMB]?)", label, re.IGNORECASE)

    if not match:
        return 0

    value = match.group(1).upper()

    multipliers = {
        "K": 1_000,
        "M": 1_000_000,
        "B": 1_000_000_000
    }

    suffix = value[-1]

    if suffix in multipliers:
        return int(float(value[:-1].replace(",", "")) * multipliers[suffix])

    return int(float(value.replace(",", "")))


def extract_user_original_posts(html: str, username: str, original_posts:bool=False) -> list:
    """
    Extract only original posts created by the user.
    Excludes reposts, retweets, and shared posts.
    """

    soup = BeautifulSoup(html, "html.parser")
    posts = []


    # inside_more_from_author = False
    
    for cell in soup.find_all(attrs={"data-testid": "cellInnerDiv"}):
    
        if skip_cell_discover_more(cell):
            break
    
        # skip, inside_more_from_author = skip_cell_more_from_author(cell,
        #     inside_more_from_author)
    
        # if skip:
        #     continue

        article = cell.find("article", {"data-testid": "tweet"})
        if article is None:
            continue

        social_context = article.find(attrs={"data-testid": "socialContext"})

        if social_context:
            context_text = social_context.get_text(" ", strip=True).lower()

            if any(word in context_text for word in [
                "reposted",
                "retweeted",
                "shared"
                "pinned"
            ]) and original_posts:
                continue

        user_name = None
        user_handle = None

        user_section = article.find(attrs={"data-testid": "User-Name"})

        if user_section:
            spans = user_section.find_all("span")

            if spans:
                user_name = spans[0].get_text(strip=True)

            links = user_section.find_all("a")

            if links:
                href = links[0].get("href", "")
                user_handle = href.replace("/", "")

        if (user_handle != username) and original_posts:
            continue

        text_node = article.find(attrs={"data-testid": "tweetText"})
        text = text_node.get_text(" ", strip=True) if text_node else ""

        link = None

        for a in article.find_all("a", href=True):
            href = a["href"]

            if "/status/" in href:
                link = "https://x.com" + href
                link = re.sub(r"/photo/\d+$", "", link)
                break

        time_tag = article.find("time")
        date = parse_x_date(time_tag.get("datetime") if time_tag else None)

        replies = 0
        reposts = 0
        likes = 0
        views = 0
        bookmarks = None

        reply_btn = article.find(attrs={"data-testid": "reply"})

        if reply_btn:
            replies = extract_metric_from_label(
                reply_btn.get("aria-label", "")
            )

        repost_btn = article.find(attrs={"data-testid": "retweet"})

        if repost_btn:
            reposts = extract_metric_from_label(
                repost_btn.get("aria-label", "")
            )

        like_btn = article.find(attrs={"data-testid": "like"})

        if like_btn:
            likes = extract_metric_from_label(
                like_btn.get("aria-label", "")
            )

        analytics_link = article.find(
            "a",
            href=lambda h: h and "/analytics" in h
        )

        if analytics_link:
            views = extract_metric_from_label(
                analytics_link.get("aria-label", "")
            )

        posts.append({
            "username": user_name,
            "handle": user_handle,
            "text": text,
            "url": link,
            "date": date,
            "interactions": {
                "replies": replies,
                "reposts": reposts,
                "likes": likes,
                "bookmarks": bookmarks,
                "views": views
            },
            "comments":[],
        })
        
        # Remove duplicate posts by URL
        unique_posts = []
        seen_urls = set()
        
    for post in posts:
        url = post["url"]
    
        if url in seen_urls:
            continue
    
        seen_urls.add(url)
        unique_posts.append(post)
    
    return unique_posts


def extract_profile_data(browser):
    """
    Extract profile information from an X/Twitter profile page.

    Returns:
        dict | None
    """
    try:
        profile = {
            "username": "",
            "handle": "",
            "verified": False,
            "bio": "",
            "location": "",
            "website": "",
            "joined": "",
            "following": "",
            "followers": "",
            "profile_image": "",
            "banner_image": ""
        }
        # ----------------------------
        # USERNAME / HANDLE
        # ----------------------------
        try:
            user = browser.find_element(By.XPATH,"//div[@data-testid='UserName']")
            lines = user.text.split("\n")
            if lines:
                profile["username"] = lines[0]
            for line in lines:
                m = re.search(r"@[\w\d_]+", line)
                if m:
                    profile["handle"] = m.group(0)
                    break
        except:
            pass
        # ----------------------------
        # VERIFIED
        # ----------------------------
        try:
            profile["verified"] = bool(browser.find_elements(By.XPATH,
                    "//svg[@data-testid='icon-verified']"))
        except:
            pass
        # ----------------------------
        # BIO
        # ----------------------------
        try:
            profile["bio"] = browser.find_element(By.XPATH,"//div[@data-testid='UserDescription']").text
        except:
            pass
        # ----------------------------
        # LOCATION
        # ----------------------------
        try:
            profile["location"] = browser.find_element(By.XPATH,"//span[@data-testid='UserLocation']").text
        except:
            pass
        # ----------------------------
        # WEBSITE
        # ----------------------------
        try:
            website = browser.find_element(By.XPATH,"//a[@data-testid='UserUrl']")
            profile["website"] = website.get_attribute("href")
        except:
            pass
        # ----------------------------
        # JOIN DATE
        # ----------------------------
        try:
            profile["joined"] = browser.find_element(By.XPATH,"//a[@data-testid='UserJoinDate']").text
        except:
            pass
        # ----------------------------
        # FOLLOWING
        # ----------------------------
        try:
            following = browser.find_element(By.XPATH,"//a[contains(@href,'/following')]")
            profile["following"] = following.text.split()[0]
        except:
            pass
        # ----------------------------
        # FOLLOWERS
        # ----------------------------
        try:
            followers = browser.find_element(By.XPATH,
                "//a[contains(@href,'/followers') or contains(@href,'/verified_followers')]")
            profile["followers"] = followers.text.split()[0]
        except:
            pass
        # ----------------------------
        # PROFILE IMAGE
        # ----------------------------
        try:
            avatar = browser.find_element(By.XPATH,
                "//div[contains(@data-testid,'UserAvatar-Container')]//img")
            profile["profile_image"] = avatar.get_attribute("src")
        except:
            pass
        # ----------------------------
        # BANNER IMAGE
        # ----------------------------
        try:
            banner = browser.find_element(By.XPATH,"//img[contains(@src,'profile_banners')]")
            profile["banner_image"] = banner.get_attribute("src")
        except:
            pass

        return profile

    except:
        return None



def open_post_new_tab(browser, tweet_id):
    """
    Opens a tweet in a new tab.

    Returns:
        (original_tab, new_tab) or (None, None) on failure.
    """
    try:
        status_id = tweet_id.split("/")[-1]

        article_xpath = (
            f"//article[.//a[contains(@href,'/status/{status_id}')]]"
        )

        # Find article
        article = browser.find_element(
            By.XPATH,
            article_xpath
        )

        # Scroll using offset instead of scrollIntoView
        browser.execute_script(
            """
            const rect = arguments[0].getBoundingClientRect();
            window.scrollBy({
                top: rect.top - 200,
                behavior: 'instant'
            });
            """,
            article
        )

        time.sleep(random.uniform(*ACTIONS_PAUSE))

        # Re-fetch because X may recycle the element after scrolling
        article = browser.find_element(
            By.XPATH,
            article_xpath
        )

        link = article.find_element(
            By.XPATH,
            f".//a[contains(@href,'/status/{status_id}')]"
        )

        original_tab = browser.current_window_handle
        existing_tabs = set(browser.window_handles)

        time.sleep(random.uniform(*ACTIONS_PAUSE))

        # Keep actual Ctrl+click behavior
        ActionChains(browser) \
            .key_down(Keys.CONTROL) \
            .click(link) \
            .key_up(Keys.CONTROL) \
            .perform()

        new_tab = None

        for _ in range(20):
            current_tabs = set(browser.window_handles)
            diff = current_tabs - existing_tabs

            if diff:
                new_tab = diff.pop()
                break

            time.sleep(0.25)

        if new_tab is None:
            raise RuntimeError("New tab was not created.")

        browser.switch_to.window(new_tab)

        return original_tab, new_tab

    except Exception as e:
        print(f"[WARN] Could not open post {tweet_id}: {e}")
        traceback.print_exc()
        return None, None


def close_current_tab(browser, return_to=None):
    """
    Close the current tab and optionally switch back to return_to.
    """
    try:
        if len(browser.window_handles) == 1:
            print("[ERROR] Refusing to close the last browser tab.")
            return False

        browser.close()

        if return_to and return_to in browser.window_handles:
            browser.switch_to.window(return_to)
        else:
            browser.switch_to.window(browser.window_handles[-1])

        return True

    except NoSuchWindowException as e:
        print(f"[ERROR] Window no longer exists: {e}")
        print(f"[ERROR] {traceback.print_exc()}")
        return False

    except Exception as e:
        exc = sys.exception()
        print(f"[ERROR] {type(exc).__name__}: {exc}")
        print(f"[ERROR] {traceback.print_exc()}")
        return False

def is_profile_load_error(browser) -> bool:
    try:
        # Check main error text (most stable signal)
        error_text = browser.find_elements(
            By.XPATH,
            "//span[contains(., 'Something went wrong') and contains(., 'Try reloading')]"
        )

        if error_text:
            return True

        # Backup: check Retry button
        retry_button = browser.find_elements(
            By.XPATH,
            "//button[.//span[contains(., 'Retry')]]"
        )

        if retry_button:
            return True

        return False

    except Exception:
        return False


def scroll_and_collect(browser, username, max_scrolls=100, max_date=None):

    collected = {}

    last_height = 0
    no_change = 0
    stop = False
    profile = extract_profile_data(browser)
    collected['profile'] = profile
    html_archive = {}
    for i in range(max_scrolls):
        if stop:
            break

        html = browser.page_source
        posts = extract_user_original_posts(html, username, original_posts=False)
        ignored_old_post = False
        post_to_ignore = None
        for idx, post in enumerate(posts):
            if max_date and post["date"] and post["date"] < max_date:
                # First old post → possible pinned post
                if not ignored_old_post:
                    next_is_valid = (idx + 1 < len(posts) and posts[idx + 1].get("date")
                        and posts[idx + 1]["date"] and posts[idx + 1]["date"] >= max_date)
                    if next_is_valid:
                        print(f"[INFO] Ignoring likely pinned post:"
                            f"{post['date']} - {post.get('url')}")
                        post_to_ignore = post['url']
                        ignored_old_post = True
                        continue
        
                # If it's not a pinned-post pattern → stop normally
                print(f"[INFO] Reached max_date: {post['date']}")
                stop = True
                break
            
            if (post.get("url") == post_to_ignore) or (username!=post.get('handle')):
                continue
            
            key = post["url"]

            if key and key not in collected:
                print(f"[INFO] Extracting comments for the post {post}")
                # open before scrolling
                if (post.get("url")) and ( (post["interactions"]["likes"]+post["interactions"]["reposts"])>10 or (post["interactions"]["replies"]>0) ):
                    if post.get("url") in 'https://x.com/samuel_garcias/status/2070312256466813334/photo/1' or 'photo/' in post.get("url"):
                        ...
                        time.sleep(random.uniform(*ACTIONS_PAUSE))
                    time.sleep(random.uniform(*ACTIONS_PAUSE))
                    time.sleep(random.uniform(*ACTIONS_PAUSE))
                    try:
                        original_tab, new_tab = open_post_new_tab(browser, post["url"])
                    except Exception as e:
                        print(f"[WARN] Could not open post {post['url']}: {e}")
                        exc = sys.exception()
                        print(f"[ERROR] {type(exc).__name__}: {exc}")
                        print(f"[ERROR] {traceback.print_exc()}")
                        original_tab, new_tab = open_post_new_tab(browser, post["url"])
                    # TODO: store parent tab
                    ...
                    ## scroll down and collect comments.
                    results = scrape_thread(browser)
                    post['comments'] = results
                    html_archive[post["url"]] = browser.page_source
                    
                    ## Close tab when done.
                    close_current_tab(browser, original_tab)
                collected[key] = post
                print(f"[INFO] {len(collected)}: {post['url']} {key}")
                
                if idx%10==0:
                    with open(f"user_posts_{username}.json", "w", encoding="utf-8") as f:
                        json.dump(collected,f,ensure_ascii=False,indent=2,default=str)
                        
                    with gzip.open(f"user_posts_{username}_html.json.gz", "wt", encoding="utf-8") as f:
                        json.dump(html_archive, f)
                
        if stop:
            break

        # Real mouse scroll
        time.sleep(random.uniform(*ACTIONS_PAUSE))
        pyautogui.moveTo(random.uniform(*X_POS), random.uniform(*Y_POS), duration=random.uniform(*MOVE_TO))
        pyautogui.scroll(int(-1000*random.uniform(*MOVE_TO)))

        time.sleep(random.uniform(*ACTIONS_PAUSE))

        height = browser.execute_script("return document.body.scrollHeight")

        if height == last_height:
            no_change += 1
        else:
            no_change = 0

        last_height = height

        if no_change >= 5:
            print("No more posts loaded")
            break
        
        with gzip.open(f"user_posts_{username}_html.json.gz", "wt", encoding="utf-8") as f:
            json.dump(html_archive, f)

    return list(collected.values())

def parse_x_date(date_string):
    """
    Convert X/Twitter ISO date string to datetime.
    Example:
    2020-09-07T17:28:12.000Z
    """

    if not date_string:
        return None

    return datetime.fromisoformat(
        date_string.replace("Z", "+00:00")
    )


def extract_tweet_data(tweet, is_main_post=False, depth=0):
    try:
        # USER BLOCK
        user_block = tweet.find_element("xpath", ".//div[@data-testid='User-Name']")
        user_text = user_block.text.split("\n")

        username = user_text[0] if len(user_text) > 0 else ""
        handle = ""
        if len(user_text) > 1:
            handle_match = re.search(r"@[\w\d_]+", user_text[1])
            handle = handle_match.group(0) if handle_match else ""

        # TEXT
        text = ""
        try:
            text_el = tweet.find_element("xpath", ".//div[@data-testid='tweetText']")
            text = text_el.text
        except:
            pass

        # DATETIME
        datetime_val = ""
        url = ""
        try:
            time_el = tweet.find_element("xpath", ".//time")
            datetime_val = time_el.get_attribute("datetime")
            
            link_el = time_el.find_element("xpath", "./parent::a")
            href = link_el.get_attribute("href")
            if href:
                url = href
        except:
            pass

        # MEDIA
        images, videos, gifs = [], [], []

        # images
        img_els = tweet.find_elements("xpath", ".//img[contains(@src,'pbs.twimg.com')]")
        for img in img_els:
            src = img.get_attribute("src")
            if "video_thumb" in src:
                videos.append(src)
            elif "ext_tw_video_thumb" in src:
                videos.append(src)
            else:
                images.append(src)

        # GIF detection (X uses video tags internally)
        gif_els = tweet.find_elements("xpath", ".//div[@data-testid='gifPlayer']")
        for g in gif_els:
            gifs.append("gif_detected")

        # URL
        url = ""
        try:
            link_el = time_el.find_element("xpath", "./parent::a")
            href = link_el.get_attribute("href")
            if href:
                url = href
        except:
            pass


        return {
            "username": username,
            "handle": handle,
            "text": text,
            "datetime": datetime_val,
            'url': url,
            "media": {
                "images": list(set(images)),
                "videos": list(set(videos)),
                "gifs": gifs
            },
            "depth": depth,
            "is_main_post": is_main_post
        }

    except:
        return None


def scrape_thread(browser):

    results = []
    seen = set()

    last_height = browser.execute_script("return document.body.scrollHeight")
    no_change = 0

    # first tweet is main post
    main_post_captured = False
    discover_more = False
    time.sleep(random.uniform(*MEDIUM_PAUSE))
    pyautogui.moveTo(random.uniform(*X_POS), random.uniform(*Y_POS), duration=random.uniform(*MOVE_TO))
    while True:
        
        pyautogui.scroll(int(-1000 * random.uniform(*ACTIONS_PAUSE)))
        if random.randint(0, 4) == 1:
            pyautogui.moveTo(random.uniform(*X_POS), random.uniform(*Y_POS), duration=random.uniform(*MOVE_TO))
            time.sleep(random.uniform(*ACTIONS_PAUSE))

        # handle dynamic expansion
        expand_hidden_replies(browser)
        cells = browser.find_elements("css selector",
            "div[data-testid='cellInnerDiv']")
        
        # inside_more_from_author = False
        
        for cell in cells:
            try:
                cell_text = cell.text.strip()
                
                # # Detect "More From This Author"
                # if "More From This Author" in cell_text:
                #     inside_more_from_author = True
                #     continue
                
                # # Detect "See more" button that ends the section
                # if inside_more_from_author:
                #     try:
                #         see_more_buttons = cell.find_elements("css selector","a[href^='/i/user/']")
                        
                #         if see_more_buttons:
                #             if "See more" in see_more_buttons[0].text:
                #                 inside_more_from_author = False
                #         continue
                #     except:
                #         # Still inside recommendation section
                #         continue
                # Discover more detection
                if "Discover more" in cell_text:
                    discover_more = True
                    no_change = 999
                    continue

                    
                # Get tweet inside this cell
                try:
                    t = cell.find_element("css selector","article[data-testid='tweet']")
                except:
                    continue
                
                text_signature = t.text.strip()
                if not text_signature:
                    continue

                tweet_text = t.text.strip()
                if any(marker in tweet_text.splitlines()
                    for marker in AD_MARKERS):
                    continue

                if text_signature in seen:
                    continue
                seen.add(text_signature)

                # depth estimation
                depth = estimate_depth(t)

                # main post detection (first unique tweet seen)
                is_main = False
                if not main_post_captured:
                    is_main = True
                    depth = 0
                    main_post_captured = True

                data = extract_tweet_data(t,is_main_post=is_main,depth=depth)

                if data:
                    results.append(data)
                else:
                    break

            except:
                continue

        # scroll stability check
        height = browser.execute_script("return document.body.scrollHeight")

        if height == last_height:
            no_change += 1
        else:
            no_change = 0
            last_height = height

        if no_change >= 5:
            print("No more content loading")
            break

    return results


def estimate_depth(tweet):
    try:
        # heuristic 1: look for reply indentation container
        containers = tweet.find_elements(
            "xpath",
            ".//div[contains(@style,'margin-left') or contains(@style,'padding-left')]"
        )
        if containers:
            return 1  # shallow reply

        # heuristic 2: check if it's inside a reply thread marker
        reply_marker = tweet.find_elements(
            "xpath",
            ".//div[contains(text(),'Replying to')]"
        )
        if reply_marker:
            return 1

        return 0
    except:
        return 0


def click_show_more_replies(browser):
    try:
        buttons = browser.find_elements(
            "xpath",
            "//span[contains(text(),'Show more replies')]"
        )
        for b in buttons:
            browser.execute_script("arguments[0].click();", b)
            time.sleep(1.2)
    except:
        pass
    
def expand_hidden_replies(browser):
    try:
        buttons = browser.find_elements(
            "xpath",
            "//button[.//span[contains(text(),'Show')]]"
        )

        for button in buttons:
            try:
                text = button.text.strip().lower()

                if any(
                    phrase in text
                    for phrase in [
                        "show more replies",
                        "show probable spam",
                        "show additional replies",
                        "show replies"
                    ]
                ):
                    browser.execute_script(
                        "arguments[0].scrollIntoView({block:'center'});",
                        button
                    )

                    browser.execute_script(
                        "arguments[0].click();",
                        button
                    )

                    print(f"Expanded: {text}")
                    time.sleep(1.5)

            except Exception:
                continue

    except Exception:
        pass

def skip_cell_more_from_author(cell, inside_more_from_author):
    text = cell.get_text(" ", strip=True)

    if "More From This Author" in text:
        return True, True
    
    if inside_more_from_author:
        see_more = cell.find("a",
            href=lambda h: h and h.startswith("/i/user/"))
        if see_more and "See more" in see_more.get_text(" ", strip=True):
            return False, True
        
        return True, True
    
    return False, False

def skip_cell_discover_more(cell):
    text = cell.get_text(" ", strip=True)

    return (
        "Discover more" in text and
        "Sourced from across X" in text
    )

def process_saved_posts():
    input_files = sorted(Path(".").glob("user_posts_*.json"))

    processed_dir = Path("processed_posts")
    has_processed_dir = processed_dir.exists() and processed_dir.is_dir()

    for json_file in input_files:

        if has_processed_dir:
            processed_file = processed_dir / f"{json_file.stem}_processed.json"

            if processed_file.exists():
                print(f"[SKIP] {json_file.name} already processed.")
                continue

        print(f"[PROCESS] {json_file.name}")

        with open(json_file, "r", encoding="utf-8") as f:
            posts = json.load(f)

        # ------------------------------------
        # Your processing code goes here
        # processed_posts = ...
        # ------------------------------------

        processed_posts = posts  # placeholder

        processed_dir.mkdir(exist_ok=True)

        output_file = processed_dir / f"{json_file.stem}_processed.json"

        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(processed_posts, f, ensure_ascii=False, indent=2)

def mainProcessor():
    ...
    
    input_files = sorted(Path(".").glob("user_posts_*.json"))

    processed_dir = Path("processed_posts")
    has_processed_dir = processed_dir.exists() and processed_dir.is_dir()
    
    for json_file in input_files:
    
        if has_processed_dir:
            processed_file = processed_dir / f"{json_file.stem}_processed.json"
    
            if processed_file.exists():
                print(f"[SKIP] {json_file.name} already processed.")
                continue
    
        print(f"[PROCESS] {json_file.name}")
    
        with open(json_file, "r", encoding="utf-8") as f:
            posts = json.load(f)
        
        ...
        # filter duplicated posts
        posts = merge_duplicate_posts(posts)
        
        # ------------------------------------
        for post_idx, post in enumerate(posts):
            
            if post["comments"].__len__() < 1:
                continue
            
            comments = post["comments"]
            context = None
            replies = []
            prompt = "Analyze the following comments:\n\n"
            
            for i, comment in enumerate(comments):
                if comment['is_main_post']:
                    context = comment.copy()
                    continue
                # Elif is from the same author skip (continue)
                elif comment["username"] == post["username"]:
                    continue
                else:
                    replies.append((i, comment))
            
            replies.reverse() # Process from oldest to newest
            conversation_summary = "No replies have been processed yet."
            conversation_summaries = []
            
            for start in range(0, len(replies), BATCH_SIZE):
                batch = replies[start:start + BATCH_SIZE]
                
                # -------------------------
                # 1. Sentiment Analysis
                # -------------------------
                
                # build structured input with IDs
                batch_input = [{"id": idx,"text": c["text"]} for idx, c in batch]
                prompt = f"""Original post:

{context['text']}

Conversation summary so far:

{conversation_summary}

Analyze the sentiment of the following replies considering the original post as context.

Return ONLY valid JSON.

Replies:
{json.dumps(batch_input, ensure_ascii=False, indent=2)}"""
                payload = {"model": "Qwen3VL-8B-Uncensored-HauhauCS-Aggressive-Q4_K_M.gguf",
                    "messages": [{"role": "system","content": SYSTEM_PROMPT,},
                        {"role": "user","content": prompt,}],
                    "temperature": 0,}
                response = requests.post(llm_url, json=payload)
                response.raise_for_status()
                print(f"[INFO] Processing comments for sentiment analysis. Batch {start}")
                sentiment_results = json.loads(response.json()["choices"][0]["message"]["content"])
                # 3. Attach results back to original comments
                
                for answer_id, result in enumerate(sentiment_results):
                    answer_id = batch[answer_id][0]
                    comments[answer_id]["sentiment"] = result["sentiment"]
                    comments[answer_id]["score"] = result["score"]
                    comments[answer_id]["reasoning"] = result.get("reasoning", "")
                    ...
            
                # -------------------------
                # 2. Update Conversation Summary
                # -------------------------
                summary_batch = [{"text": comments[idx]["text"],
                        "sentiment": comments[idx]["sentiment"],
                        "score": comments[idx]["score"]}
                     for idx, _ in batch]
                
                summary_prompt = f"""Original post:

{context['text']}

Current conversation summary:

{conversation_summary}

The following replies have just been analyzed:

{json.dumps(summary_batch, ensure_ascii=False, indent=2)}

Update the conversation summary."""
                
                payload = {"model": "Qwen3VL-8B-Uncensored-HauhauCS-Aggressive-Q4_K_M.gguf","messages": 
                           [{"role": "system","content": SUMMARY_SYSTEM_PROMPT,},
                            {"role": "user","content": summary_prompt,},
                    ],"temperature": 0,}
                response = requests.post(llm_url, json=payload)
                response.raise_for_status()
                
                summary_result = json.loads(response.json()["choices"][0]["message"]["content"])
                conversation_summary = summary_result["summary"]
                
            post["comments"] = comments
            posts[post_idx] = post
        # ------------------------------------
        
        processed_posts = posts  # placeholder
        processed_dir.mkdir(exist_ok=True)
        output_file = processed_dir / f"{json_file.stem}_processed.json"
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(processed_posts, f, ensure_ascii=False, indent=2)
        
        
        
        
        
    # analyzer = create_analyzer(task="sentiment", lang="es")

    # analyzer.predict("Qué gran jugador es Messi")
    # # returns AnalyzerOutput(output=POS, probas={POS: 0.998, NEG: 0.002, NEU: 0.000})
    # analyzer.predict("Esto es pésimo")
    # # returns AnalyzerOutput(output=NEG, probas={NEG: 0.999, POS: 0.001, NEU: 0.000})
    # analyzer.predict("Qué es esto?")
    # # returns AnalyzerOutput(output=NEU, probas={NEU: 0.993, NEG: 0.005, POS: 0.002})
    
    
    # analyzer.predict("El servicio fue terrible.")

    # analyzer.predict("La película estuvo bien, nada especial.")

    # analyzer.predict("Qué es esto?")
    
    # sentiment = sentiment_analysis.SentimentAnalysisSpanish()
    # print(sentiment.sentiment("me gusta la tombola es genial"))
    
    # Excelente servicio, me dejaron esperando 3 horas.


def analyze_sentiment(post,client):

    prompt = f"""
Analyze the sentiment of the comments for the following social media post.

Return ONLY valid JSON.

Format:
{{
  "overall_sentiment": "positive|neutral|negative|mixed",
  "summary": "...",
  "positive_ratio": 0.0,
  "negative_ratio": 0.0,
  "neutral_ratio": 0.0
}}

Post:
{post['text']}

Comments:
{json.dumps(post['comments'], ensure_ascii=False)}
"""

    response = client.chat.completions.create(
        model="Qwen",
        messages=[{
                "role": "system",
                "content": "You are an expert sentiment analyst. Always return valid JSON only."
            },{
                "role": "user",
                "content": prompt
            }
        ],
        # temperature=0,
    )

    return json.loads(response.choices[0].message.content)

def merge_duplicate_posts(posts):
    merged = {}

    for post in posts:
        if post == 'profile':
            continue
        post = posts[post]
        url = post["url"]

        if url not in merged:
            merged[url] = deepcopy(post)
            continue

        existing = merged[url]

        # Keep non-empty text
        if not existing["text"] and post["text"]:
            existing["text"] = post["text"]

        # Keep maximum interaction values
        for key, value in post["interactions"].items():
            if value is None:
                continue

            current = existing["interactions"].get(key)

            if current is None or value > current:
                existing["interactions"][key] = value

        # Merge comments, removing duplicates by URL
        seen = {c["url"] for c in existing["comments"] if c.get("url")}

        for comment in post.get("comments", []):
            comment_url = comment.get("url")

            if comment_url not in seen:
                existing["comments"].append(comment)
                if comment_url:
                    seen.add(comment_url)

    return list(merged.values())

def mainExporter():
    """
    Reads processed_posts/*_processed.json and exports every analyzed
    reply into a single JSON file.
    """

    processed_dir = Path("processed_posts")

    if not processed_dir.exists():
        print("[ERROR] processed_posts directory not found.")
        return

    input_files = sorted(processed_dir.glob("*_processed.json"))

    exported = []

    for json_file in input_files:
        print(f"[READ] {json_file.name}")

        with open(json_file, "r", encoding="utf-8") as f:
            posts = json.load(f)

        for post in posts:

            comments = post.get("comments", [])

            # Find original post (context)
            context = None
            for comment in comments:
                if comment.get("is_main_post"):
                    context = comment
                    break

            if context is None:
                continue

            # Export every analyzed reply
            for comment in comments:

                if comment.get("is_main_post"):
                    continue

                if "sentiment" not in comment:
                    continue

                exported.append({
                    "source_file": json_file.name,

                    "post_username": post.get("username"),
                    "post_handle": post.get("handle"),
                    "post_datetime": post.get("datetime"),
                    "post_url": post.get("url"),

                    "context": context.get("text"),

                    "reply_username": comment.get("username"),
                    "reply_handle": comment.get("handle"),
                    "reply_datetime": comment.get("datetime"),
                    "reply_url": comment.get("url"),
                    "reply_text": comment.get("text"),

                    "sentiment": comment.get("sentiment"),
                    "score": comment.get("score"),
                    "reasoning": comment.get("reasoning", "")
                })

    output_file = Path("all_processed_comments.json")

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(exported, f, ensure_ascii=False, indent=2)

    print(f"[DONE] Exported {len(exported)} analyzed comments to {output_file}")










###############################################################################
# %% Funciones de Configuración
###############################################################################

def setup_browser():
    """Configura e inicia el navegador Chrome."""
    options = ChromeOptions()
    # options = Options()

    options.add_argument("--start-maximized")
    # # options.add_argument("--window-size=1920,1080")
    # # options.add_argument(f'--window-position=0,0')
    # options.add_argument('--font-render-hinting=none')
    # options.add_argument('--font-render-hinting=full')
    # options.add_argument("--no-sandbox") # Evita errores de permisos en algunos servidores
    # options.add_argument("--disable-dev-shm-usage") # Ahorra memoria RAM
    
    # options.add_argument("--disable-blink-features=AutomationControlled")
    # options.add_experimental_option("excludeSwitches", ["enable-automation"])
    # options.add_experimental_option("useAutomationExtension", False)

    # user_agents = [
    # "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36"
    # ]
    
    # options.add_argument(f'--user-agent={random.choice(user_agents)}')
    
    # # 4. Simular características de hardware y plugins (Fingerprints)
    # # options.add_argument("--headless=new")
    # options.add_argument("--disable-gpu")
    # options.add_argument("--no-zygote")
    # options.add_argument("--disable-features=ImprovedCookieControls,SameSiteByDefaultCookies,SecureContextSuggestClientHints")
    # options.add_argument("--lang=en-US,en;q=0.9")
    # # Simular que tiene una tarjeta de red normal (evita detección de interfaces virtuales)
    # options.add_argument("--disable-dev-shm-usage")
    # options.add_argument("--disable-software-rasterizer")
    

    # # 6. Configurar la navegación para parecer más natural (opcional avanzado)
    # # Esto hace que las pestañas se cierren solo cuando sea necesario, etc.
    
    # options.add_experimental_option("prefs", {
    #     "profile.managed_default_content_settings": {
    #         "images": 2,
    #         "javascript": 1,
    #         "plugins": 2,
    #         "fonts": 2,
    #         "pepperflash": 2
    #     },
    #     "profile.default_content_settings": {
    #         "images": 2,
    #         "javascript": 1,
    #         "plugins": 2,
    #         "fonts": 2,
    #         "pepperflash": 2
    #     }
    # })
    
    # # Simular RAM y CPU específicos (ajusta según tu PC real)
    # options.add_experimental_option("excludeSwitches", ["enable-automation"])
    # options.add_experimental_option("useAutomationExtension", False)
    
    
    try:
        # browser = webdriver.Chrome(options=options)
        # print("[INFO] Navegador iniciado correctamente.")

        # browser.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
        #     "source": """
        #     Object.defineProperty(navigator, 'webdriver', {
        #         get: () => undefined
        #     });
        #     // Simular plugins y hardware
        #     Object.defineProperty(navigator, 'plugins', {
        #         get: () => [1, 2, 3, 4, 5]
        #     });
        #     Object.defineProperty(navigator, 'languages', {
        #         get: () => ['en-US', 'es-ES', 'en']
        #     });
        #     """
        # })
        # browser.execute_cdp_cmd("Network.setExtraHTTPHeaders", {
        #     "headers": {
        #         "Accept-Language": "en-US,en;q=0.9",
        #         "Accept-Encoding": "gzip, deflate, br"
        #     }
        # })
        
        # # Inyectar scripts para simular hardware exacto
        # browser.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
        #     "source": """
        #     // Simular CPU y RAM realistas
        #     Object.defineProperty(navigator, 'hardwareConcurrency', { get: () => 8 }); // 8 núcleos
        #     Object.defineProperty(navigator, 'deviceMemory', { get: () => 8 }); // 8 GB RAM
        #     Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
        #     Object.defineProperty(navigator, 'languages', { get: () => ['es-ES', 'en-US'] });
        #     Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3, 4, 5] });
        #     """
        # })
        browser = Chrome(options=options,version_main=149)
        # browser = UndetectedChromium()
        
        return browser
    except Exception as e:
        print(f"[ERROR] Falló al iniciar Chrome: {e}")
        print("[INFO] Intentando usar Chrome sin opciones personalizadas...")
        return webdriver.Chrome()


# Si lo que buscas es que Selenium se comporte exactamente como tu Brave real, 
# te conviene arrancar Selenium usando el binario y perfil de Brave que ya tienes:

# from selenium import webdriver
# from selenium.webdriver.chrome.options import Options

# options = Options()

# # Ejecutable de Brave
# options.binary_location = r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe"

# # Perfil de Brave
# options.add_argument(
#     r"--user-data-dir=C:\Users\bigre\AppData\Local\BraveSoftware\Brave-Browser\User Data"
# )
# options.add_argument("--profile-directory=Default")

# driver = webdriver.Chrome(options=options)

# De esa forma Selenium hereda: Cookies. Extensiones. Configuración de Brave. User-Agent.
# Idioma. Muchas preferencias de navegación.







###############################################################################
# %% Lógica Principal
###############################################################################

def mainExtractor():
    """Función principal que orquesta el inicio y el login."""
    print("[INFO] Iniciando navegador...")
    max_date = datetime.now(timezone.utc) - timedelta(days=180)
    
    browser = setup_browser()
    browser.maximize_window()
    wait = WebDriverWait(browser, WEBDRIVER_WAIT)
    time.sleep(random.uniform(*ACTIONS_PAUSE))
    
    try_login = True
    
    if os.path.exists(COOKIE_FILE):
        print("[OK] Cookie file found. Restoring session...")
        load_cookies(browser)
        time.sleep(random.uniform(*MEDIUM_PAUSE))
        time.sleep(random.uniform(*MEDIUM_PAUSE))
        if session_is_valid(browser):
            print("[OK] Session restored successfully.")
            time.sleep(3)
            save_cookies(browser)
            print("[OK] Cookies saved.")
            try_login = False
        else:
            print("[WARNING] Cookies are invalid or expired.")
    else:
        print("[WARNING] No cookie file found.")
    
    time.sleep(3)
    if session_is_valid(browser):
        print("[OK] Session restored successfully.")
        try_login = False
    
    login_retry = 0
    print(f"[INFO] Configurado para {LOGIN_RETRY_MAX} reintentos.")
    
    # Bucle principal de intentos
    while (login_retry < LOGIN_RETRY_MAX) and (try_login):
        try:
            browser.get(url)
            email = find_email_input(browser)
            move_and_click_element(browser, email)
            time.sleep(random.uniform(*ACTIONS_PAUSE))
            email.clear()
            human_type(email, MAIL, min_delay=TYPE_WRITE_TIME[0] / 10,
                max_delay=TYPE_WRITE_TIME[1] / 10)
    
            print("[OK] Correo ingresado")
            
            # ----------------------
            # buscar Continue
            # ----------------------
            try:
                continue_btn = None
                time.sleep(1)
                continue_btn = find_continue_button(browser)
                move_and_click_element(browser,continue_btn)
                print("[OK] Continue presionado")
            except Exception as e:
                print("[ERROR] Boton de continuar no encontrando, buscando el campo de password")
                print(f"[ERROR] error: {e}")
                
            # ----------------------
            # buscar Password
            # ----------------------
            password_input = find_password_input(browser)
            # Pausa aleatoria para simular comportamiento humano antes de hacer clic
            time.sleep(random.uniform(*ACTIONS_PAUSE))
            move_and_click_element(browser, password_input)
            human_type(password_input, PASSWORD)
            time.sleep(random.uniform(*ACTIONS_PAUSE))
            
            # ----------------------
            # buscar Continue
            # ----------------------
            try:
                continue_btn = None
                time.sleep(1)
                continue_btn = find_continue_button(browser)
                move_and_click_element(browser,continue_btn)
                print("[OK] Continue presionado")
            except Exception as e:
                print("[ERROR] Boton de continuar no encontrando, buscando el campo de password")
                print(f"[ERROR]: {e}")

            print("[OK] Session started successfully.")
            time.sleep(3)
            save_cookies(browser)
            print("[OK] Cookies saved.")
            
        except Exception as e:
            print(f"[ERROR] Excepción durante login (Intento {login_retry + 1}): {e}")
            login_retry += 1
            time.sleep(random.uniform(*ACTIONS_PAUSE))
            
    else:
        if login_retry >= LOGIN_RETRY_MAX:
            print(f"[FATAL] Se agotaron los {LOGIN_RETRY_MAX} reintentos.")
            browser.quit()
        else:
            print("[OK] Using session restored from cookies")
    
    # Main loop for search in each account.
    for acc in LIST_OF_ACCOUNTS:
        
        pyautogui.hotkey("ctrl", "l")
        time.sleep(random.uniform(*ACTIONS_PAUSE))
        human_type(None, acc)
        time.sleep(random.uniform(*ACTIONS_PAUSE))
        pyautogui.press("enter")
        time.sleep(random.uniform(*ACTIONS_PAUSE))
        
        wait_for_profile_loaded(browser)
        time.sleep(random.uniform(*MEDIUM_PAUSE))
        if is_profile_load_error(browser):
            pyautogui.keyDown("f5")
            time.sleep(random.uniform(*ACTIONS_PAUSE))
            pyautogui.keyUp("f5")
            
            if is_profile_load_error(browser):
                print(f"[ERROR] Cannot load profile for {acc}")
                continue
        ... 
        # html = browser.page_source
        # original_posts = extract_user_original_posts(html,acc.split('/')[-1])        
        posts = scroll_and_collect(browser,username=acc.split('/')[-1],
        max_scrolls=2000, max_date=max_date)
        ...
        with open(f"user_posts_{acc.split('/')[-1]}.json", "w", encoding="utf-8") as f:
            json.dump(posts,f,ensure_ascii=False,indent=2,default=str)
    
    # Esperar un momento antes de cerrar o continuar
    ...
    time.sleep(5)
    # browser.quit()

if __name__ == "__main__":
    mainExtractor()
    mainProcessor()
    mainExporter()

###############################################################################
# %% END
###############################################################################
# EOF
