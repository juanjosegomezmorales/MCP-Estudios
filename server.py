"""Servidor MCP «Estudios y empleo»: FP, enseñanzas artísticas y universidad en España.

Expone los datos de la web «Titulaciones y empleo» como herramientas:
empleo por titulación (SEPE 2025), centros donde se imparte cada estudio,
notas de corte (QEDU y 12 comunidades autónomas) y plazas.
"""
from __future__ import annotations

import json
import math
import re
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path
from typing import Optional

try:  # SDK de MCP 2.x
    from mcp.server.mcpserver import MCPServer as _Server
except ImportError:  # SDK 1.x
    from mcp.server.fastmcp import FastMCP as _Server

DATOS = Path(__file__).parent / "datos"
mcp = _Server("estudios-empleo-es", instructions=(
    "Datos de estudios en España (FP, enseñanzas artísticas y universidad): empleo SEPE 2025, centros, "
    "notas de corte y plazas. Indica siempre al usuario el curso de cada nota y que debe confirmarla en la fuente oficial."))

# ---------------------------------------------------------------- carga de datos
D = json.loads((DATOS / "data.json").read_text(encoding="utf-8"))
CEN = json.loads((DATOS / "centros.json").read_text(encoding="utf-8"))
GEO = json.loads((DATOS / "geo.json").read_text(encoding="utf-8"))
MUN = json.loads((DATOS / "municipios.json").read_text(encoding="utf-8"))

CCAA_NOTAS = {
    "CAT": "Cataluña", "MAD": "Comunidad de Madrid", "IB": "Illes Balears", "CV": "Comunitat Valenciana",
    "CLM": "Castilla-La Mancha", "ARA": "Aragón", "CANT": "Cantabria", "MUR": "Región de Murcia",
    "NAV": "Navarra", "GAL": "Galicia", "RIO": "La Rioja", "AND": "Andalucía",
}
# Fuentes cuya nota no está en escala 5–10
ESCALA_PROPIA = {
    "MAD": "baremo propio de la Comunidad de Madrid (puede superar 20)",
    "RIO": "baremo de La Rioja sobre 90",
}
PROV = {"01": "Álava", "02": "Albacete", "03": "Alicante", "04": "Almería", "05": "Ávila", "06": "Badajoz",
        "07": "Illes Balears", "08": "Barcelona", "09": "Burgos", "10": "Cáceres", "11": "Cádiz", "12": "Castellón",
        "13": "Ciudad Real", "14": "Córdoba", "15": "A Coruña", "16": "Cuenca", "17": "Girona", "18": "Granada",
        "19": "Guadalajara", "20": "Gipuzkoa", "21": "Huelva", "22": "Huesca", "23": "Jaén", "24": "León",
        "25": "Lleida", "26": "La Rioja", "27": "Lugo", "28": "Madrid", "29": "Málaga", "30": "Murcia",
        "31": "Navarra", "32": "Ourense", "33": "Asturias", "34": "Palencia", "35": "Las Palmas", "36": "Pontevedra",
        "37": "Salamanca", "38": "Santa Cruz de Tenerife", "39": "Cantabria", "40": "Segovia", "41": "Sevilla",
        "42": "Soria", "43": "Tarragona", "44": "Teruel", "45": "Toledo", "46": "Valencia", "47": "Valladolid",
        "48": "Bizkaia", "49": "Zamora", "50": "Zaragoza", "51": "Ceuta", "52": "Melilla"}
CCAA = {"Andalucía": "04 11 14 18 21 23 29 41", "Aragón": "22 44 50", "Asturias": "33", "Illes Balears": "07",
        "Canarias": "35 38", "Cantabria": "39", "Castilla y León": "05 09 24 34 37 40 42 47 49",
        "Castilla-La Mancha": "02 13 16 19 45", "Cataluña": "08 17 25 43", "Comunitat Valenciana": "03 12 46",
        "Extremadura": "06 10", "Galicia": "15 27 32 36", "Comunidad de Madrid": "28", "Región de Murcia": "30",
        "Navarra": "31", "País Vasco": "01 20 48", "La Rioja": "26", "Ceuta": "51", "Melilla": "52"}
CCAA = {k: v.split() for k, v in CCAA.items()}
PROV_CCAA = {p: c for c, ps in CCAA.items() for p in ps}
EDADES = ["<18", "18-24", "25-29", "30-39", "40-44", ">44"]
PRECISION = {"a": "dirección exacta", "l": "centro de la localidad", "m": "centro del municipio",
             "p": "capital de la provincia"}

