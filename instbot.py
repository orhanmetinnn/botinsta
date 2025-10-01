# insta_nav_only.py
import os
import time
import random
import logging
from typing import Tuple
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
import os
# ---------- Ayarlar ----------
EXCEL_PATH = "Almanya Lift Data_cleaned.xlsx"
INSTAGRAM_COLUMN = "Instagram"   # Excel'deki kolon adı (büyük/küçük harfe dikkat)
DEBUG_DIR = "debug_pages"
PROFILE_URL_TEMPLATE = "https://www.instagram.com/{handle}/"
# -------------------------------

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s: %(message)s")
os.makedirs(DEBUG_DIR, exist_ok=True)

def human_sleep(a=1.0, b=2.5):
    """Rastgele insan-benzeri bekleme"""
    t = random.uniform(a, b)
    logging.debug(f"sleeping {t:.2f}s")
    time.sleep(t)
def make_driver() -> webdriver.Chrome:
    # Burada chromedriver.exe aynı klasörde varsayıldı
    chromedriver_path = os.path.join(os.getcwd(), "chromedriver.exe")

    chrome_options = Options()
    chrome_options.add_argument("--start-maximized")
    # headless kapalı tutulmalı tarayıcı açık kalması için
    # chrome_options.add_argument("--headless")  # KAPALI

    service = Service(executable_path=chromedriver_path)
    driver = webdriver.Chrome(service=service, options=chrome_options)
    driver.set_page_load_timeout(60)
    return driver

def save_debug_page(driver, filename_prefix="debug"):
    timestamp = int(time.time())
    html_path = os.path.join(DEBUG_DIR, f"{filename_prefix}_{timestamp}.html")
    png_path = os.path.join(DEBUG_DIR, f"{filename_prefix}_{timestamp}.png")
    try:
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(driver.page_source)
        driver.save_screenshot(png_path)
        logging.info(f"Saved debug files: {html_path}, {png_path}")
    except Exception as e:
        logging.exception("Failed saving debug files: %s", e)

def login_instagram(driver, username: str, password: str, wait_after_login=5) -> bool:
    """Instagram'a giriş yap. Başarılıysa True döner."""
    try:
        driver.get("https://www.instagram.com/accounts/login/")
        WebDriverWait(driver, 20).until(EC.presence_of_element_located((By.NAME, "username")))
        human_sleep(1.0, 2.0)

        # username
        user_input = driver.find_element(By.NAME, "username")
        user_input.clear()
        for ch in username:
            user_input.send_keys(ch)
            time.sleep(random.uniform(0.02, 0.12))
        human_sleep(0.3, 0.8)

        # password
        pw_input = driver.find_element(By.NAME, "password")
        pw_input.clear()
        for ch in password:
            pw_input.send_keys(ch)
            time.sleep(random.uniform(0.02, 0.12))
        human_sleep(0.5, 1.0)

        # submit
        pw_input.send_keys(Keys.ENTER)

        # giriş sonrası olası "Save Your Login Info?" ve "Turn on Notifications" popup'larını bekleyip kapat
        WebDriverWait(driver, 20).until(EC.url_contains("/"))
        human_sleep(2.0, 4.0)

        # Bunlara müdahale et (opsiyonel, çıkarsa kapat)
        try:
            # "Save Your Login Info?" -> Not Now
            not_now = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, "//button[contains(., 'Not Now') or contains(., 'Şimdi Değil')]"))
            )
            not_now.click()
            human_sleep(0.5, 1.2)
        except Exception:
            pass

        try:
            # Notifications popup "Not Now"
            not_now2 = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, "//button[contains(., 'Not Now') or contains(., 'Şimdi Değil')]"))
            )
            not_now2.click()
        except Exception:
            pass

        logging.info("Login attempt finished, waiting a bit to stabilize.")
        time.sleep(wait_after_login)
        return True
    except Exception as e:
        logging.exception("Login failed: %s", e)
        save_debug_page(driver, "login_error")
        return False

def safe_get(driver, url: str):
    """Güvenli şekilde sayfaya git, timeout veya hata olursa debug kaydı al."""
    try:
        driver.get(url)
        # sayfa yüklenene kadar kısa bir bekleme
        WebDriverWait(driver, 15).until(EC.presence_of_element_located((By.TAG_NAME, "body")))
        human_sleep(1.0, 2.0)
    except Exception as e:
        logging.exception("safe_get failed for %s: %s", url, e)
        save_debug_page(driver, "nav_error")

def click_try_variants(driver, xpaths: list) -> bool:
    """Verilen xpath listesinde sırayla dene, tıklanırsa True döner."""
    for xp in xpaths:
        try:
            el = WebDriverWait(driver, 5).until(EC.element_to_be_clickable((By.XPATH, xp)))
            # scroll into view and try click
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", el)
            human_sleep(0.2, 0.7)
            try:
                el.click()
            except Exception:
                driver.execute_script("arguments[0].click();", el)
            human_sleep(0.4, 0.9)
            return True
        except Exception:
            continue
    return False

