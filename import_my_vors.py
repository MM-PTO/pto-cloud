import csv
import json
import glob

FLOOR_COLS = ["Подвал", "1 этаж", "2 этаж", "3 этаж", "4 этаж", "Тех этаж", "Кровля"]

records = {
    "rd": [
        {
            "id": 1,
            "cipher": "182.4-Р-25-НЕОН-ОВ2",
            "name": "Система общеобменной и противодымной вентиляции (1 этап)",
            "status": "В производство работ",
            "date": "2026-03-05",
            "note": "Загружены поэтажные ВОР по всем системам"
        }
    ],
    "id/vent/general/supply/vor": [],
    "id/vent/general/exhaust/vor": [],
    "id/vent/general/natural/vor": [],
    "id/vent/smoke/smoke_ex/vor": [],
    "id/vent/smoke/smoke_sup/vor": []
}

def get_target_path(sys_name):
    s = sys_name.strip().upper()
    if s.startswith("ВД") or s.startswith("ДУ"):
        return "id/vent/smoke/smoke_ex/vor"
    if s.startswith("ПД"):
        return "id/vent/smoke/smoke_sup/vor"
    if s.startswith("ВЕ"):
        return "id/vent/general/natural/vor"
    if s.startswith("ПР") or (s.startswith("П") and not s.startswith("ПД")):
        return "id/vent/general/supply/vor"
    if s.startswith("В") or s.startswith("ТВ") or s.startswith("МО"):
        return "id/vent/general/exhaust/vor"
    return None

row_id = 1000
for filepath in glob.glob("*.csv"):
    with open(filepath, "r", encoding="utf-8-sig", errors="replace") as f:
        text = f.read()
    delim = ";" if text.count(";") > text.count(",") else ","
    reader = list(csv.reader(text.splitlines(), delimiter=delim))
    if not reader:
        continue

    cur_sys = None
    floor_indices = {}

    for row in reader:
        if not any(cell.strip() for cell in row):
            continue

        if "Наименование работ" in row[0]:
            floor_indices = {}
            for idx, col_name in enumerate(row):
                c_clean = col_name.strip().replace(".", "")
                for fc in FLOOR_COLS:
                    if fc.replace(".", "").lower() in c_clean.lower():
                        floor_indices[fc] = idx
            continue

        c0 = row[0].strip() if len(row) > 0 else ""
        c1 = row[1].strip() if len(row) > 1 else ""
        c2 = row[2].strip() if len(row) > 2 else ""
        c3 = row[3].strip() if len(row) > 3 else ""

        if c0.startswith("№ п/п") or c1.startswith("LM "):
            continue
        if c0.lower() in ["воздуховоды", "фасонные изделия", "фасонные", "изоляция", "окожушка", "озк"]:
            continue

        if c0 and not c2 and not c3 and not c1:
            clean_sys = c0.split(" из стали")[0].strip()
            if get_target_path(clean_sys):
                cur_sys = clean_sys
            continue

        if not cur_sys:
            continue

        target = get_target_path(cur_sys)
        if not target:
            continue

        name = f"{c0} {c1}".strip() if c0 and c1 else (c1 or c0)
        if not name or name.startswith("Итого"):
            continue

        unit = c2 or "шт"
        qty = c3.replace(",", ".") or "0"

        if len(row) > 6 and row[6].strip() and unit in ["м2", "М2"]:
            try:
                area_val = float(row[6].strip().replace(",", "."))
                if area_val > 0:
                    qty = str(round(area_val, 2))
            except ValueError:
                pass

        flr_parts = []
        for fname, fidx in floor_indices.items():
            if len(row) > fidx and row[fidx].strip() and row[fidx].strip() != "0":
                flr_parts.append(f"{fname}: {row[fidx].strip()}")
        flr_str = ", ".join(flr_parts)

        row_id += 1
        records[target].append({
            "id": row_id,
            "sys": cur_sys,
            "name": name,
            "unit": unit,
            "rd": str(qty),
            "fact": str(qty),
            "note": f"S={row[6].strip()} м2" if (len(row) > 6 and row[6].strip() and unit == "м.п.") else "",
            "flr": flr_str
        })

out_db = {
    "cur": "p1",
    "projs": {
        "p1": {
            "name": "ГБОУ Школа №1223 (ул. Михалковская, 13А)",
            "meta": {
                "obj": "Капитальный ремонт ГБОУ Школа № 1223, г. Москва, ул. Михалковская, д. 13А",
                "cust": "АНО «Развитие Городских Технологий»",
                "gen": "Генподрядчик",
                "proj": "ООО «НЕОН» / ООО «СТРОЙ-СЕРВИС»",
                "sk": "Представитель стройконтроля",
                "sub": "Инженер ПТО"
            },
            "rec": records
        }
    }
}

with open("PTO_Ready_Import.json", "w", encoding="utf-8") as out:
    json.dump(out_db, out, ensure_ascii=False, indent=2)

for k, v in records.items():
    print(f"{k}: {len(v)} поз.")
print("ГОТОВО! Создан файл PTO_Ready_Import.json")