AVISO = ("Datos recopilados en diciembre de 2026: empleo del SEPE (año 2025), notas universitarias de QEDU "
         "(curso 2025-26) y notas de FP publicadas por cada comunidad (cursos 2024-25 o 2025-26). "
         "Sin notas de FP: Castilla y León, Canarias, Asturias, Extremadura, País Vasco, Ceuta y Melilla. "
         "Confirma siempre en la fuente oficial antes de decidir.")


def nz(s: str) -> str:
    s = unicodedata.normalize("NFD", str(s or "").lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", s).split())


# Índice de estudios y agrupaciones
EST: dict[str, dict] = {}
for fi, f in enumerate(D["families"]):
    for ai, a in enumerate(f["agr"]):
        for t in a["t"]:
            EST[t["key"]] = {"t": t, "fam": f["n"], "fi": fi, "agr": a["n"], "ai": ai}


def tipo_de(t: dict) -> str:
    return t.get("k") or ""


def resolver(estudio: str) -> dict:
    """Busca un estudio por clave (e1234…) o por nombre aproximado."""
    if estudio in EST:
        return EST[estudio]
    q = nz(estudio)
    best, bs = None, 0.0
    for e in EST.values():
        n = nz(e["t"]["n"])
        s = 1.0 if n == q else (0.95 if q and q in n else SequenceMatcher(None, q, n).ratio())
        if s > bs:
            best, bs = e, s
    if not best or bs < 0.55:
        raise ValueError(f"No encuentro el estudio «{estudio}». Usa buscar_estudios para ver nombres y claves.")
    return best


def num(v) -> Optional[float]:
    s = str(v).strip()
    if re.match(r"(?i)^todos", s):
        return 5.0
    try:
        return float(s.replace(",", "."))
    except ValueError:
        return None


def resumen(e: dict) -> dict:
    t, c = e["t"], e["t"].get("c") or []
    g = lambda i: c[i] if len(c) > i else None
    return {"clave": t["key"], "nombre": t["n"], "tipo": tipo_de(t), "nivel": t.get("lv"),
            "familia": e["fam"], "agrupacion": e["agr"], "contratos_2025": g(5),
            "parados_dic_2025": g(1), "variacion_paro_pct": g(2),
            "pct_indefinidos": round(g(7) / g(5) * 100, 1) if g(5) else None}


def hav(la1, lo1, la2, lo2) -> float:
    r = math.radians
    a = math.sin(r(la2 - la1) / 2) ** 2 + math.cos(r(la1)) * math.cos(r(la2)) * math.sin(r(lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(a))


def lugar(nombre: str) -> tuple[float, float, str]:
    """Coordenadas aproximadas (centroide) de un municipio español."""
    q = nz(nombre.split(",")[0])
    prov_hint = nz(nombre.split(",")[1]) if "," in nombre else ""
    cands = []
    for code, (n, la, lo) in MUN.items():
        for part in {n, *re.split(r"[/]", n)}:
            p = nz(part)
            s = 1.0 if p == q else SequenceMatcher(None, q, p).ratio()
            if prov_hint and prov_hint not in nz(PROV.get(code[:2], "")):
                s -= 0.2
            cands.append((s, la, lo, f"{n} ({PROV.get(code[:2], '')})"))
    s, la, lo, desc = max(cands)
    if s < 0.8:
        raise ValueError(f"No reconozco el municipio «{nombre}». Prueba con «Municipio, Provincia».")
    return la, lo, desc


def filtro_territorio(comunidad: Optional[str], provincia: Optional[str]):
    provs = None
    if comunidad:
        k = max(CCAA, key=lambda c: SequenceMatcher(None, nz(comunidad), nz(c)).ratio())
        provs = set(CCAA[k])
    if provincia:
        k = max(PROV, key=lambda p: SequenceMatcher(None, nz(provincia), nz(PROV[p])).ratio())
        provs = {k}
    return provs


def notas_fp(nn) -> list[dict]:
    if not nn:
        return []
    out = []
    for turno, vias in nn[2]:
        for via, val in vias:
            out.append({"turno": turno or None, "via": via, "nota": val})
    return out


def ofertas(key: str):
    """Genera todas las ofertas (centro donde se imparte) de un estudio."""
    e = CEN["E"].get(key) or {}
    for i in e.get("u", []):
        r, g = CEN["U"][i], GEO["u"][i]
        yield {
            "tipo_centro": "universidad", "centro": r[4], "universidad": r[2], "titularidad": r[3],
            "vinculacion": r[5], "provincia": r[7], "comunidad": r[6],
            "lat": g[0] if g else None, "lon": g[1] if g else None, "prov_code": g[3] if g and len(g) > 3 else None,
            "precision_ubicacion": PRECISION.get(g[2]) if g else None,
            "plazas": r[10], "nota_corte": r[8], "nota_corte_curso_anterior": r[9], "curso": r[16],
            "precio_credito": r[11], "creditos": r[12], "modalidad": r[13], "web": r[15],
            "_notas_num": [r[8]] if r[8] is not None else [], "_escala": None, "_tiene_nota": r[8] is not None,
        }
    NN = (CEN.get("N") or {}).get(key, {})
    PL = (GEO.get("pl") or {}).get(key, {})
    for code in e.get("f", []):
        C, g, nn = CEN["C"].get(code), GEO["f"].get(code), NN.get(code)
        if not C:
            continue
        pc = g[3] if g and len(g) > 3 else None
        nl = notas_fp(nn)
        yield {
            "tipo_centro": "centro de FP / enseñanzas", "codigo": None if code.startswith("X") else code,
            "centro": f"{C[2]} {C[3]}".strip(), "titularidad": C[4], "localidad": C[1],
            "provincia": PROV.get(pc, C[0]) if pc else C[0], "comunidad": PROV_CCAA.get(pc),
            "lat": g[0] if g else None, "lon": g[1] if g else None, "prov_code": pc,
            "precision_ubicacion": PRECISION.get(g[2]) if g else None,
            "plazas": [{"turno": tu, "plazas": n} for tu, n in PL.get(code, [])] or None,
            "notas_corte": nl or None, "fuente_notas": CCAA_NOTAS.get(nn[0]) if nn else None,
            "curso": nn[1] if nn else None,
            "aviso_escala": ESCALA_PROPIA.get(nn[0]) if nn else None,
            "_notas_num": [x for x in (num(v["nota"]) for v in nl) if x is not None],
            "_escala": nn[0] if nn else None, "_tiene_nota": bool(nl),
        }


def limpiar(o: dict) -> dict:
    return {k: v for k, v in o.items() if not k.startswith("_") and k != "prov_code" and v is not None}


# ---------------------------------------------------------------- herramientas
@mcp.tool()
def listar_familias() -> list[dict]:
    """Lista las 10 familias de conocimiento (mezclan FP, artísticas y universidad) con sus agrupaciones
    y el número de estudios de cada una."""
    return [{"familia": f["n"], "agrupaciones": [
        {"agrupacion": a["n"], "tipo": a.get("k"), "estudios": len(a["t"])} for a in f["agr"]]}
        for f in D["families"]]


@mcp.tool()
def buscar_estudios(texto: str = "", familia: str = "", agrupacion: str = "", tipo: str = "",
                    nivel: str = "", limite: int = 25) -> dict:
    """Busca estudios (títulos de FP, enseñanzas artísticas y grados universitarios).

    texto: palabras del nombre (p. ej. «enfermería», «informática»).
    familia / agrupacion: nombre o parte del nombre (ver listar_familias).
    tipo: FP, Universidad, Artísticas u Otras.  nivel: p. ej. «Grado medio», «Grado superior», «Grado universitario».
    Devuelve clave, nombre, tipo, nivel y cifras básicas de empleo (contratos y paro de 2025)."""
    q = nz(texto)
    res = []
    for e in EST.values():
        t = e["t"]
        if q and not all(w in nz(t["n"]) for w in q.split()):
            continue
        if familia and nz(familia) not in nz(e["fam"]):
            continue
        if agrupacion and nz(agrupacion) not in nz(e["agr"]):
            continue
        if tipo and nz(tipo)[:4] != nz(tipo_de(t))[:4]:
            continue
        if nivel and nz(nivel) not in nz(t.get("lv")):
            continue
        res.append(resumen(e))
    res.sort(key=lambda r: -(r["contratos_2025"] or 0))
    return {"total": len(res), "estudios": res[:max(1, min(limite, 200))]}


@mcp.tool()
def ficha_empleo(estudio: str, top: int = 8) -> dict:
    """Datos de empleo del SEPE (2025) de un estudio: demandantes y parados, contratos (indefinidos,
    temporales, jornada), sexo y edad, evolución mensual y de 10 años, ocupaciones y actividades
    más contratadas y reparto por comunidades. estudio: clave o nombre."""
    e = resolver(estudio)
    t = e["t"]
    c = t.get("c") or []
    g = lambda i: c[i] if len(c) > i else None
    y = int(t.get("y") or 2025)
    sx = lambda a: {} if not a else {
        "hombres": {"n": a[0][0], "var_pct": a[0][1]}, "mujeres": {"n": a[1][0], "var_pct": a[1][1]},
        "por_edad": [{"edad": EDADES[i], "n": r[0], "var_pct": r[1]} for i, r in enumerate(a[3:])]}
    ev = t.get("ev") or []
    meses = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
    tops = lambda rows: [{"nombre": D["dict"][r[0]], "contratos": r[1], "pct_total": r[2], "var_pct": r[3]}
                         for r in sorted(rows or [], key=lambda r: -r[1])[:top]]
    geo = []
    for i, nm in enumerate(D["geo"]):
        r = (t.get("ge") or [None] * len(D["geo"]))[i] if t.get("ge") else None
        if r and nm.isupper():
            geo.append({"comunidad": max(CCAA, key=lambda k: SequenceMatcher(None, nz(nm.split(",")[0]), nz(k)).ratio()), "parados": r[0], "var_paro_pct": r[1],
                        "contratos": r[2], "var_contratos_pct": r[3]})
    return {
        **resumen(e), "año": y, "fuente": t.get("u"),
        "demandantes": {"total": g(0), "parados": g(1), "variacion_paro_pct": g(2),
                        "con_empleo_anterior": g(3), "sin_empleo_anterior": g(4)},
        "contratos": {"total": g(5), "personas": g(6), "indefinidos": g(7), "temporales": g(8),
                      "jornada_completa": g(9), "jornada_parcial": g(10)},
        "parados_por_sexo_edad": sx(t.get("sp")), "contratos_por_sexo_edad": sx(t.get("sc")),
        "evolucion": {} if len(ev) < 4 else {
            "parados_mensual": dict(zip(meses, ev[0])), "contratos_mensual": dict(zip(meses, ev[1])),
            "parados_anual": dict(zip(range(y - len(ev[2]) + 1, y + 1), ev[2])),
            "contratos_anual": dict(zip(range(y - len(ev[3]) + 1, y + 1), ev[3]))},
        "ocupaciones_mas_contratadas": tops(t.get("oc")),
        "actividades_mas_contratadas": tops(t.get("ae")),
        "por_comunidad": sorted(geo, key=lambda r: -(r["contratos"] or 0)),
    }


@mcp.tool()
def centros(estudio: str, comunidad: str = "", provincia: str = "", cerca_de: str = "",
            radio_km: float = 30, solo_con_nota: bool = False, nota_max: Optional[float] = None,
            limite: int = 40) -> dict:
    """Centros donde se imparte un estudio, con ubicación, plazas y notas de corte.

    estudio: clave o nombre.  comunidad / provincia: filtran por territorio.
    cerca_de: municipio («Getafe» o «Getafe, Madrid»); ordena por distancia y aplica radio_km.
    nota_max: deja solo centros con alguna nota de corte publicada menor o igual (tu nota).
    En FP cada comunidad publica la nota por vía de acceso y turno; Madrid y La Rioja usan escalas propias."""
    e = resolver(estudio)
    provs = filtro_territorio(comunidad or None, provincia or None)
    origen = lugar(cerca_de) if cerca_de else None
    out = []
    for o in ofertas(e["t"]["key"]):
        if provs and o["prov_code"] not in provs:
            continue
        if solo_con_nota and not o["_tiene_nota"]:
            continue
        if nota_max is not None:
            if o["_escala"] in ESCALA_PROPIA or not any(x <= nota_max for x in o["_notas_num"]):
                continue
        if origen:
            if o["lat"] is None:
                continue
            d = hav(origen[0], origen[1], o["lat"], o["lon"])
            if d > radio_km:
                continue
            o["distancia_km"] = round(d, 1)
        out.append(o)
    out.sort(key=lambda o: (o.get("distancia_km", 0), o.get("provincia") or "", o["centro"]))
    return {"estudio": resumen(e), "referencia": origen[2] if origen else None, "total": len(out),
            "centros": [limpiar(o) for o in out[:max(1, min(limite, 300))]], "aviso": AVISO}


@mcp.tool()
def estudios_con_mi_nota(nota: float, familia: str = "", tipo: str = "", comunidad: str = "",
                         provincia: str = "", cerca_de: str = "", radio_km: float = 30,
                         limite: int = 30) -> dict:
    """Estudios y centros a los que se habría podido entrar con una nota dada, según la última nota de
    corte publicada (alguna vía de acceso con nota de corte ≤ nota).

    Útil para «tengo un 6,8, ¿qué puedo estudiar en Sevilla?». Excluye las fuentes con escala propia
    (Madrid y La Rioja en FP). familia/tipo/comunidad/provincia/cerca_de filtran como en centros()."""
    provs = filtro_territorio(comunidad or None, provincia or None)
    origen = lugar(cerca_de) if cerca_de else None
    res = []
    for e in EST.values():
        t = e["t"]
        if familia and nz(familia) not in nz(e["fam"]):
            continue
        if tipo and nz(tipo)[:4] != nz(tipo_de(t))[:4]:
            continue
        hits = []
        for o in ofertas(t["key"]):
            if not o["_tiene_nota"] or o["_escala"] in ESCALA_PROPIA:
                continue
            if provs and o["prov_code"] not in provs:
                continue
            ok = [x for x in o["_notas_num"] if x <= nota]
            if not ok:
                continue
            if origen:
                if o["lat"] is None:
                    continue
                d = hav(origen[0], origen[1], o["lat"], o["lon"])
                if d > radio_km:
                    continue
                o["distancia_km"] = round(d, 1)
            hits.append((min(ok), o))
        if hits:
            hits.sort(key=lambda h: (h[1].get("distancia_km", 0), h[0]))
            res.append({**resumen(e), "centros_accesibles": len(hits),
                        "ejemplos": [{"centro": o["centro"], "localidad": o.get("localidad") or o.get("universidad"),
                                      "provincia": o.get("provincia"), "nota_corte_minima": n,
                                      **({"distancia_km": o["distancia_km"]} if "distancia_km" in o else {})}
                                     for n, o in hits[:3]]})
    res.sort(key=lambda r: (-(r["contratos_2025"] or 0)))
    return {"nota": nota, "referencia": origen[2] if origen else None, "total_estudios": len(res),
            "estudios": res[:max(1, min(limite, 200))], "aviso": AVISO}


@mcp.tool()
def comparar(estudios: list[str]) -> dict:
    """Compara de 2 a 5 estudios: empleo 2025 (contratos, % indefinidos, paro y su variación,
    ocupación principal) y oferta (número de centros y rango de notas de corte)."""
    out = []
    for s in estudios[:5]:
        e = resolver(s)
        t = e["t"]
        ofs = list(ofertas(t["key"]))
        notas = [x for o in ofs if o["_escala"] not in ESCALA_PROPIA for x in o["_notas_num"]]
        oc = sorted(t.get("oc") or [], key=lambda r: -r[1])
        out.append({**resumen(e), "centros": len(ofs), "centros_con_nota": sum(o["_tiene_nota"] for o in ofs),
                    "nota_corte_min": min(notas) if notas else None, "nota_corte_max": max(notas) if notas else None,
                    "ocupacion_principal": D["dict"][oc[0][0]] if oc else None})
    return {"comparacion": out, "aviso": AVISO}


@mcp.resource("estudios://fuentes")
def fuentes() -> str:
    """Fuentes de los datos y limitaciones."""
    return (AVISO + "\n\nFuentes: SEPE (Observatorio de las Ocupaciones, buscador de titulaciones); QEDU (Ministerio de "
            "Ciencia, Innovación y Universidades); Registro Estatal de Centros Docentes no Universitarios y RUCT "
            "(direcciones); CartoCiudad-IGN (geolocalización); notas de FP de Cataluña, Madrid, Illes Balears, "
            "Comunitat Valenciana, Castilla-La Mancha, Aragón, Cantabria, Murcia, Navarra, Galicia, La Rioja y Andalucía; "
            "plazas de FP de la Junta de Andalucía.")


def main():
    mcp.run()


if __name__ == "__main__":
    main()
