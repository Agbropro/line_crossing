# HANDOFF.md — Multi-Camera Line Crossing Detection System

## 1. Project Purpose
Real-time computer vision service that detects and tracks objects across multiple camera streams and determines **directional line crossings** (e.g., `IN` / `OUT` or `+` / `-` side transitions) across configurable 2D tripwires.

The system is designed to support **multiple concurrent tracking sessions per camera** (e.g., multiple tripwires drawn on the same camera feed or overlapping time-bounded tracking windows) without duplicating GPU inference work.

---

## 2. System Architecture

### End-to-End Pipeline
```text
+-----------------------------------------------------------------------+
| PROCESS 1: Camera Ingestion (CameraManager)                           |
|  [CAM 1 Stream] ---> (SharedMemory Buffer: CAM 1)                     |
|  [CAM 2 Stream] ---> (SharedMemory Buffer: CAM 2)                     |
|  [CAM 3 Stream] ---> (SharedMemory Buffer: CAM 3) <-- 0 sessions      |
+-----------------------------------------------------------------------+
                                   |
                        (cam_id, frame_id, shm_slot)
                                   v
+-----------------------------------------------------------------------+
| PROCESS 2: Orchestrator & Frame Scheduler                             |
|  * Registry: cam_id -> list[session_id]                               |
|  * Collects at most 1 latest frame per ACTIVE camera                  |
|  * Skips cameras with 0 active sessions (0 GPU cost)                  |
+-----------------------------------------------------------------------+
                                   |
                       Batch of active cams [CAM 1, CAM 2]
                                   v
+-----------------------------------------------------------------------+
| PROCESS 3: Inference & Tracking (ModelWorker)                         |
|  1. Dynamic Micro-Batcher (up to N active cams or ~5ms timeout)       |
|  2. Zero-copy numpy read from SharedMemory                            |
|  3. Single batched GPU forward pass across active cameras             |
|  4. Per-camera tracker (ByteTrack / BoT-SORT) -> persistent track_id  |
+-----------------------------------------------------------------------+
                                   |
                       dict[cam_id, list[TrackedBBox]]
                                   v
+-----------------------------------------------------------------------+
| PROCESS 4: Fan-Out & LineCrossingService                              |
|  CAM 1 BBoxes ----+---> LineCrossingService (sess_01 / Line A)        |
|                   +---> LineCrossingService (sess_02 / Line B)        |
|  CAM 2 BBoxes --------> LineCrossingService (sess_03 / Line C)        |
+-----------------------------------------------------------------------+

Key Architectural Rules
 * Infer Once per cam_id, Fan-Out per session_id: Never send the same camera frame to the model multiple times when multiple sessions exist on that camera. Run detection and object tracking once per camera frame, then broadcast list[TrackedBBox] to all active LineCrossingService instances subscribed to that cam_id.
 * Batch Across Cameras, Not Time: Each batch tick grabs at most 1 latest frame per active camera (len(sessions[cam_id]) > 0) to avoid multi-frame buffering latency.
 * Zero-Copy Frame Sharing: CameraManager writes frames into multiprocessing.shared_memory slots. Only lightweight metadata (cam_id, frame_id, shm_slot) travels over queues.
 * Session State Isolation: Every LineCrossingService instance owns its own session_id, tripwire vector, and per-track_id sign history (_track_signs). Starting or stopping a session has zero side effects on other sessions sharing the same camera.
3. Core Mathematical Model (2D Cross Product + Dot Product)
Half-Plane Sign Check (2D Cross Product)
Given a directed tripwire vector \vec{AB} = [x_1, y_1] and a vector from the line's origin to the object's anchor point (e.g., bounding box bottom-center) \vec{AP} = [x_2, y_2]:
 * Sign (+ / -): Determines which side (half-plane) of the directed line \vec{AB} the object occupies.
 * Directional Crossing: Comparing prev_sign (Frame t-1) with curr_sign (Frame t) for a persistent track_id detects a crossing and its direction (- \to + vs. + \to -).
 * Zero / Collinear Handling (product == 0): When an object sits directly on the line (product == 0), retain prev_sign until the object steps off onto either half-plane. This prevents bounding-box jitter on the boundary from triggering false crossings.
 * Configurable Anchor (anchor: "A" | "B"): Setting anchor: "A" defines the tripwire vector from A -> B; setting anchor: "B" flips the vector to B -> A, inverting which side is + or - purely via YAML configuration.
Finite Segment Bounds Check (Dot Product)
Because the 2D cross product evaluates an infinite line, multi-line cameras require verifying that the object crossed between endpoints A and B (not along the infinite extension):
4. Repository Structure & Conventions
src/
├── domain/
│   └── schemas.py              # @dataclass(slots=True) definitions (Vector, Crossing, etc.)
├── math/
│   └── vector.py               # Pure stateless functions: magnitude, create_vector, dot_product, cross_product
├── logic/
│   └── crossing.py             # norm_sign, object_crossing (zero-hold + sign comparison)
├── services/
│   └── crossing_service.py     # Stateful per-session LineCrossingService
├── workers/                    # [TODO] camera_manager.py, model_worker.py
├── orchestrator/               # [TODO] session_manager.py
└── utils/
    └── yaml_utils.py           # load_yaml helper

Coding Preferences & Constraints
 * Dataclasses: Use @dataclass(slots=True) without __post_init__; construct vectors explicitly via factory helpers like create_vector(start, end).
 * Control Flow: Use standard if / elif / else statements (avoid Python match / case syntax).
 * Import Path Guard: Do not add src/ directly to PYTHONPATH, as src/math/ will shadow Python's standard library math module. Always import via from src.math.vector import ....
Expected config.yaml Format
lines:
  cam_A:
    line_A:
      A: [320.0, 100.0]
      B: [320.0, 380.0]
      anchor: "A"  # "A" -> vector A->B | "B" -> vector B->A

5. Current Status & Next Steps
Completed
 * [x] Vector and Crossing dataclasses in src/domain/schemas.py.
 * [x] magnitude(), create_vector(start, end), dot_product(), and cross_product() (2D & 3D) in src/math/vector.py.
 * [x] norm_sign() and object_crossing() with collinear 0-sign hold in src/logic/crossing.py.
 * [x] LineCrossingService.__init__() and _make_line() with anchor ("A" / "B") orientation handling.
Next Tasks (In Order)
 * Finish LineCrossingService.process(track_id, bbox_point):
   * Build ap_vec = create_vector(self.origin_point, bbox_point).
   * Run object_crossing(self.line_vec, ap_vec, prev_sign).
   * Apply finite segment bounds check (0.0 <= dot_product(self.line_vec, ap_vec) <= self.line_vec.magnitude ** 2).
   * Persist self._track_signs[track_id] = result.sign and implement cleanup_stale_tracks(active_track_ids).
 * Add IPC & Tracking Schemas (src/domain/schemas.py):
   * Define TrackedBBox (track_id, xyxy, cls_id, conf, plus bottom-center helper) and FramePacket (cam_id, frame_id, shm_name, shape).
 * Implement CameraManager (src/workers/camera_manager.py):
   * Spawn camera capture workers writing latest frames into multiprocessing.shared_memory buffers.
 * Implement ModelWorker (src/workers/model_worker.py):
   * Implement micro-batch collection across active cameras, zero-copy SharedMemory reads, batched inference, and per-camera tracker state (dict[cam_id, Tracker]).
 * Implement SessionManager (src/orchestrator/session_manager.py):
   * Manage session creation/teardown (cam_id + line_id \to session_id) and fan out TrackedBBox results to subscribed LineCrossingService instances.