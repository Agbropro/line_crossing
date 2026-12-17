from src.domain.schemas import Vector
import math

def create_vector(start: list[float], end: list[float]) -> Vector:
    """Create vector pointing from start -> end."""
    points = [end[0] - start[0], end[1] - start[1]]
    return Vector(points=points, magnitude=magnitude(points))

def magnitude(vector: Vector | list[float])-> float:
    """Calculates the Euclidean magnitude (length) of a vector or coordinate list."""
    coords = vector.points if isinstance(vector,Vector) else vector
    magnitude = math.sqrt(sum(x * x for x in coords))
    return magnitude

def dot_product(a: Vector, b: Vector)-> float:
    """Dot product between two vectors"""
    if len(a.points) != len(b.points):
        print("[ERROR] Vector must be the same dimension")
    return sum(x * y for x,y in zip(a.points, b.points))
    
def cross_product(a: Vector, b: Vector)-> float | Vector:
    """Cross product between two vectors : float for 2D (sign), vector for 3D"""
    # Cross product result the perpendicular vector between two vectors
    # in 2D it is the sign which points the perpendicular vector
    p1,p2 = a.points, b.points
    if len(p1) == len(p2) == 2:
        x1,y1 = p1
        x2,y2 = p2
        product =  (x1 * y2) - (y1 * x2)
    elif len(p1) == len(p2) == 3:
        x1, y1, z1 = p1
        x2, y2, z2 = p2
        pts = [(y1 * z2) - (z1 * y2), (z1 * x2) - (x1 * z2), (x1 * y2) - (y1 * x2)]
        product = Vector(points=pts, magnitude=math.hypot(*pts))
    else:
        print("[ERRROR] Vectors must both be 2D or both be 3D.")
    return product

def unpack_coords(coords:list[float])->tuple[float,float]:
    x = coords[0]
    y = coords[1]
    
    return x,y