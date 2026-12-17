from src.service.line_crossing import LineCrossingService

service = LineCrossingService(
    session_id="simulation",
    config_path="config/config.example.yaml",
    cam_id="cam_A",
    line_id="line_A",
)

observations = [
    (42, [5.0, 5.0]),  # First seen on the line
    (42, [0.0, 5.0]),  # Establish a side
    (42, [-1.0, 5.0]),  # Cross between the endpoints
    (42, [-2.0, 5.0]),  # Stay on the same side
    (42, [1.0, 5.0]),  # Cross back
    (7, [330, 80]),    # A different track, above endpoint A
    (7, [310, 80]),    # Change sides above A
]

history = []
for track_id, point in observations:
    result = service.process(track_id, point)
    print(f"point={point} {result}")
    if result.crossing.is_crossed:
        history.append(result)

print(f"\nRecorded crossings: {len(history)}")