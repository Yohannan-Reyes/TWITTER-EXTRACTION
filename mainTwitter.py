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
MOVE_TO = [0.5, 1.2]
TYPE_WRITE_TIME = [0.3, 0.8]
TITLE_BAR_OFFSET = 88
LOGIN_RETRY_MAX = 5

# Credenciales
MAIL = "<>"
PASSWORD = "<>"  # Asegúrate de que la contraseña tenga el mismo nivel de seguridad que el campo
url = "https://x.com/i/jf/onboarding/web?mode=login"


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


LIST_OF_ACCOUNTS = ['https://x.com/victorpaezc',
                    'https://x.com/DrCarlosLomeli',
                    'https://x.com/_KarlaDiaz_']

# https://x.com/AnatoliKopadze/status/2068328135611822149

ACCOUNT_LOAD_CHECKS = [
        ("app bar", "[data-testid='app-bar-back']"),
        ("username block", "[data-testid='UserName']"),
        ("avatar", "[data-testid^='UserAvatar-Container']"),
        ("profile description", "[data-testid='UserDescription']"),
        ("profile metadata", "[data-testid='UserProfileHeader_Items']"),
        ("user actions", "[data-testid='userActions']"),
    ]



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

import time, random, pickle, pyautogui, os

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


def move_and_click_element(browser: WebDriver, element: WebElement,
    title_bar_offset: int = TITLE_BAR_OFFSET, move_to: tuple = MOVE_TO, 
    click: bool = True) -> None:
    """
    Mueve el cursor del sistema (PyAutoGUI) al centro del elemento y hace clic.
    """
    if not element.is_displayed():
        print(f"[WARN] Elemento no visible para interactuar.")
        return

    # Obtener posición del elemento y ventana
    rect = element.rect
    window_pos = browser.get_window_position()

    # Calcular coordenadas absolutas
    x = window_pos['x'] + rect['x'] + rect['width'] // 2
    y = window_pos['y'] + rect['y'] + rect['height'] // 2 + title_bar_offset

    # Mover y hacer clic (si es necesario)
    pyautogui.moveTo(x, y, duration=random.uniform(*move_to))
    if click:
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

def main():
    """Función principal que orquesta el inicio y el login."""
    print("[INFO] Iniciando navegador...")
    browser = setup_browser()
    browser.maximize_window()
    wait = WebDriverWait(browser, WEBDRIVER_WAIT)
    time.sleep(random.uniform(*ACTIONS_PAUSE))
    browser.get("https://x.com")
    
    try_login = True
    
    if os.path.exists(COOKIE_FILE):
        print("Cookie file found. Restoring session...")
        load_cookies(browser)
        if session_is_valid(browser):
            print("Session restored successfully.")
            time.sleep(3)
            save_cookies(browser)
            print("Cookies saved.")
            try_login = False
        else:
            print("Cookies are invalid or expired.")
    else:
        print("No cookie file found.")
    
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
                print("Boton de continuar no encontrando, buscando el campo de password")
                print(f"error: {e}")
                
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
                print("Boton de continuar no encontrando, buscando el campo de password")
                print(f"error: {e}")

            print("Session started successfully.")
            time.sleep(3)
            save_cookies(browser)
            print("Cookies saved.")
            
        except Exception as e:
            print(f"[ERROR] Excepción durante login (Intento {login_retry + 1}): {e}")
            login_retry += 1
            time.sleep(random.uniform(*ACTIONS_PAUSE))
            
    else:
        print(f"[FATAL] Se agotaron los {LOGIN_RETRY_MAX} reintentos.")
        browser.quit()
        return
    
    # Main loop for search in each account.
    for acc in LIST_OF_ACCOUNTS:
        
        pyautogui.hotkey("ctrl", "l")
        time.sleep(random.uniform(*ACTIONS_PAUSE))        
        human_type(None, acc)
        time.sleep(random.uniform(*ACTIONS_PAUSE))
        pyautogui.press("enter")
        time.sleep(random.uniform(*ACTIONS_PAUSE))
    
    wait_for_profile_loaded(browser)
    
    
    
    
    # Esperar un momento antes de cerrar o continuar
    time.sleep(5)
    browser.quit()

if __name__ == "__main__":
    main()


###############################################################################
# %% Lógica Principal
###############################################################################
# EOF
