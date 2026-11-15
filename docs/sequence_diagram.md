```mermaid
sequenceDiagram
    autonumber
    participant Cam as CameraManager (SHM)
    participant Orch as Orchestrator / Router
    participant GPU as ModelWorker (Batch + Tracker)
    participant S1 as LineCrossingService (sess_01)
    participant S2 as LineCrossingService (sess_02)

    Note over Cam: Continuously writes latest frames to Shared Memory

    Orch->>Orch: Check active sessions (CAM 1 has 2 sessions, CAM 3 has 0)
    Orch->>GPU: Push (cam_1, frame_id, shm_slot) to Batch Queue
    Note over Orch: CAM 3 skipped (saves 100% GPU compute)

    GPU->>Cam: Read zero-copy frame from SHM slot
    GPU->>GPU: Run batched YOLO inference (1x for CAM 1)
    GPU->>GPU: Update CAM 1 Tracker -> assign track_ids
    GPU-->>Orch: Return list[TrackedBBox] for cam_1

    par Fan-out to all sessions subscribed to CAM 1
        Orch->>S1: process(track_id, anchor_point)
        S1->>S1: cross_product(Line_A, AP) + segment bounds check
        S1-->>Orch: Crossing(sign, is_crossed)
    and
        Orch->>S2: process(track_id, anchor_point)
        S2->>S2: cross_product(Line_B, AP) + segment bounds check
        S2-->>Orch: Crossing(sign, is_crossed)
    end
```