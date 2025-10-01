import pandas as pd

EXCEL_PATH = "Almanya Lift Data.xlsx"
INSTAGRAM_COLUMN = "Instagram"

def clean_excel_duplicates(path=EXCEL_PATH, column=INSTAGRAM_COLUMN):
    df = pd.read_excel(path)

    if column not in df.columns:
        print(f"Kolon bulunamadı: {column}")
        return

    # Tekrar edenleri bul ve ilkini bırak, diğerlerini "Veri yok" yap
    df[column] = df[column].astype(str)
    seen = set()
    new_values = []

    for val in df[column]:
        val = val.strip()
        if val.lower() in ("veri yok", "", "nan", "none"):
            new_values.append("Veri yok")
            continue

        if val in seen:
            new_values.append("Veri yok")
        else:
            seen.add(val)
            new_values.append(val)

    df[column] = new_values

    # Yeni Excel dosyasına kaydet (aynı isimle overwrite edebilir)
    new_file = path.replace(".xlsx", "_cleaned.xlsx")
    df.to_excel(new_file, index=False)
    print(f"Temizlenmiş Excel kaydedildi: {new_file}")



clean_excel_duplicates()