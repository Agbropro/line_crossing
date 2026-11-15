from src.domain.schemas import Vector, Crossing
from src.math.vector import magnitude,cross_product


def norm_sign(score: float)-> bool | None:
    if not isinstance(score,float):
        print("[ERROR] score must be float")
        return None
    return score >= 0

def object_crossing(a: Vector, b: Vector, prev_sign: bool)-> Crossing:
    product = cross_product(a,b)
    # if object is at the line boundary
    if product == 0 and prev_sign is not None: 
        sign = prev_sign
    else: 
        sign = norm_sign(product)
        
    is_crossed = (
        prev_sign is not None
        and sign is not None
        and prev_sign != sign
    )
    return Crossing(
        sign=sign,
        is_crossed = is_crossed
    )


