from json import load

from src.domain.schemas import Vector,Crossing
from src.math.vector import create_vector, cross_product, dot_product
from src.logic.crossing import object_crossing
from src.utils.yaml_utils import load_yaml

class LineCrossingService:
    
    def __init__(self,session_id:str, config_path: str, line_id: str):
        self.session_id = session_id
        self.config = load_yaml(config_path)
        self.line_id = line_id
        self.origin_point, self.line_vector = self._make_line()
        
        self._track_signs: dict[str, bool | None] = {}
        self._track_points: dict[str, list[float]] = {}
        
    def _make_line(self)-> tuple[Vector.points, Vector]:
        line_config  = self.config["line"][self.line_id]
        anchor_point = (line_config.get("anchor") or "").strip().upper()
        
        point_A = [float(x) for x in line_config["A"]]
        point_B = [float(x) for x in line_config["B"]]
        
        if len(point_A) != 2 or len(point_B) != 2:
            raise ValueError("Line endpoints must contain two coordinates.")

        if point_A == point_B:
            raise ValueError("Line endpoints must be different.")
        
        if anchor_point == "A":
            # A substracted by B
            origin = point_A
            line_vector = create_vector(point_A,point_B)
        elif anchor_point == "B":
            origin = point_B
            line_vector = create_vector(point_B,point_A)
        else:
            raise ValueError(f"Invalid anchor '{anchor_point}'. Must be 'A' or 'B'.")
        return origin, line_vector
    
    def process(self, track_id: int, bbox_anchor: list[float])-> Crossing:
        if len(bbox_anchor) != 2:
            raise ValueError("The object anchor must contain two coordinates")
        crossing_vector = create_vector(self.line_vector, bbox_anchor)
        crossing_score = cross_product(self.line_vector,crossing_vector)
        previous_sign = self._track_signs.get(track_id)
        
        # if bbox anchor is on the line
        if crossing_score == 0:
            return Crossing(sign=previous_sign, is_crossed=False)
        
        previous_point = self._track_points.get(track_id)
        result = object_crossing(self.line_vector,crossing_vector,previous_sign)
        
        if not result.is_crossed:
            return result
        
        if previous_point is None:
            return Crossing(sign=result, is_crossed = False)
        previous_crossing = create_vector(self.origin_point, previous_point)
        previous_score = cross_product(self.line_vector, previous_crossing)
        
        
        ...