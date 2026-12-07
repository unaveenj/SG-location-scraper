from __future__ import annotations
from enum import Enum


class StrEnum(str, Enum):
    def __str__(self) -> str:
        return self.value


class AreaGroup(StrEnum):
    NEIGHBOURHOOD = "Neighbourhoods"
    PLANNING_AREA = "Planning areas"


class Area(Enum):
    # (label, group, query_override or None)
    JOO_CHIAT = ("Joo Chiat", AreaGroup.NEIGHBOURHOOD, None)
    KATONG = ("Katong", AreaGroup.NEIGHBOURHOOD, None)
    SIGLAP = ("Siglap", AreaGroup.NEIGHBOURHOOD, None)
    TIONG_BAHRU = ("Tiong Bahru", AreaGroup.NEIGHBOURHOOD, None)
    HOLLAND_VILLAGE = ("Holland Village", AreaGroup.NEIGHBOURHOOD, None)
    DEMPSEY = ("Dempsey", AreaGroup.NEIGHBOURHOOD, None)
    KAMPONG_GLAM = ("Kampong Glam", AreaGroup.NEIGHBOURHOOD, None)
    LITTLE_INDIA = ("Little India", AreaGroup.NEIGHBOURHOOD, None)
    CHINATOWN = ("Chinatown", AreaGroup.NEIGHBOURHOOD, None)
    TANJONG_PAGAR = ("Tanjong Pagar", AreaGroup.NEIGHBOURHOOD, None)
    SERANGOON_GARDENS = ("Serangoon Gardens", AreaGroup.NEIGHBOURHOOD, None)
    UPPER_THOMSON = ("Upper Thomson", AreaGroup.NEIGHBOURHOOD, None)
    JALAN_BESAR = ("Jalan Besar", AreaGroup.NEIGHBOURHOOD, None)
    EVERTON_PARK = ("Everton Park", AreaGroup.NEIGHBOURHOOD, None)

    ANG_MO_KIO = ("Ang Mo Kio", AreaGroup.PLANNING_AREA, None)
    BEDOK = ("Bedok", AreaGroup.PLANNING_AREA, None)
    BISHAN = ("Bishan", AreaGroup.PLANNING_AREA, None)
    BUKIT_BATOK = ("Bukit Batok", AreaGroup.PLANNING_AREA, None)
    BUKIT_MERAH = ("Bukit Merah", AreaGroup.PLANNING_AREA, None)
    BUKIT_PANJANG = ("Bukit Panjang", AreaGroup.PLANNING_AREA, None)
    BUKIT_TIMAH = ("Bukit Timah", AreaGroup.PLANNING_AREA, None)
    CHANGI = ("Changi", AreaGroup.PLANNING_AREA, None)
    CHOA_CHU_KANG = ("Choa Chu Kang", AreaGroup.PLANNING_AREA, None)
    CLEMENTI = ("Clementi", AreaGroup.PLANNING_AREA, None)
    DOWNTOWN_CORE = ("Downtown Core", AreaGroup.PLANNING_AREA, None)
    GEYLANG = ("Geylang", AreaGroup.PLANNING_AREA, None)
    HOUGANG = ("Hougang", AreaGroup.PLANNING_AREA, None)
    JURONG_EAST = ("Jurong East", AreaGroup.PLANNING_AREA, None)
    JURONG_WEST = ("Jurong West", AreaGroup.PLANNING_AREA, None)
    KALLANG = ("Kallang", AreaGroup.PLANNING_AREA, None)
    MANDAI = ("Mandai", AreaGroup.PLANNING_AREA, None)
    MARINE_PARADE = ("Marine Parade", AreaGroup.PLANNING_AREA, None)
    MUSEUM = ("Museum", AreaGroup.PLANNING_AREA, None)
    NEWTON = ("Newton", AreaGroup.PLANNING_AREA, None)
    NOVENA = ("Novena", AreaGroup.PLANNING_AREA, None)
    ORCHARD = ("Orchard", AreaGroup.PLANNING_AREA, None)
    OUTRAM = ("Outram", AreaGroup.PLANNING_AREA, None)
    PASIR_RIS = ("Pasir Ris", AreaGroup.PLANNING_AREA, None)
    PAYA_LEBAR = ("Paya Lebar", AreaGroup.PLANNING_AREA, None)
    PUNGGOL = ("Punggol", AreaGroup.PLANNING_AREA, None)
    QUEENSTOWN = ("Queenstown", AreaGroup.PLANNING_AREA, None)
    RIVER_VALLEY = ("River Valley", AreaGroup.PLANNING_AREA, None)
    ROCHOR = ("Rochor", AreaGroup.PLANNING_AREA, None)
    SELETAR = ("Seletar", AreaGroup.PLANNING_AREA, None)
    SEMBAWANG = ("Sembawang", AreaGroup.PLANNING_AREA, None)
    SENGKANG = ("Sengkang", AreaGroup.PLANNING_AREA, None)
    SERANGOON = ("Serangoon", AreaGroup.PLANNING_AREA, None)
    SINGAPORE_RIVER = ("Singapore River", AreaGroup.PLANNING_AREA, None)
    TAMPINES = ("Tampines", AreaGroup.PLANNING_AREA, None)
    TANGLIN = ("Tanglin", AreaGroup.PLANNING_AREA, None)
    TOA_PAYOH = ("Toa Payoh", AreaGroup.PLANNING_AREA, None)
    WOODLANDS = ("Woodlands", AreaGroup.PLANNING_AREA, None)
    YISHUN = ("Yishun", AreaGroup.PLANNING_AREA, None)

    @property
    def label(self) -> str:
        return self.value[0]

    @property
    def group(self) -> AreaGroup:
        return self.value[1]

    @property
    def slug(self) -> str:
        return self.label.lower().replace(" ", "-")

    @property
    def query(self) -> str:
        override = self.value[2]
        return override if override else f"{self.label}, Singapore"

    @classmethod
    def by_group(cls) -> dict:
        result: dict = {}
        for m in cls:
            g = m.group
            if g not in result:
                result[g] = []
            result[g].append(m)
        return result

    @classmethod
    def from_slug(cls, slug: str) -> Area:
        for m in cls:
            if m.slug == slug:
                return m
        raise KeyError(f"No Area with slug {slug!r}")


