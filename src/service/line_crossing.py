from json import load

from src.domain.schemas import Vector,Crossing, CrossingData
from src.math.vector import create_vector, cross_product, dot_product, unpack_coords
from src.logic.crossing import check_crossing
from src.utils.yaml_utils import load_yaml

class LineCrossingService:
    
    def __init__(self,session_id:str, config_path: str, cam_id: str, line_id: str):
        self.session_id = session_id
        self.config = load_yaml(config_path)
        self.cam_id = cam_id
        self.line_id = line_id

        self.tripwire_anchor, self.tripwire_vector = self._make_line()
        
        self._track_signs: dict[str, bool | None] = {}
        self._track_points: dict[str, list[float]] = {}
        
    def _make_line(self)-> tuple[Vector.points, Vector]:
        line_config  = self.config["lines"][self.cam_id][self.line_id]
        anchor_point = (line_config.get("anchor") or "").strip().upper()
        
        point_A = [float(x) for x in line_config["A"]]
        point_B = [float(x) for x in line_config["B"]]
        
        if len(point_A) != 2 or len(point_B) != 2:
            raise ValueError("Line endpoints must contain two coordinates.")

        if point_A == point_B:
            raise ValueError("Line endpoints must be different.")
        
        if anchor_point == "A":
            # A substracted by B
            anchor = point_A
            tripwire = create_vector(point_A,point_B)
        elif anchor_point == "B":
            anchor = point_B
            tripwire = create_vector(point_B,point_A)
        else:
            raise ValueError(f"Invalid anchor '{anchor_point}'. Must be 'A' or 'B'.")
        return anchor, tripwire
    
    def _no_crossing(self,track_id: int, sign: bool | None)->CrossingData:
        return CrossingData(
            track_id = track_id,
            direction = None,
            crossing = Crossing(
                sign = sign,
                is_crossed= False,
            )
        )
    def process(self, track_id: int, object_anchor: list[float])-> Crossing:
        if len(object_anchor) != 2:
            raise ValueError("The object anchor must contain two coordinates")
        
        prev_sign = self._track_signs.get(track_id)
        prev_point = self._track_points.get(track_id)
                
        current_vector = create_vector(self.tripwire_anchor, object_anchor)
        current_score = cross_product(self.tripwire_vector,current_vector)
        # Cross Product Relates to the position of the detected object
        # - Positive: the object is on one side.
        # - Negative: it is on the other side.
        # - Zero: it is directly on the line.
        
        cross_side= check_crossing(current_score,prev_sign)
        current_sign = cross_side.sign
        
        # if bbox anchor is on the line
        if current_score == 0:
            return self._no_crossing(track_id=track_id,sign = current_sign)
        
        # Save the current state for the next call. The local variables
        # previous_sign and previous_point still hold the earlier values.
        self._track_signs[track_id] = current_sign
        self._track_points[track_id] = object_anchor
        

        #no crossing, same side
        if not cross_side.is_crossed or prev_point is None:
            return self._no_crossing(track_id=track_id,sign = current_sign)

        # unwrap coords
        prev_x, prev_y = unpack_coords(prev_point)
        object_x,object_y = unpack_coords(object_anchor)
        
        # changed side
        prev_vector = create_vector(self.tripwire_anchor, prev_point)
        prev_score = cross_product(self.tripwire_vector, prev_vector)
        
        
        # How much the previous has moved from the previous position
        crossing_frac = prev_score / (prev_score - current_score)
    
        intersection_point = [
                prev_x + crossing_frac * (object_x - prev_x), 
                prev_y + crossing_frac * (object_y - prev_y)
        ]
        
        #check if the intersection is between the tripwire lines
        intersection_vector = create_vector(self.tripwire_anchor, intersection_point)
        # Object projection along the tripwire line
        object_projection = dot_product(self.tripwire_vector, intersection_vector)
        # Length of tripwire line scaled by itself to compare to the object projection
        
        # The dot product of the tripwire with itself gives its length squared.
        # Compare the projection against this value because both use the same scale.
        # Alternatively, divide the projection by the tripwire's magnitude and
        # compare the resulting distance against the tripwire's magnitude.
        tripwire_length = dot_product(self.tripwire_vector, self.tripwire_vector)
        
        if not 0.0 <= object_projection <= tripwire_length:
            return self._no_crossing(track_id=track_id,sign = current_sign)
        direction = (
            "negative_to_positive" if current_sign else "positive_to_negative"
        )
        
        return CrossingData(
            track_id=track_id,
            direction=direction,
            crossing= Crossing(sign=current_sign, is_crossed=True),
        )
