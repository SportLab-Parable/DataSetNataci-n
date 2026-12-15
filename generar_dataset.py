# -*- coding: utf-8 -*-
"""
Obtención y Tratamiento de Datos Deportivos Semánticos - Curso 2026-2027
Anotación semántica (RDF/XML) de datos de Natación Olímpica.

Fuente: https://www.kaggle.com/code/offvarun/olympicswimming
        (CSV "Olympic_Swimming_Results_1912to2020.csv")

País elegido: ESPAÑA (Team = ESP)
Filas anotadas:
  1) Rio 2016   - 200m Butterfly - Women - Mireia Belmonte - Rank 1
  2) London 2012 - 800m Freestyle - Women - Mireia Belmonte - Rank 2

Ontologías reutilizadas: RDF, RDFS, OWL, XSD, FOAF, Dublin Core (dcterms),
IPTC Sport Schema y la ontología de DBpedia. Enlaces (linked data) a DBpedia
(en y es). Los términos nuevos se definen con RDF Schema y se añaden al
final del fichero RDF/XML.

Uso:  python generar_dataset.py [ruta_csv] [fichero_salida]
"""
import csv
import re
import sys
from urllib.parse import quote

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCTERMS, FOAF, OWL, RDF, RDFS, XSD

CSV_PATH = sys.argv[1] if len(sys.argv) > 1 else "Olympic_Swimming_Results_1912to2020.csv"
OUT_PATH = sys.argv[2] if len(sys.argv) > 2 else "dataset_natacion_ESP.rdf"

# ---------------------------------------------------------------- Namespaces
BASE = "http://www.urjc.es/mads/olympicswimming/"
DATA = Namespace(BASE + "data/")             # individuos (datos del grupo)
OS = Namespace(BASE + "ontology#")           # términos nuevos (RDF Schema)
IPTC = Namespace("https://sportschema.org/ontologies/main/")
DBR = Namespace("http://dbpedia.org/resource/")
DBO = Namespace("http://dbpedia.org/ontology/")
ESDBR = Namespace("http://es.dbpedia.org/resource/")

KAGGLE = URIRef("https://www.kaggle.com/code/offvarun/olympicswimming")

# ------------------------------------------- Filas seleccionadas (país + 2 filas)
TEAM = "ESP"
FILAS = [  # criterios que identifican cada fila en la tabla origen
    {"Year": "2016", "Distance (in meters)": "200m", "Stroke": "Butterfly",
     "Gender": "Women", "Athlete": "Mireia Belmonte"},
    {"Year": "2012", "Distance (in meters)": "800m", "Stroke": "Freestyle",
     "Gender": "Women", "Athlete": "Mireia Belmonte"},
]

# ------------------------------------------- Equivalencias con DBpedia (enlaces)
PAISES = {"ESP": ("Spain", "España")}
SEDES = {"Rio": "Rio_de_Janeiro", "Rio de Janeiro": "Rio_de_Janeiro",
         "London": "London", "Tokyo": "Tokyo", "Beijing": "Beijing",
         "Athens": "Athens", "Sydney": "Sydney"}
ESTILOS = {"Butterfly": "Butterfly_stroke", "Freestyle": "Freestyle_swimming",
           "Backstroke": "Backstroke", "Breaststroke": "Breaststroke",
           "Individual Medley": "Individual_medley"}
GENERO_EN = {"Women": "Women's", "Men": "Men's"}


def slug(texto):
    return re.sub(r"[^A-Za-z0-9]+", "_", texto.strip()).strip("_")


def dbr(nombre):
    """URI de DBpedia con los caracteres especiales codificados (–, ')."""
    return URIRef(str(DBR) + quote(nombre, safe="_()"))


def a_duracion(resultado):
    """'00:02:04.850000' o '2:04.85' o '52.19' -> xsd:duration (PT2M4.85S)."""
    partes = [float(p) for p in resultado.strip().split(":")]
    while len(partes) < 3:
        partes.insert(0, 0.0)
    h, m, s = partes
    dur = "PT" + (f"{int(h)}H" if h else "") + (f"{int(m)}M" if m else "")
    return dur + f"{round(s, 2):g}S"


def leer_filas(ruta):
    with open(ruta, newline="", encoding="utf-8") as f:
        lector = csv.DictReader(f)
        for idx, fila in enumerate(lector):
            fila = {k.strip(): (v or "").strip() for k, v in fila.items() if k}
            if fila.get("Team") != TEAM:
                continue
            for criterio in FILAS:
                if all(fila.get(k) == v for k, v in criterio.items()):
                    yield idx, fila


