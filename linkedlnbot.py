import os
import time
import random
import urllib.parse
import pandas as pd
from typing import List, Dict
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver import ActionChains
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# =========================
# KONFİG
# =========================
EXCEL_PATH = "Almanya Lift Data.xlsx"   # Excel dosyan
URL_COL_CANDIDATES = ["linkedin", "linkedin_url", "url", "profile"]
LOGIN_EMAIL = ""     # .env veya sistem değişkeni ile besle (önerilir)
LOGIN_PASSWORD = ""

# (Örnek sorgu) — LinkedIn People Search
QUERY_KEYWORDS = "aufzug OR lift hersteller germany"

# İnsansı gecikmeler
def human_sleep(a=0.8, b=1.8):
    time.sleep(random.uniform(a, b))

def human_scroll(driver, steps=3):
    for _ in range(steps):
        driver.execute_script("window.scrollBy(0, arguments[0]);", random.randint(200, 600))
        human_sleep(0.3, 0.9)

def move_mouse_a_bit(driver):
    try:
        actions = ActionChains(driver)
        actions.move_by_offset(random.randint(-5,5), random.randint(-5,5)).pause(random.uniform(0.1,0.4)).perform()
    except Exception:
        pass

def make_driver():
    options = webdriver.ChromeOptions()
    # Tarayıcı kapanmasın:
    options.add_experimental_option("detach", True)
    options.add_argument("--start-maximized")
    # Daha doğal görünüm için otomasyon bayraklarını biraz kırpma:
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)
    options.add_argument("--disable-blink-features=AutomationControlled")
    # İstersen kalıcı profil kullan (oturumu açık tutmak için). DİKKAT: tek kullanıcıda kullan.
    # options.add_argument(r"--user-data-dir=C:\SeleniumProfiles\LinkedInProfile")

    driver = webdriver.Chrome(options=options)
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    return driver

def linkedin_login(driver, email: str, password: str, timeout=20):
    driver.get("https://www.linkedin.com/login")
    wait = WebDriverWait(driver, timeout)

    # Cookie banner (varsa) kabul etmeyi dene
    try:
        # farklı metinlerde butonları yakalamak için birkaç aday
        cookie_btn_candidates = [
            (By.XPATH, "//button[.//span[contains(., 'Accept') or contains(., 'Kabul') or contains(., 'Tamam')]]"),
            (By.XPATH, "//button[contains(., 'Accept') or contains(., 'Kabul') or contains(., 'Tamam')]"),
        ]
        for by, xp in cookie_btn_candidates:
            btns = driver.find_elements(by, xp)
            if btns:
                btns[0].click()
                human_sleep(0.5, 1.0)
                break
    except Exception:
        pass

    email_in = wait.until(EC.presence_of_element_located((By.ID, "username")))
    pass_in = wait.until(EC.presence_of_element_located((By.ID, "password")))
    email_in.clear(); email_in.send_keys(email); human_sleep()
    pass_in.clear(); pass_in.send_keys(password); human_sleep()

    # Giriş
    pass_in.submit()
    # Başarılı girişte üst menü/simge bekle
    wait.until(EC.presence_of_element_located((By.XPATH, "//header//input[@placeholder] | //a[contains(@href,'/feed/')]")))
    human_sleep(1.0, 2.0)

def build_people_search_url(keywords: str) -> str:
    q = urllib.parse.quote(keywords)
    return f"https://www.linkedin.com/search/results/people/?keywords={q}"

def open_query_tab(driver, keywords: str):
    url = build_people_search_url(keywords)
    driver.get(url)
    human_sleep(1.5, 2.5)
    human_scroll(driver, steps=2)

