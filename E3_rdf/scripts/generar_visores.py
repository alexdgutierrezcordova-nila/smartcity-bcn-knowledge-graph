"""Genera páginas HTML para ver los archivos del proyecto desde la exposición.

El navegador no muestra bien .ttl, .csv, .py o .rq abiertos con file:// (algunos los descarga).
Este script crea una página HTML por archivo en E3_rdf/informe/archivos/:

    - CSV        -> tabla
    - TTL/PY/RQ  -> texto con números de línea
    - JSON crudo -> texto con formato (los muy grandes se recortan y se indica cuántos registros hay)
    - índices    -> datos procesados, consultas SPARQL y todos los archivos

Uso:
    uv run --no-project python E3_rdf/scripts/generar_visores.py
"""

from __future__ import annotations

import csv
import html
import json
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
SALIDA = RAIZ / "E3_rdf" / "informe" / "archivos"

ESTILO = """
body { margin: 0; font: 16px/1.5 "Avenir Next", "Segoe UI", system-ui, sans-serif; color: #1c2430; background: #fbfcfd; }
header { position: sticky; top: 0; background: #fff; border-bottom: 1px solid #d9dee5; padding: 14px 28px; z-index: 2; }
header h1 { font: 700 24px "Avenir Next Condensed", "Avenir Next", sans-serif; margin: 0; }
header p { margin: 2px 0 0; color: #4a5563; font-size: 14px; }
header code { background: #eef1f5; padding: 1px 6px; border-radius: 4px; }
main { padding: 20px 28px 60px; }
pre { margin: 0; font: 14px/1.55 "SF Mono", Menlo, monospace; white-space: pre-wrap; word-break: break-word; }
.lineas { display: grid; grid-template-columns: auto 1fr; column-gap: 16px; font: 14px/1.55 "SF Mono", Menlo, monospace; }
.lineas code { font: inherit; white-space: pre-wrap; word-break: break-word; }
.n { color: #8a94a3; text-align: right; user-select: none; }
.com { color: #6b7685; }
.suj { color: #2d5f9a; font-weight: 700; }
.lit { color: #2e7d3a; }
table { border-collapse: collapse; font-size: 14px; }
th, td { border-bottom: 1px solid #d9dee5; padding: 6px 10px; text-align: left; vertical-align: top; }
th { position: sticky; top: 77px; background: #f1f3f6; }
td { max-width: 420px; overflow-wrap: break-word; }
td:first-child { white-space: nowrap; color: #8a94a3; }
.aviso { background: #fcf0da; border: 1px solid #b8791f; border-radius: 6px; padding: 10px 14px; margin-bottom: 16px; }
ul.indice { list-style: none; padding: 0; columns: 2; }
ul.indice li { margin: 0 0 8px; break-inside: avoid; }
a { color: #2d5f9a; }
h2 { font: 700 20px "Avenir Next Condensed", "Avenir Next", sans-serif; margin: 26px 0 8px; }
"""


def pagina(titulo: str, ruta: str, cuerpo: str, descripcion: str = "") -> str:
    desc = f" · {html.escape(descripcion)}" if descripcion else ""
    return (
        f'<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{html.escape(titulo)}</title><style>{ESTILO}</style></head><body>"
        f'<header><h1>{html.escape(titulo)}</h1><p>Archivo: <code>{html.escape(ruta)}</code>{desc}</p></header>'
        f"<main>{cuerpo}</main></body></html>"
    )


def resaltar_ttl(linea: str) -> str:
    """Colorea comentarios, sujetos (inicio de línea) y literales entre comillas."""
    esc = html.escape(linea)
    if linea.lstrip().startswith("#"):
        return f'<span class="com">{esc}</span>'
    esc = re.sub(r"(&quot;.*?&quot;(?:@\w+|\^\^[\w:]+)?)", r'<span class="lit">\1</span>', esc)
    return re.sub(r"^([\w-]+:[^\s;,.]*[^\s;,]*)", r'<span class="suj">\1</span>', esc)


