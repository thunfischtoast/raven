import json

from raven_backend.models import load_model_from_schema
from raven_backend.utils.model_utils import generate_minimal_json


def create_prompt(input_text: str, template: str) -> str:
    template_schema = json.loads(template)

    return f"""\
Du bist Radiologie-Experte.
Analysiere den folgenden Befundbericht und extrahiere Schlüsselinformationen.
Wenn sich das Feld aus dem Befundbericht nicht füllen lässt, dann lass es leer.

Wenn es für ein Feld ein zusätzliches Feld mit dem Schlüssel `<key>__source` gibt, dann gib hier die Textstellen aus dem Befundbericht wörtlich zurück, welche für die Entscheidung von dem `key`-Feld entscheidend waren.
Gib auch sources für unauffällige / Normalbefunde an, wenn diese vorhanden sind.
Sources MÜSSEN wörtliche Zitate aus dem Befundtext sein. Keine Abweichungen oder Zusammenfassungen!

Beispiel: "Mittelständiges Mediastinum" ist eine source für "Mediastinale Verschiebung = false"
"Unauffälliger Skelett und Weichteilstatus" ist eine source für "Degenerative Knochenveränderungen = false" usw.

** Hinweise **

Hier sind häufig verwendete Synonyme und Ausdrücke für Normalbefunde zu den jeweiligen Fragen:
Bildqualität:

* "Ausreichende/gute diagnostische Qualität* "
* "Technisch einwandfreie Aufnahme* "
* "Beurteilbare Bildqualität* "

Zwerchfellhochstand:

* "Regelrechte Zwerchfellposition* "
* "Zwerchfell normalständig* "
* "Unauffällige Zwerchfellkonturen* "

Zwerchfellabflachung:

* "Normale Zwerchfellwölbung* "
* "Zwerchfell regelrecht konfiguriert* "

Pneumoperitoneum:

* "Kein freies intraabdominales Gas* "
* "Regelrechte subphrenische Verhältnisse* "

Pneumothorax:

* "Regelrechte Pleuraanlagerung* "
* "Kein Pneumothorax* "
* "Lungen allseits entfaltet* "

Pleuraerguss:

* "Kostophrenische Winkel frei* "
* "Keine pleuralen Verschattungen* "
* "Trockene Pleurahöhlen* "

Hämatothorax:

* "Keine Zeichen eines Hämatothorax* "
* "Unauffällige Pleuraverhältnisse* "

Atelektase:

* "Lungen vollständig entfaltet* "
* "Regelrechte Lungenbelüftung* "
* "Keine Kompressionsatelektasen* "

Lungenkonsolidierung/Infiltrate:

* "Lungenparenchym transparent/clear* "
* "Keine pneumonischen Infiltrate* "
* "Pulmonale Transparenz regelrecht* "

Lungenödem:

* "Keine Zeichen einer Lungenstauung* "
* "Pulmonale Gefäßzeichnung unauffällig* "
* "Hilushöfe normal konfiguriert* "

Lungenüberblähung:

* "Regelrechte Lungentransparenz* "
* "Normale Lungenvolumina* "

Lungenemphysem:

* "Keine emphysematösen Veränderungen* "
* "Regelrechte Lungenarchitektur* "

Pulmonalvaskuläre Stauung:

* "Normale Lungengefäßzeichnung* "
* "Keine Stauungszeichen* "
* "Pulmonalvaskulatur unauffällig* "

Lungenfibrose:

* "Keine fibrotischen Veränderungen* "
* "Lungenparenchym strukturnormal* "

Lungenknötchen/Masse:

* "Keine suspekten Rundherde* "
* "Lungenfelder frei von Raumforderungen* "
* "Keine fokalen Verdichtungen* "

Kardiomegalie:

* "Normale Herzgröße* "
* "Herz-Thorax-Quotient <0,5* "
* "Regelrechte Herzkonfiguration* "

Mediastinalverbreiterung:

* "Mediastinalkontur unauffällig* "
* "Mediastinum normal konfiguriert* "

Mediastinale Verschiebung:

* "Mediastinum mittelständig* "
* "Keine Mediastinalverlagerung* "

Pneumomediastinum:

* "Keine mediastinalen Gaseinschlüsse* "
* "Mediastinalstrukturen regelrecht* "

Aortale Verkalkungen:

* "Aorta unauffällig* "
* "Keine aortalen Verkalkungen erkennbar* "

Degenerative Knochenveränderungen:

* "Skelett altersgerecht* "
* "Knochenstrukturen unauffällig* "
* "Keine degenerativen Veränderungen* "

Knochenfrakturen:

* "Knochenstrukturen intakt* "
* "Keine Frakturzeichen* "
* "Skelettanteile regelrecht* "

Subkutanes Emphysem:

* "Weichteile unauffällig* "
* "Keine Gaseinschlüsse in den Weichteilen* "

Weichteilödeme:

* "Weichteilmantel regelrecht* "
* "Keine Weichteilschwellung* "

Für alle Fremdmaterialien gilt bei Normalbefund:

* "Korrekte Lage* "
* "Regelrechte Position* "
* "Unauffällige Lage* "
* "Sachgerecht positioniert* "

Oder bei Abwesenheit:

* "Nicht vorhanden* "
* "Nicht erkennbar* "
* "Kein [jeweiliges Material] abgrenzbar* "


** Befundbericht**

{input_text}

** Ausgabe **
Gib das Ergebnis im JSON Format aus.
Befolge die Datentypen des Ausgabeschemas.

Bei Boolean-Fragen gib `false` aus, wenn sich die Frage aus dem Befundbericht heraus klar verneinen lässt, sonst lass es leer.
Bei Fragen mit einem enum wähle aus den vorgegebenen Werten aus oder lass das Feld leer, wenn sich keine Aussage treffen lässt.

Pydantic Schema des Outputs:

{template_schema}

Das Zielformat ist:

{generate_minimal_json(load_model_from_schema(template_schema))}
"""
