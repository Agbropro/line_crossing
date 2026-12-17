from src.domain.schemas import Crossing
from src.math.vector import magnitude,cross_product

def check_crossing(crossing_score: float, prev_sign: bool)-> Crossing:
    # if object is at the line boundary
    if crossing_score == 0: 
        return Crossing(sign = prev_sign, is_crossed=False)

    current_sign = crossing_score > 0
    
    return Crossing(
        sign=current_sign,
        is_crossed= prev_sign is not None and prev_sign != current_sign,
    )

