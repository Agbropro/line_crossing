from json import load

from src.domain.schemas import Vector,Crossing
from src.math.vector import create_vector
from src.logic.crossing import object_crossing
from src.utils.yaml_utils import load_yaml
class LineCrossingService:
    
    def __init__(self,session_id:str, config_path: str, line_id: str):
        self.session_id = session_id
        self.config = load_yaml(config_path)
        self.line_id = line_id
        self.origin_point, self.line_vector = self._make_line()
        
    def _make_line(self)-> tuple[Vector.points, Vector]:
        line_config  = self.config["line"][self.line_id]
        anchor_point = (line_config.get("anchor") or "").strip().upper()
        
        
        if not anchor_point:
            raise ValueError(f"Missing anchor point")
        
        point_A = [float(x) for x in line_config["A"]]
        point_B = [float(x) for x in line_config["B"]]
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
    
    def process(self, v1: Vector, v2: Vector):
        ...