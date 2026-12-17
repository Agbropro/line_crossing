from dataclasses import dataclass
from collections import defaultdict

@dataclass(slots=True)
class Vector:
    points:    defaultdict(list[float])
    magnitude: float
    
@dataclass(slots=True)
class Crossing:
    sign:               bool | None
    is_crossed:         bool 
    
@dataclass(slots=True)
class CrossingData:
    track_id:   int
    direction:  str | None
    crossing:   Crossing