def nuevo_grafo():
    g = Graph()
    for p, ns in [("rdf", RDF), ("rdfs", RDFS), ("owl", OWL), ("xsd", XSD),
                  ("foaf", FOAF), ("dcterms", DCTERMS), ("iptc", IPTC),
                  ("dbr", DBR), ("dbo", DBO), ("esdbr", ESDBR),
                  ("os", OS), ("data", DATA)]:
        g.bind(p, ns)
    return g


# ===================================================================== DATOS
def anotar_datos(filas):
    g = nuevo_grafo()
    for idx, f in filas:
        anyo, sede = f["Year"], f["Location"]
        distancia = int(re.sub(r"\D", "", f["Distance (in meters)"]))
        estilo, genero = f["Stroke"], f["Gender"]
        relevo = f["Relay?"] not in ("0", "", "False", "false")

        # --- País / equipo
        equipo = DATA["team/" + f["Team"]]
        en, es = PAISES[f["Team"]]
        g.add((equipo, RDF.type, IPTC.Team))
        g.add((equipo, FOAF.name, Literal(en, lang="en")))
        g.add((equipo, FOAF.name, Literal(es, lang="es")))
        g.add((equipo, OS.countryCode, Literal(f["Team"])))
        g.add((equipo, DBO.country, DBR[en]))

        # --- Deportista
        atleta = DATA["athlete/" + slug(f["Athlete"])]
        g.add((atleta, RDF.type, FOAF.Person))
        g.add((atleta, RDF.type, IPTC.Individual))
        g.add((atleta, FOAF.name, Literal(f["Athlete"])))
        g.add((atleta, FOAF.gender, Literal("female" if genero == "Women" else "male")))
        g.add((atleta, OS.representsTeam, equipo))
        g.add((atleta, OWL.sameAs, DBR[slug(f["Athlete"])]))
        g.add((atleta, OWL.sameAs, ESDBR[slug(f["Athlete"])]))

        # --- Juegos Olímpicos (competición) y sede
        juegos = DATA[f"games/{slug(sede)}{anyo}"]
        g.add((juegos, RDF.type, IPTC.Competition))
        g.add((juegos, DCTERMS.title, Literal(f"{sede} {anyo} Summer Olympics", lang="en")))
        g.add((juegos, DCTERMS.date, Literal(anyo, datatype=XSD.gYear)))
        g.add((juegos, IPTC.location, DBR[SEDES.get(sede, slug(sede))]))
        g.add((juegos, OWL.sameAs, DBR[f"{anyo}_Summer_Olympics"]))

        # --- Prueba (evento)
        prueba = DATA[f"event/{slug(sede)}{anyo}_{genero}_{distancia}m_{slug(estilo)}"]
        g.add((prueba, RDF.type, OS.SwimmingEvent))
        g.add((prueba, DCTERMS.title,
               Literal(f"{genero} {distancia}m {estilo} - {sede} {anyo}", lang="en")))
        g.add((prueba, DCTERMS.isPartOf, juegos))
        g.add((prueba, OS.distanceInMeters, Literal(distancia, datatype=XSD.integer)))
        g.add((prueba, OS.stroke, DBR[ESTILOS.get(estilo, slug(estilo))]))
        g.add((prueba, OS.isRelay, Literal(relevo, datatype=XSD.boolean)))
        g.add((prueba, OS.eventGender, Literal(genero)))
        g.add((prueba, RDFS.seeAlso, dbr(
            f"Swimming_at_the_{anyo}_Summer_Olympics_–_{GENERO_EN[genero]}_"
            f"{distancia}_metre_{estilo.lower()}")))

        # --- Resultado (la fila de la tabla)
        res = DATA[f"result/{idx}"]
        g.add((res, RDF.type, OS.SwimmingResult))
        g.add((res, IPTC.participationBy, atleta))
        g.add((res, IPTC.participationIn, prueba))
        g.add((res, IPTC.rank, Literal(int(f["Rank"]), datatype=XSD.integer)))
        g.add((res, OS.resultTime, Literal(a_duracion(f["Results"]), datatype=XSD.duration)))
        g.add((res, OS.rawResult, Literal(f["Results"])))
        g.add((res, OS.sourceRowIndex, Literal(idx, datatype=XSD.integer)))
        g.add((res, DCTERMS.source, KAGGLE))
    return g