class KeywordGroup(StrEnum):
    FOOD = "Food & drink"
    SHOPS = "Shops"
    CULTURE = "Culture"
    OUTDOORS = "Outdoors"


class Keyword(Enum):
    # (text, group, on_by_default)
    CAFE = ("cafe", KeywordGroup.FOOD, True)
    RESTAURANT = ("restaurant", KeywordGroup.FOOD, True)
    HAWKER_CENTRE = ("hawker centre", KeywordGroup.FOOD, True)
    DESSERT_SHOP = ("dessert shop", KeywordGroup.FOOD, True)
    BAKERY = ("bakery", KeywordGroup.FOOD, True)
    BAR = ("bar", KeywordGroup.FOOD, False)
    SPECIALTY_COFFEE = ("specialty coffee", KeywordGroup.FOOD, False)

    BOOKSHOP = ("bookshop", KeywordGroup.SHOPS, False)
    THRIFT_SHOP = ("thrift shop", KeywordGroup.SHOPS, False)
    RECORD_STORE = ("record store", KeywordGroup.SHOPS, False)
    PLANT_SHOP = ("plant shop", KeywordGroup.SHOPS, False)

    ART_GALLERY = ("art gallery", KeywordGroup.CULTURE, False)
    MUSEUM = ("museum", KeywordGroup.CULTURE, False)
    CRAFT_WORKSHOP = ("craft workshop", KeywordGroup.CULTURE, False)

    PARK = ("park", KeywordGroup.OUTDOORS, False)
    BEACH = ("beach", KeywordGroup.OUTDOORS, False)

    @property
    def text(self) -> str:
        return self.value[0]

    @property
    def group(self) -> KeywordGroup:
        return self.value[1]

    @property
    def default(self) -> bool:
        return self.value[2]

    @property
    def slug(self) -> str:
        return self.text.lower().replace(" ", "-")

    @classmethod
    def by_group(cls) -> dict:
        result: dict = {}
        for m in cls:
            g = m.group
            if g not in result:
                result[g] = []
            result[g].append(m)
        return result

    @classmethod
    def defaults(cls) -> list:
        return [m for m in cls if m.default]

    @classmethod
    def from_slug(cls, slug: str) -> Keyword:
        for m in cls:
            if m.slug == slug:
                return m
        raise KeyError(f"No Keyword with slug {slug!r}")
