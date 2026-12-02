import requests
from bs4 import BeautifulSoup
import json
import re
from datetime import date, timedelta

URL = "https://www.temporadalivre.com/es/properties/143886-cobertura-com-churrasqueira-vista-ao-mar-30-metros-prainha-vaga-carro"
HEADERS = {"User-Agent": "Mozilla/5.0"}

MESES = {
    "jan": 1, "ene": 1,
    "fev": 2, "feb": 2,
    "mar": 3,
    "abr": 4, "apr": 4,
    "mai": 5, "may": 5,
    "jun": 6,
    "jul": 7,
    "ago": 8, "aug": 8,
    "set": 9, "sep": 9,
    "out": 10, "oct": 10,
    "nov": 11,
    "dez": 12, "dec": 12
}

r = requests.get(URL, headers=HEADERS, timeout=20)
r.raise_for_status()
soup = BeautifulSoup(r.text, "html.parser")

# 1. Base: fechas bloqueadas del JSON interno de TemporadaLivre
data_div = soup.find("div", {"data-behavior": "property-details-data"})
if not data_div:
    raise Exception("No se encontró property-details-data")

unavailable = set(json.loads(data_div["data-unavailable-dates"]))

# 2. Leer cada celda visual usando el nombre del mes escrito en la propia celda ("30 Dez", "3 Jan", etc.)
hoy = date.today()
patron_celda = re.compile(r"\b(\d{1,2})\s+([a-zç]{3})\b", re.IGNORECASE)

for cell in soup.select(".day"):
    txt = cell.get_text(" ", strip=True).lower()
    m = patron_celda.search(txt)
    if not m:
        continue

    day = int(m.group(1))
    mes_str = m.group(2)
    month = MESES.get(mes_str)
    if not month:
        continue

    # Calcular el año exacto respecto a hoy
    year = hoy.year if month >= hoy.month else hoy.year + 1

    clases = " ".join(cell.get("class", [])).lower()
    if "unavailable" in clases or "indisp" in txt:
        try:
            unavailable.add(date(year, month, day).isoformat())
        except ValueError:
            pass

# 3. Cerrar huecos de 1 solo día encerrados entre dos fechas ocupadas (ej. transición Indisp.)
fechas_ordenadas = sorted(date.fromisoformat(d) for d in unavailable)
for i in range(len(fechas_ordenadas) - 1):
    if (fechas_ordenadas[i + 1] - fechas_ordenadas[i]).days == 2:
        dia_intermedio = fechas_ordenadas[i] + timedelta(days=1)
        unavailable.add(dia_intermedio.isoformat())

with open("availability.json", "w", encoding="utf-8") as f:
    json.dump(sorted(unavailable), f, indent=2)

print(f"✔ availability.json generado ({len(unavailable)} fechas ocupadas)")
