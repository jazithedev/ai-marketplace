from dataclasses import dataclass


@dataclass
class Parcel:
    weight_grams: int
    country: str


def label(parcel: Parcel) -> str:
    return f"{parcel.country} {parcel.weight_grams} g"
