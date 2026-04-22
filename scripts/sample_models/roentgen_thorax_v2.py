import json

from pydantic import BaseModel


class RoentgenThoraxV2Befund(BaseModel):
    aufnahmetechnik: str | None
    vergleichsaufnahme: str | None
    indikation_fragestellung: str | None
    fremdmaterial: str | None
    pneumothorax: str | None
    trachea: str | None
    mediastinalsilhouette: str | None
    herzsilhouette: str | None
    hili: str | None
    lungenparenchym: str | None
    zwerchfell: str | None
    pleuraerguss: str | None
    knochen: str | None
    weichteile: str | None
    beurteilung: str | None


json.dumps(RoentgenThoraxV2Befund.model_json_schema())

model = RoentgenThoraxV2Befund