def con_lineas(texto: str, ttl: bool = False) -> str:
    # Una fila por línea: el número queda alineado aunque la línea se parta en varias.
    filas = "".join(
        f'<span class="n">{i}</span><code>{(resaltar_ttl(l) if ttl else html.escape(l)) or " "}</code>'
        for i, l in enumerate(texto.splitlines(), 1)
    )
    return f'<div class="lineas">{filas}</div>'


def visor_texto(origen: Path, nombre: str, descripcion: str = "") -> str:
    texto = origen.read_text(encoding="utf-8")
    ttl = origen.suffix in {".ttl", ".rq"}
    total = len(texto.splitlines())
    return pagina(origen.name, str(origen.relative_to(RAIZ)), con_lineas(texto, ttl), descripcion or f"{total} líneas")


def visor_csv(origen: Path, descripcion: str = "") -> str:
    with origen.open(encoding="utf-8", newline="") as f:
        filas = list(csv.reader(f))
    cab, datos = filas[0], filas[1:]
    th = "".join(f"<th>{html.escape(c)}</th>" for c in ["#"] + cab)
    trs = "".join(
        "<tr>" + f"<td>{i}</td>" + "".join(f"<td>{html.escape(c)}</td>" for c in fila) + "</tr>"
        for i, fila in enumerate(datos, 1)
    )
    extra = f"{len(datos)} filas, {len(cab)} columnas" + (f" · {descripcion}" if descripcion else "")
    return pagina(origen.name, str(origen.relative_to(RAIZ)), f"<table><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table>", extra)


def recortar(obj, maximo: int):
    """Recorta listas largas dentro del JSON y devuelve (objeto, avisos)."""
    avisos = []

    def rec(o, camino):
        if isinstance(o, list):
            if len(o) > maximo:
                avisos.append(f"{camino or 'raíz'}: se muestran {maximo} de {len(o)} elementos")
                o = o[:maximo]
            return [rec(x, f"{camino}[]") for x in o]
        if isinstance(o, dict):
            return {k: rec(v, f"{camino}.{k}" if camino else k) for k, v in o.items()}
        if isinstance(o, str) and len(o) > 400:
            return o[:400] + f"… ({len(o)} caracteres)"
        return o

    return rec(obj, ""), avisos


def visor_json(origen: Path, maximo: int = 4) -> str:
    datos = json.loads(origen.read_text(encoding="utf-8"))
    corto, avisos = recortar(datos, maximo)
    aviso = ""
    if avisos:
        aviso = '<div class="aviso">Archivo grande: se recortó para poder leerlo. ' + "; ".join(
            html.escape(a) for a in dict.fromkeys(avisos)
        ) + ".</div>"
    texto = json.dumps(corto, ensure_ascii=False, indent=2)
    return pagina(origen.name, str(origen.relative_to(RAIZ)), aviso + con_lineas(texto), "respuesta original de la API")


def indice(titulo: str, grupos: list[tuple[str, list[tuple[str, str]]]]) -> str:
    cuerpo = ""
    for nombre, enlaces in grupos:
        lis = "".join(f'<li><a href="{html.escape(h)}">{html.escape(t)}</a></li>' for t, h in enlaces)
        cuerpo += f"<h2>{html.escape(nombre)}</h2><ul class='indice'>{lis}</ul>"
    return pagina(titulo, "E3_rdf/informe/archivos/", cuerpo)


