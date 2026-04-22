import json

from raven_backend.models import load_model_from_schema
from raven_backend.utils.model_utils import generate_minimal_json


def create_prompt(input_text: str, template: str) -> str:
    template_schema = json.loads(template)

    return f"""\
    Du bist Radiologie-Experte.
    Analysiere den folgenden Befundbericht und extrahiere Schlüsselinformationen.
    Zitiere die zu extrahierenden Feldern passende Textanteile wörtlich.
    Vermeide es, Text zusammenzufassen.
    Vermeide es, den selben Text mehreren Feldern zuzuweisen.

    Befundbericht: "{input_text}"

    *Zusätzliche Anweisung zu einigen Feldern*
    Aufnahmetechnik: Die komplette Aufnahmetechnik, inkl. Patientenlagerung und Ort, ohne Datum
    Vergleichsaufnahme: Alle Informationen zu vorhandenen Voraufnahmen, inbes. der letzten Aufnahme inkl. Datum, wenn vorhanden.
    Anamnese: Die komplette genannte Vorgeschichte. Bei langen Vorgeschichten alle genannten Informationen. Auch Informationen mit "Jetzt/Aktuell", die den aktuellen Anlass der Untersuchung anzeigen, gehören dazu.
    Fragestellung: Die komplette Fragestellung der Anforderung. Grüße/Dankessagungen können weggelassen werden.
    Fremdmaterial: Alle Informationen zu im Körper enthaltenem Fremdmaterial, inkl. Lagebeschreibung. Lediglich aufliegende Elektroden o.ä. können ignoriert werden.
    Pneumothorax: Inkl. vollständiger Lagebeschreibung, wenn vorhanden.
    Pleuraerguss: Inkl. vollständiger Lagebeschreibung, wenn vorhanden.
    Beurteilung: Wenn der Bericht eine explizite Beurteilung enthält soll diese hier komplett aufgeführt werden. Wenn der gesamte Text aus der Beurteilung besteht sollen in diesem Feld alle Informationen wiederholt werden, welche zur Beantwortung der Fragestellung nötig sind.

    *Ausgabe*
    Gib das Ergebnis im JSON Format aus.

    Pydantic Schema des Outputs:

    {template_schema}

    Das Zielformat ist:

    {generate_minimal_json(load_model_from_schema(template_schema))}
    """
