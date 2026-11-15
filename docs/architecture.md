# Multi-Camera Line Crossing Architecture

## 1. System Data Flow

+-----------------------------------------------------------------------+
| PROCESS 1: Camera Ingestion (CameraManager)                           |
|                                                                       |
|  [CAM 1 Stream] ---> (SHM Buffer: CAM 1)                              |
|  [CAM 2 Stream] ---> (SHM Buffer: CAM 2)                              |
|  [CAM 3 Stream] ---> (SHM Buffer: CAM 3)  <-- 0 active sessions       |
+-----------------------------------------------------------------------+
                                   |
                        (cam_id, frame_id, shm_slot)
                                   v
+-----------------------------------------------------------------------+
| PROCESS 2: Orchestrator & Frame Scheduler                             |
|                                                                       |
|  Session Registry:                                                    |
|   * CAM 1 -> [sess_01, sess_02]  (Active: include 1 frame)            |
|   * CAM 2 -> [sess_03]           (Active: include 1 frame)            |
|   * CAM 3 -> []                  (Idle: skipped, 0 GPU cost)          |
|                                                                       |
|  Bounded Batch Queue (max_size = N * 2)                               |
+-----------------------------------------------------------------------+
                                   |
                         Batch of active cams [CAM 1, CAM 2]
                                   v
+-----------------------------------------------------------------------+
| PROCESS 3: Inference & Tracking (ModelWorker)                         |
|                                                                       |
|  1. Dynamic Micro-Batcher (grabs up to N cams or 5ms timeout)         |
|  2. Zero-Copy Read from Shared Memory (numpy view)                    |
|  3. Batched GPU Detector (1 forward pass for all active cams)         |
|  4. Per-Camera Tracker (ByteTrack / BoT-SORT -> assigns track_id)     |
+-----------------------------------------------------------------------+
                                   |
                       dict[cam_id, list[TrackedBBox]]
                                   v
+-----------------------------------------------------------------------+
| PROCESS 4: Fan-Out & LineCrossingService                              |
|                                                                       |
|  CAM 1 BBoxes ----+---> [LineCrossingService: sess_01 (Line A)]       |
|                   |      * Own line_vec (AB) & _track_signs[track_id] |
|                   |      * cross_product + dot_product bounds check   |
|                   |                                                   |
|                   +---> [LineCrossingService: sess_02 (Line B)]       |
|                          * Own line_vec (AB) & _track_signs[track_id] |
|                          * cross_product + dot_product bounds check   |
|                                                                       |
|  CAM 2 BBoxes --------> [LineCrossingService: sess_03 (Line C)]       |
+-----------------------------------------------------------------------+