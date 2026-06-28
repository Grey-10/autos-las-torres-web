#!/usr/bin/env python3
"""
Analiza el ZIP de Google Ads (Tarjetas de descripción general) y genera
un reporte en consola. Uso:
    python3 analizar_reporte.py ruta/al/archivo.zip
"""

import csv
import glob
import os
import re
import sys
import tempfile
import zipfile
from datetime import datetime


def parse_mxn(val):
    if not val:
        return 0.0
    return float(re.sub(r"[MXN,%\s]", "", val.replace(",", "")))


def load_csv(files, keyword):
    match = [v for k, v in files.items() if keyword in k]
    if not match:
        return []
    with open(match[0], encoding="utf-8") as f:
        return list(csv.DictReader(f))


def extraer_csvs(zip_path):
    tmpdir = tempfile.mkdtemp()
    with zipfile.ZipFile(zip_path) as z:
        for name in z.namelist():
            safe = re.sub(r"[^\w\-.()\s]", "_", name)
            data = z.read(name)
            with open(os.path.join(tmpdir, safe), "wb") as f:
                f.write(data)
    return {os.path.basename(p): p for p in glob.glob(os.path.join(tmpdir, "*.csv"))}


def sep():
    print("─" * 55)


def reporte(zip_path):
    print(f"\n{'═'*55}")
    print("  REPORTE GOOGLE ADS — AUTOS LAS TORRES")
    print(f"  Generado: {datetime.now().strftime('%d/%m/%Y %H:%M')}")
    print(f"{'═'*55}")

    files = extraer_csvs(zip_path)

    # ── Campaña general ──────────────────────────────────────
    campanas = load_csv(files, "Campa")
    if campanas:
        sep()
        print("  RESUMEN DE CAMPAÑA")
        sep()
        for c in campanas:
            costo = parse_mxn(c.get("Costo", "0"))
            clics = int(c.get("Clics", "0").replace(",", "") or 0)
            ctr = c.get("CTR", "—")
            cpc = costo / clics if clics else 0
            print(f"  Campaña : {c.get('Nombre de la campaña', '—')}")
            print(f"  Estado  : {c.get('Estado de la campaña', '—')}")
            print(f"  Gasto   : MXN {costo:,.2f}")
            print(f"  Clics   : {clics:,}")
            print(f"  CTR     : {ctr}")
            print(f"  CPC     : MXN {cpc:.2f}")

    # ── Actividad diaria ─────────────────────────────────────
    series = load_csv(files, "Series")
    if series:
        activos = [r for r in series if parse_mxn(r.get("Costo", "0")) > 0]
        sep()
        print("  ACTIVIDAD")
        sep()
        total_dias = len(series)
        print(f"  Días con actividad : {len(activos)} de {total_dias}")
        if activos:
            print(f"  Primer día activo  : {activos[0]['Fecha']}")
            print(f"  Último día activo  : {activos[-1]['Fecha']}")

    # ── Conversiones ─────────────────────────────────────────
    keywords = load_csv(files, "Palabras_clave")
    total_conv = sum(float(r.get("Conversiones", "0") or 0) for r in keywords)
    sep()
    print("  CONVERSIONES")
    sep()
    if total_conv == 0:
        print("  ⚠️  0 conversiones registradas")
        print("  Verifica que el tag de conversión esté activo en el sitio.")
    else:
        print(f"  Total : {total_conv:.0f}")

    # ── Dispositivos ─────────────────────────────────────────
    dispositivos = load_csv(files, "Dispositivos")
    if dispositivos:
        sep()
        print("  GASTO POR DISPOSITIVO")
        sep()
        total = sum(parse_mxn(d.get("Costo", "0")) for d in dispositivos)
        for d in sorted(dispositivos, key=lambda x: parse_mxn(x.get("Costo", "0")), reverse=True):
            costo = parse_mxn(d.get("Costo", "0"))
            if costo == 0:
                continue
            pct = (costo / total * 100) if total else 0
            print(f"  {d['Dispositivo']:<25} MXN {costo:>8,.2f}  ({pct:.0f}%)")

    # ── Top keywords ─────────────────────────────────────────
    if keywords:
        sep()
        print("  TOP 5 KEYWORDS POR GASTO")
        sep()
        top = sorted(keywords, key=lambda r: parse_mxn(r.get("Costo", "0")), reverse=True)[:5]
        for r in top:
            kw = r.get("Palabra clave de la Búsqueda", "—")[:38]
            costo = parse_mxn(r.get("Costo", "0"))
            clics = r.get("Clics", "0")
            ctr = r.get("CTR", "—")
            print(f"  {kw:<38}")
            print(f"    MXN {costo:,.2f} · {clics} clics · CTR {ctr}")

    # ── Top búsquedas ────────────────────────────────────────
    busquedas = load_csv(files, "squedas(Buscar")
    if busquedas:
        sep()
        print("  TOP 8 TÉRMINOS DE BÚSQUEDA")
        sep()
        top_bq = sorted(busquedas, key=lambda r: parse_mxn(r.get("Costo", "0")), reverse=True)[:8]
        for r in top_bq:
            term = r.get("Buscar", "—")[:38]
            costo = parse_mxn(r.get("Costo", "0"))
            clics = r.get("Clics", "0")
            print(f"  '{term}' — MXN {costo:,.2f} · {clics} clics")

    # ── Demografía ───────────────────────────────────────────
    genero = load_csv(files, "nero_2")
    if genero:
        sep()
        print("  AUDIENCIA — GÉNERO")
        sep()
        for g in genero:
            print(f"  {g.get('Género','—'):<12} {g.get('Porcentaje del total conocido','—')}")

    edad = load_csv(files, "Edad_")
    if edad:
        sep()
        print("  AUDIENCIA — EDAD")
        sep()
        for e in sorted(edad, key=lambda x: parse_mxn(x.get("Impresiones", "0")), reverse=True):
            imp = e.get("Impresiones", "0").replace(",", "")
            if imp == "0":
                continue
            print(f"  {e.get('Rango de edades','—'):<22} {e.get('Porcentaje del total conocido','—')}")

    sep()
    print()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python3 analizar_reporte.py ruta/al/archivo.zip")
        sys.exit(1)
    reporte(sys.argv[1])