def read_all_linkedin_urls_from_excel(xlsx_path: str) -> List[str]:
    """
    Tüm sheet'leri dolaşır; muhtemel URL sütunlarını otomatik bulur; URL'leri temizleyip döndürür.
    """
    if not os.path.exists(xlsx_path):
        raise FileNotFoundError(f"Excel bulunamadı: {xlsx_path}")

    xls = pd.ExcelFile(xlsx_path)
    all_urls: List[str] = []

    for sheet_name in xls.sheet_names:
        try:
            df = pd.read_excel(xlsx_path, sheet_name=sheet_name)
        except Exception:
            continue

        # Tüm string kolonları normalize et
        df_cols = {str(c).strip().lower(): c for c in df.columns}
        # Önce aday isimlerden birini bul
        chosen_col = None
        for cand in URL_COL_CANDIDATES:
            if cand in df_cols:
                chosen_col = df_cols[cand]
                break

        # Bulunamadıysa, LinkedIn geçen herhangi bir kolonu tara
        if chosen_col is None:
            for col in df.columns:
                series = df[col].astype(str).str.lower()
                if series.str.contains("linkedin").any():
                    chosen_col = col
                    break

        if chosen_col is None:
            # Bu sheet’te URL kolonu bulunamadı; geç
            continue

        urls = (
            df[chosen_col]
            .dropna()
            .astype(str)
            .str.strip()
        )

        # LinkedIn'e benzemeyenleri filtrele
        urls = urls[urls.str.contains("linkedin.com/")]
        # gereksiz query param vb. temel temizlik
        urls = urls.str.replace(r"\s", "", regex=True)

        all_urls.extend(urls.tolist())

    # tekilleştir
    # aynı profilin trailing slash farkı vb. için normalize
    def canon(u: str) -> str:
        u = u.split("?")[0]
        if u.endswith("/"):
            u = u[:-1]
        return u

    all_urls = [canon(u) for u in all_urls]
    # sadece /in/ ve /company/ gibi path’leri tut (istersen kaldır)
    all_urls = [u for u in all_urls if "/in/" in u or "/company/" in u]
    # uniq sırayı koruyarak
    seen = set()
    uniq = []
    for u in all_urls:
        if u not in seen:
            seen.add(u); uniq.append(u)
    return uniq

def visit_profile(driver, url: str, index: int, total: int):
    print(f"[{index+1}/{total}] Ziyaret: {url}")
    driver.execute_script("window.open(arguments[0], '_blank');", url)
    driver.switch_to.window(driver.window_handles[-1])
    human_sleep(1.2, 2.2)
    move_mouse_a_bit(driver)
    human_scroll(driver, steps=random.randint(2,4))
    move_mouse_a_bit(driver)

    # >>> SENİN İŞLEM BLOĞUN <<<
    # Buraya bu profil sayfasında yapmak istediğin aksiyonları ekle:
    # - Connect butonuna basma
    # - Message (DM) gönderme
    # - Bilgi toplama / ekran görüntüsü alma
    # Örnek yer tutucu:
    # try:
    #     btn = WebDriverWait(driver, 5).until(
    #         EC.element_to_be_clickable((By.XPATH, "//button//*[contains(., 'Message') or contains(., 'Mesaj')]//ancestor::button"))
    #     )
    #     btn.click()
    #     human_sleep(0.6, 1.4)
    #     # mesaj textbox vs...
    # except Exception:
    #     pass

    # Çok tabikleşmesin diye rastgele kapat ya da açık bırak
    # (search tab’ın ilk sekme olarak kalmasını istersen kapat)
    if random.random() < 0.65:
        driver.close()
        driver.switch_to.window(driver.window_handles[0])
    else:
        # açık kalsın; çok sekme birikmesini önlemek istersen sınır koy
        driver.switch_to.window(driver.window_handles[0])
    human_sleep(0.8, 1.5)

def main():
    driver = make_driver()

    # 1) Giriş
    if not LOGIN_EMAIL or not LOGIN_PASSWORD:
        print("UYARI: LOGIN_EMAIL / LOGIN_PASSWORD boş. Ortam değişkenleriyle beslemen önerilir.")
    linkedin_login(driver, LOGIN_EMAIL, LOGIN_PASSWORD)

    # 2) Sorgu sayfasını aç (People search)
    open_query_tab(driver, QUERY_KEYWORDS)

    # 3) Excel’den tüm sheet’lerdeki LinkedIn URL’lerini topla
    urls = read_all_linkedin_urls_from_excel(EXCEL_PATH)
    total = len(urls)
    print(f"Toplam profil: {total}")

    # 4) Tek tek ziyaret et (insansı beklemelerle)
    #   — Saat başına 30-60 gezinti gibi makul hızlar tavsiye edilir.
    for i, url in enumerate(urls):
        visit_profile(driver, url, i, total)
        # temp hız kısıt: 1-2.5 sn arası bekleme + ara sıra uzun mola
        human_sleep(1.0, 2.5)
        if i > 0 and i % random.randint(8,12) == 0:
            # ara mola
            human_sleep(12, 25)

    print("Bitti. Tarayıcı açık kalacak (detach=True). İstersen bu noktada script’i da sonlandırabilirsin.")

if __name__ == "__main__":
    main()
