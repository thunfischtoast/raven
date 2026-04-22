from pydantic import BaseModel


class ThoraxRoentgenBefund(BaseModel):
    zwerchfell: str
    lungenparenchym: str
    pneumonie: str
    herz: str
    beurteilung: str


class RadiologieBefund(BaseModel):
    modalitaet: str
    indikation: str
    technik: str
    befund: ThoraxRoentgenBefund
