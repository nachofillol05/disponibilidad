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

data_div = soup.find("div", {"data-behavior": "property-details-data"})
if not data_div:
    raise Exception("No se encontró property-details-data")

unavailable = set(json.loads(data_div["data-unavailable-dates"]))
checkout_only = set()

hoy = date.today()
patron_celda = re.compile(r"\b(\d{1,2})\s+([a-zç]{3})\b", re.IGNORECASE)
celdas_por_fecha = {}

for cell in soup.select(".day"):
    txt = cell.get_text(" ", strip=True).lower()
    m = patron_celda.search(txt)
    if not m:
        continue

    day = int(m.group(1))
    month = MESES.get(m.group(2))
    if not month:
        continue

    year = hoy.year if month >= hoy.month else hoy.year + 1
    try:
        iso = date(year, month, day).isoformat()
    except ValueError:
        continue

    clases = " ".join(cell.get("class", [])).lower()
    es_indisp = ("unavailable" in clases) or ("indisp" in txt)
    es_pasado = ("disabled" in clases and not es_indisp) or ("past" in clases)

    celdas_por_fecha[iso] = {
        "es_indisp": es_indisp,
        "es_pasado": es_pasado
    }

    if es_indisp:
        unavailable.add(iso)

# Cerrar huecos de 1 solo día encerrados entre dos fechas ocupadas
fechas_ordenadas = sorted(date.fromisoformat(d) for d in unavailable)
for i in range(len(fechas_ordenadas) - 1):
    if (fechas_ordenadas[i + 1] - fechas_ordenadas[i]).days == 2:
        dia_intermedio = fechas_ordenadas[i] + timedelta(days=1)
        unavailable.add(dia_intermedio.isoformat())

# checkout_only (verde arriba / rojo abajo):
# Solo días ESTRICTAMENTE posteriores a hoy cuyo día anterior (>= hoy) está libre
for iso in sorted(unavailable):
    d = date.fromisoformat(iso)
    if d <= hoy:
        continue
    ayer = d - timedelta(days=1)
    if ayer < hoy:
        continue
    ayer_iso = ayer.isoformat()
    info_ayer = celdas_por_fecha.get(ayer_iso, {})
    if (ayer_iso not in unavailable) and (not info_ayer.get("es_pasado")):
        checkout_only.add(iso)

salida = {
    "unavailable": sorted(unavailable),
    "checkout_only": sorted(checkout_only)
}

with open("availability.json", "w", encoding="utf-8") as f:
    json.dump(salida, f, indent=2)

print(f"✔ availability.json generado ({len(unavailable)} ocupados, {len(checkout_only)} solo salida)")