# ----------------------------
# BURASI: SEND DM YAPILMAYAN KISIM (SENİN TAMAMLAMAN İÇİN)
# ----------------------------
def send_dm_to_profile(driver, handle: str) -> Tuple[bool, str]:
    
    """
    DM gönderme fonksiyonu.
    1. "Mesaj Gönder" butonuna tıklar,
    2. Textbox açılır, mesaj direkt yapıştırılır,
    3. ENTER ile gönderilir.
    """

    try:
        # "Mesaj Gönder" butonuna tıkla
        msg_btn = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, '//div[@role="button" and normalize-space(text())="Mesaj Gönder"]'))
        )
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", msg_btn)
        msg_btn.click()
        human_sleep(1.0, 2.0)

        # Mesaj kutusunu bul
        textbox = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, '//div[@role="textbox" and @contenteditable="true"]'))
        )
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", textbox)
        textbox.click()
        human_sleep(0.3, 0.7)

        # Gönderilecek mesaj (çok satırlı)
        message = """Liftkeys – Aufzugslösungen
    Hallo,

    LIFTKEYS ist offizieller Teilnehmer der INTERLIFT Messe.
    Wir freuen uns, Sie an unserem Messestand begrüßen zu dürfen.

    ich bin Alper Koç und vertrete LIFTKEYS, eine türkische Marke für Aufzugslösungen, die diese Messe besucht.
    Unser Ziel ist es, Sie kennenzulernen, Ihnen unsere Produkte vorzustellen und mögliche Kooperationsmöglichkeiten zu besprechen.


    Unser Produktsortiment umfasst:

    Atlas (Overload)
    Horus (Photocell)
    Safety Gears
    Decorative PVC Floorings
    Rubber Solutions
    Mechanical Parts
    Handrail Systems
    Triangle Elevator Keys
    Guide Shoe Blocks

    Unsere Mission ist es, zuverlässige, innovative und kosteneffiziente Lösungen für Aufzugshersteller, Wartungsunternehmen und Modernisierungsprojekte bereitzustellen.
    Wir würden uns freuen, Sie persönlich auf der Messe zu treffen und Ihnen unsere Produkte zu präsentieren. Können wir einen kurzen Termin an Ihrem Stand oder zu einer für Sie passenden Zeit vereinbaren?

    Besuchen Sie liftkeys.com

    Wir freuen uns darauf, von Ihnen zu hören und mögliche Kooperationen zu besprechen.
    Mit freundlichen Grüßen,
    Alper Koç

    Kontakt:
    Alper Koç (Vertrieb & Ansprechpartner): +90 533 369 4569
    Eliz (Liftkeys Verkaufsberaterin): +90 546 288 08 24

    English version 
    Liftkeys – Elevator Solutions
    Hello,

    LIFTKEYS is an official participant of the INTERLIFT Fair.
    We would be delighted to welcome you at our booth.
    
    I am Alper Koç, representing LIFTKEYS, a Turkish brand for elevator solutions, visiting this exhibition.
    Our goal is to meet you, introduce our products, and discuss possible cooperation opportunities.


    Our product range includes:

    Atlas (Overload)
    Horus (Photocell)
    Safety Gears
    Decorative PVC Floorings
    Rubber Solutions
    Mechanical Parts
    Handrail Systems
    Triangle Elevator Keys
    Guide Shoe Blocks

    Our mission is to provide reliable, innovative, and cost-effective solutions for elevator manufacturers, maintenance companies, and modernization projects.
    We would be pleased to meet you personally at the exhibition and present our products.
    Can we arrange a short meeting at your booth or at a time convenient for you?

    Visit liftkeys.com

    We look forward to hearing from you and discussing possible collaborations.

    Best regards,
    Alper Koç

    Contact:
    Alper Koç (Sales & Contact Person): +90 533 369 4569
    Eliz (Liftkeys Sales Specialist): +90 546 288 08 24"""

        # Mesajı satır satır yaz, satır arasında Shift+Enter gönder
        lines = message.splitlines()
        for i, line in enumerate(lines):
            if line.strip():
                textbox.send_keys(line.strip())
            if i != len(lines) - 1:  # son satır değilse alt satıra geç
                textbox.send_keys(Keys.SHIFT, Keys.ENTER)
                time.sleep(0.1)

        human_sleep(1.0, 2.0)

        # "Send" butonuna tıkla
        send_btn = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, '//div[@role="button" and @aria-label="Send"]'))
        )
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", send_btn)
        send_btn.click()
        human_sleep(1.0, 2.0)

        # Mesajdan sonra bekleme
        wait_time = random.uniform(280, 320)  # saniye
        logging.info(f"Sonraki mesaja geçmeden {wait_time:.1f} saniye bekleniyor...")
        time.sleep(wait_time)

        return True, "OK"

    except Exception as e:
        save_debug_page(driver, f"dm_error_{handle}")
        return False, f"Hata: {e}"
    
    time.sleep(500)

    logging.info(f"PLACEHOLDER: send_dm_to_profile called for @{handle}")
    # --- BURAYA KENDİNİN MESAJ GÖNDERME KODUNU YAZ ---
    # örnek dönüş:
    return False, "NOT_IMPLEMENTED - implement message sending here"
