from pydantic import BaseModel


class Aufnahmetechnik(BaseModel):
    projektionen: str
    aufnahmequalitaet: str
    patientenposition: str


class KnochenWeichteile(BaseModel):
    thoraxwand_und_rippen: str
    wirbelsaeule: str
    schultern_und_claviculae: str
    weichteilmantel: str


class ZwerchfellSeite(BaseModel):
    rechts: str
    links: str


class Zwerchfell(BaseModel):
    kontur_und_position: ZwerchfellSeite
    winkel: ZwerchfellSeite
    beweglichkeit: str


class Herzsilhouette(BaseModel):
    beschreibung: str
    herz_thorax_quotient: float | None


class Hili(BaseModel):
    rechts: str
    links: str


class Mediastinum(BaseModel):
    breite_und_position: str
    herzsilhouette: Herzsilhouette
    aorta_und_gefaesse: str
    hili: Hili


class Transparenz(BaseModel):
    rechts: str
    links: str


class Pleura(BaseModel):
    erguesse: str
    verdickungen: str


class Lunge(BaseModel):
    transparenz: Transparenz
    lungenzeichnung: str
    interstitielle_veraenderungen: str
    infiltrate_verschattungen: str
    pleura: Pleura
    pneumothorax: str


class ZusaetzlicheBefunde(BaseModel):
    fremdkoerper: str
    implantate_katheter: str
    sonstige_auffaelligkeiten: str


class Beurteilung(BaseModel):
    zusammenfassung: str
    vergleich_voraufnahmen: str | None
    empfehlungen: str | None


class Metadaten(BaseModel):
    datum: str
    untersucher: str
    befund_status: str


class ThoraxBefund(BaseModel):
    aufnahmetechnik: Aufnahmetechnik
    knochen_weichteile: KnochenWeichteile
    zwerchfell: Zwerchfell
    mediastinum: Mediastinum
    lunge: Lunge
    zusaetzliche_befunde: ZusaetzlicheBefunde
    beurteilung: Beurteilung
    metadaten: Metadaten


ThoraxBefund.model_json_schema()
