# -*- coding: utf-8 -*-
"""Comprueba dataset_natacion_ESP.rdf con rdflib y crea validacion.html
(código RDF/XML + tabla de tripletas). No es el validador del W3C.
Ponlo en la misma carpeta que el .rdf y ejecútalo."""
import html
import webbrowser
from datetime import datetime
from pathlib import Path

import rdflib

carpeta = Path(__file__).resolve().parent
ruta = carpeta / "dataset_natacion_ESP.rdf"
codigo = ruta.read_text(encoding="utf-8")
g = rdflib.Graph().parse(data=codigo, format="xml")  # falla si el RDF/XML no es válido

e = html.escape
filas = "".join(
    f"<tr><td>{i}</td>" + "".join(f"<td>{e(t.n3())}</td>" for t in tripleta) + "</tr>\n"
    for i, tripleta in enumerate(sorted(g), 1))
lineas = "\n".join(f"{i:>3}: {e(l)}" for i, l in enumerate(codigo.splitlines(), 1))

salida = carpeta / "validacion.html"
salida.write_text(f"""<!DOCTYPE html><html lang="es"><meta charset="utf-8">
<title>Comprobación RDF/XML con rdflib</title>
<style>body{{font:14px sans-serif;margin:20px}}table{{border-collapse:collapse;width:100%;table-layout:fixed}}
td,th{{border:1px solid #999;padding:3px 5px;font:11px monospace;overflow-wrap:anywhere;text-align:left}}
th:first-child{{width:32px}}pre{{font-size:11px;white-space:pre-wrap;overflow-wrap:anywhere}}</style>
<h1>Comprobación RDF/XML con rdflib {rdflib.__version__}</h1>
<p>{ruta.name}: RDF/XML leído sin errores, {len(g)} tripletas. {datetime.now():%d/%m/%Y %H:%M}</p>
<h2>Tripletas</h2><table><tr><th>N.º</th><th>Sujeto</th><th>Predicado</th><th>Objeto</th></tr>
{filas}</table><h2>Código RDF/XML</h2><pre>{lineas}</pre></html>""", encoding="utf-8")
print(f"RDF/XML correcto: {len(g)} tripletas -> {salida}")
webbrowser.open(salida.as_uri())