# ----------------------------
# /BURASI
# ----------------------------

def process_profile(driver, handle: str):
    """Profile git ve send_dm_to_profile'ı çağır (göndermeyi fonksiyonda yap)."""
    url = PROFILE_URL_TEMPLATE.format(handle=handle.strip().lstrip("@"))
    logging.info(f"Navigating to {url}")
    try:
        safe_get(driver, url)

        # hızlı bir kontrol: sayfa 'Sorry, this page isn't available' veya 404 içeriyorsa atla
        body_text = driver.page_source.lower()
        if any(x in body_text for x in ("sorry, this page isn't available", "this account is private", "page not found")):
            logging.warning(f"Profile @{handle} unreachable or private / not found. Skipping.")
            save_debug_page(driver, f"profile_{handle}_unreachable")
            return

        # buraya kadar geldiyse DM gönderme fonksiyonunu çağırıyoruz (senin implement edeceğin yer)
        success, note = send_dm_to_profile(driver, handle)
        if success:
            logging.info(f"DM sent to @{handle}: {note}")
        else:
            logging.warning(f"DM NOT sent to @{handle}: {note}")
            save_debug_page(driver, f"profile_{handle}_nodm")
    except Exception as e:
        logging.exception("Error processing profile %s: %s", handle, e)
        save_debug_page(driver, f"profile_{handle}_exception")

def iterate_excel_and_run(driver):
    """Excel dosyasını oku, 'Instagram' kolonu 'Veri yok' olanları atla, geriye kalanlarda gezin."""
    try:
        df = pd.read_excel(EXCEL_PATH)
    except Exception as e:
        logging.exception("Failed to read Excel file: %s", e)
        return

    if INSTAGRAM_COLUMN not in df.columns:
        logging.error(f"Excel içinde '{INSTAGRAM_COLUMN}' kolonu bulunamadı. Kolon isimlerini kontrol et.")
        logging.info(f"Kolonlar: {df.columns.tolist()}")
        return

    handles = df[INSTAGRAM_COLUMN].fillna("").astype(str).tolist()
    total = len(handles)
    logging.info(f"Toplam {total} satır var. 'Veri yok' olanlar atlanacak.")

    for idx, raw in enumerate(handles, start=1):
        logging.info(f"[{idx}/{total}] Ham veri: {raw}")
        h = raw.strip()
        if not h or h.lower() in ("veri yok", "yok", "none", "nan"):
            logging.info(" - Atlandı (veri boş veya 'Veri yok').")
            continue

        # temizlik: eğer sütunda tüm URL verilmişse handle'ı çıkar
        # örn: https://www.instagram.com/handle/ veya @handle
        if h.startswith("http"):
            try:
                # sonundaki slash'i temizle
                h = h.rstrip("/").split("/")[-1]
            except Exception:
                pass
        h = h.lstrip("@")

        # rastgele kısa bekleme (insan gibi)
        human_sleep(1.0, 3.0)
        process_profile(driver, h)
        # profil aralarında biraz daha uzun rastgele bekleme
        human_sleep(2.0, 5.0)

def main():
    username = "liftkeyscom"
    password = "Liftorbis1453"
    driver = make_driver()
    try:
        ok = login_instagram(driver, username, password, wait_after_login=5)
        if not ok:
            logging.error("Giriş başarısız. Program sonlandırılıyor.")
            return

        logging.info("Giriş başarılı. Excel'deki profilleri gezmeye başlanacak.")
        # burada tarayıcının kapanmaması için hiçbir şey yapmaya gerek yok; main thread çalıştığı sürece açık kalır.
        iterate_excel_and_run(driver)

        logging.info("Tüm satırlar işlendi. Tarayıcı açık kalacak; isterseniz manuel kapatın.")
        # Eğer istemezseniz burayı uncomment yapıp kapanmasını sağlayabilirsiniz:
        # driver.quit()
    except KeyboardInterrupt:
        logging.info("Kullanıcı tarafından iptal edildi (CTRL+C). Tarayıcı açık bırakılıyor.")
    finally:
        logging.info("Script bitti — eğer tarayıcı açık kalmasını istemiyorsanız driver.quit() çağırın burada.")

if __name__ == "__main__":
    main()