# ========================================================= RDF SCHEMA (nuevos)
def definir_esquema():
    g = nuevo_grafo()
    onto = URIRef(BASE + "ontology")

    def clase(c, padre, en, es, com):
        g.add((c, RDF.type, RDFS.Class))
        g.add((c, RDFS.subClassOf, padre))
        g.add((c, RDFS.label, Literal(en, lang="en")))
        g.add((c, RDFS.label, Literal(es, lang="es")))
        g.add((c, RDFS.comment, Literal(com, lang="es")))
        g.add((c, RDFS.isDefinedBy, onto))

    def prop(p, dom, rng, en, es, com):
        g.add((p, RDF.type, RDF.Property))
        g.add((p, RDFS.domain, dom))
        g.add((p, RDFS.range, rng))
        g.add((p, RDFS.label, Literal(en, lang="en")))
        g.add((p, RDFS.label, Literal(es, lang="es")))
        g.add((p, RDFS.comment, Literal(com, lang="es")))
        g.add((p, RDFS.isDefinedBy, onto))

    clase(OS.SwimmingEvent, IPTC.Event, "Swimming event", "Prueba de natación",
          "Prueba olímpica de natación definida por distancia, estilo, género y si es relevo.")
    clase(OS.SwimmingResult, IPTC.CompetitorParticipation, "Swimming result",
          "Resultado de natación",
          "Participación de un nadador o equipo en una prueba, con su tiempo y puesto.")

    prop(OS.distanceInMeters, OS.SwimmingEvent, XSD.integer, "distance in meters",
         "distancia en metros", "Distancia de la prueba expresada en metros.")
    prop(OS.stroke, OS.SwimmingEvent, RDFS.Resource, "stroke", "estilo",
         "Estilo de nado de la prueba (recurso de DBpedia).")
    prop(OS.isRelay, OS.SwimmingEvent, XSD.boolean, "is relay", "es relevo",
         "Indica si la prueba es de relevos (columna Relay?).")
    prop(OS.eventGender, OS.SwimmingEvent, RDFS.Literal, "event gender",
         "categoría de género", "Categoría de la prueba (Men / Women).")
    prop(OS.resultTime, OS.SwimmingResult, XSD.duration, "result time",
         "tiempo", "Marca obtenida normalizada como xsd:duration.")
    prop(OS.rawResult, OS.SwimmingResult, RDFS.Literal, "raw result",
         "resultado original", "Valor de la columna Results tal y como aparece en la fuente.")
    prop(OS.sourceRowIndex, OS.SwimmingResult, XSD.integer, "source row index",
         "índice de fila", "Índice de la fila en la tabla origen de Kaggle.")
    prop(OS.representsTeam, FOAF.Person, IPTC.Team, "represents team",
         "representa a", "Equipo nacional al que representa el deportista.")
    prop(OS.countryCode, IPTC.Team, RDFS.Literal, "country code",
         "código de país", "Código olímpico (COI) de tres letras del equipo.")
    return g


# ============================================== Serialización: datos + esquema
def cuerpo(xml):
    """Contenido interior de <rdf:RDF ...> ... </rdf:RDF>."""
    ini = xml.index(">", xml.index("<rdf:RDF")) + 1
    return xml[ini:xml.rindex("</rdf:RDF>")].strip("\n")


def main():
    filas = list(leer_filas(CSV_PATH))
    if len(filas) != len(FILAS):
        sys.exit(f"Se esperaban {len(FILAS)} filas y se encontraron {len(filas)}")
    datos, esquema = anotar_datos(filas), definir_esquema()

    completo = nuevo_grafo()
    for t in list(datos) + list(esquema):
        completo.add(t)
    xml_completo = completo.serialize(format="xml")
    cabecera = xml_completo[:xml_completo.index(">", xml_completo.index("<rdf:RDF")) + 1]

    salida = (cabecera + "\n"
              + "  <!-- ===== DATOS ANOTADOS: ESP (2 filas) ===== -->\n"
              + cuerpo(datos.serialize(format="xml")) + "\n"
              + "  <!-- ===== NUEVOS TÉRMINOS DEFINIDOS CON RDF SCHEMA ===== -->\n"
              + cuerpo(esquema.serialize(format="xml")) + "\n</rdf:RDF>\n")
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(salida)

    # Comprobación: el fichero se vuelve a parsear y debe dar las mismas tripletas
    comprobacion = Graph().parse(OUT_PATH, format="xml")
    assert len(comprobacion) == len(completo), "Error en la serialización"
    print(f"{OUT_PATH}: {len(datos)} tripletas de datos + "
          f"{len(esquema)} de RDF Schema = {len(comprobacion)} tripletas")


if __name__ == "__main__":
    main()
