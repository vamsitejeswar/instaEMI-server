# import os
# import logging
# from paddleocr import PaddleOCR

# logger = logging.getLogger("celery_tasks")

# def _build_once():
#     """Build only the models we really need (≈ 6 GB total)."""
#     logger.info("[OCR] Loading PaddleOCR models in parent (pid %s)", os.getpid())
#     engine = PaddleOCR(
#         lang="en",
#         use_angle_cls=True,
#         enable_mkldnn=True,
#         cpu_threads=1,          # keeps memory lower
#         # light-weight models – add your own paths if you have them
#         det_model_dir=None,
#         rec_model_dir=None,
#         cls_model_dir=None,
#     )
#     logger.info("[OCR] PaddleOCR ready")
#     return engine

# OCR_ENGINE = _build_once()   # ← executed once when the module is imported