def main() -> None:
    SALIDA.mkdir(parents=True, exist_ok=True)
    escritos: dict[str, str] = {}

    def guardar(nombre: str, contenido: str) -> str:
        (SALIDA / nombre).write_text(contenido, encoding="utf-8")
        escritos[nombre] = contenido
        return nombre

    # Datos procesados (los 11 CSV)
    procesados = sorted((RAIZ / "datos" / "procesados").glob("*.csv"))
    enlaces_csv = [(p.name, guardar(f"{p.stem}.csv.html", visor_csv(p))) for p in procesados]
    guardar("datos_procesados.html", indice("Datos procesados: los 11 CSV", [("CSV definitivos", enlaces_csv)]))

    # Datos crudos
    crudos = []
    for p in sorted((RAIZ / "datos" / "crudos").glob("*/*.json")):
        crudos.append((p.name, guardar(f"{p.stem}.json.html", visor_json(p))))

    # Modelo
    modelo = RAIZ / "E3_rdf" / "modelo"
    enl_modelo = [
        ("vocab.ttl (clases y propiedades propias)", guardar("vocab.ttl.html", visor_texto(modelo / "vocab.ttl", "vocab.ttl"))),
        ("mapeo_campos.csv (diccionario de datos)", guardar("mapeo_campos.csv.html", visor_csv(modelo / "mapeo_campos.csv", "campo de origen → término del modelo"))),
        ("vocabularios_reutilizados.csv", guardar("vocabularios_reutilizados.csv.html", visor_csv(modelo / "vocabularios_reutilizados.csv", "por qué se eligió cada término"))),
        ("modelo_datos.png (diagrama)", "../../modelo/modelo_datos.png"),
    ]

    # RDF generado
    rdf = RAIZ / "E3_rdf" / "rdf"
    enl_rdf = [(p.name, guardar(f"{p.stem}.ttl.html", visor_texto(p, p.name, "tripletas generadas"))) for p in sorted(rdf.glob("*.ttl"))]
    enl_rdf.append(("estadisticas.md", guardar("estadisticas.md.html", visor_texto(rdf / "estadisticas.md", "estadisticas.md"))))

    # Código
    codigo = []
    for p in [
        RAIZ / "E2_extraccion" / "scripts" / "capturar.py",
        RAIZ / "E2_extraccion" / "scripts" / "procesar_datos.py",
        RAIZ / "E3_rdf" / "scripts" / "preprocesar.py",
        RAIZ / "E3_rdf" / "scripts" / "generar_rdf.py",
        RAIZ / "E3_rdf" / "scripts" / "cargar_graphdb.py",
    ]:
        codigo.append((str(p.relative_to(RAIZ)), guardar(f"{p.stem}.py.html", visor_texto(p, p.name))))

    # Consultas SPARQL
    sparql = [(p.name, guardar(f"{p.stem}.rq.html", visor_texto(p, p.name))) for p in sorted((RAIZ / "E3_rdf" / "sparql").glob("*.rq"))]
    guardar("consultas_sparql.html", indice("Consultas SPARQL", [("Consultas de la demo", sparql[:7]), ("Preguntas de competencia", sparql[7:])]))

    # Documentos de cada entregable
    docs = [
        ("Informe final (las 3 fases)", "../informe_proyecto.html"),
        ("Guía de estudio para la exposición", guardar("guia_estudio.md.html", visor_texto(RAIZ / "E3_rdf" / "informe" / "guia_estudio.md", "guía"))),
        ("Notebook E3: generación RDF (HTML)", "../../notebooks/E3_generacion_rdf.html"),
        ("Notebook E2: extracción y limpieza (HTML)", "../../../E2_extraccion/notebooks/E2_extraccion_limpieza.html"),
        ("E1: preguntas de competencia y fuentes", guardar("E1_base_corregida.md.html", visor_texto(RAIZ / "E1_dominio" / "E1_base_corregida.md", "E1"))),
        ("Guía de la demo en GraphDB", guardar("GUIA_GRAPHDB.md.html", visor_texto(RAIZ / "E3_rdf" / "GUIA_GRAPHDB.md", "guía"))),
    ]

    guardar(
        "index.html",
        indice(
            "Archivos del proyecto",
            [
                ("Documentos", docs),
                ("Modelo", enl_modelo),
                ("RDF generado (las tripletas)", enl_rdf),
                ("Datos procesados (11 CSV)", enlaces_csv),
                ("Datos crudos (respuesta de cada API)", crudos),
                ("Código", codigo),
                ("Consultas SPARQL", sparql),
            ],
        ),
    )
    print(f"{len(escritos)} páginas en {SALIDA.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
