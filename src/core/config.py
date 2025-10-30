"""Configuration management using YAML and Pydantic."""
import yaml
from pathlib import Path
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class CameraConfig(BaseModel):
    index: int = 0
    width: int = 1280
    height: int = 720
    fps: int = 30
    backend: str = "DSHOW"


class YOLOConfig(BaseModel):
    model_path: str = "models/yolo11n_fp16.onnx"
    conf_threshold: float = 0.25
    iou_threshold: float = 0.5
    classes_keep: List[str] = Field(default_factory=lambda: ["person", "car"])


class TrackerConfig(BaseModel):
    track_thresh: float = 0.5
    match_thresh: float = 0.8
    track_buffer: int = 30
    frame_rate: int = 30


class DepthConfig(BaseModel):
    model_path: str = "models/depth_anything_v2_small.onnx"
    enabled: bool = True
    colormap: str = "inferno"
    blend_alpha: float = 0.4


class ROIRegion(BaseModel):
    name: str
    polygon: List[List[int]]


class ROIConfig(BaseModel):
    enabled: bool = True
    regions: List[ROIRegion] = Field(default_factory=list)


class HUDConfig(BaseModel):
    enabled: bool = True
    transparent: bool = True
    click_through: bool = True
    opacity: float = 0.7
    fps_display: bool = True
    metrics_display: bool = True
    toggle_key: str = "F8"


class LoggingConfig(BaseModel):
    level: str = "INFO"
    format: str = "json"
    max_size_mb: int = 10
    log_dir: str = "logs"


class BenchmarkConfig(BaseModel):
    warmup_frames: int = 50
    test_frames: int = 200
    output_path: str = "evidence/bench.json"


class EvidenceConfig(BaseModel):
    output_dir: str = "evidence"
    num_sample_images: int = 5


class VoiceCommand(BaseModel):
    trigger: str
    action: str


class VoiceConfig(BaseModel):
    enabled: bool = False
    model: str = "small-int8"
    language: str = "vi"
    commands: List[VoiceCommand] = Field(default_factory=list)


class Config(BaseModel):
    camera: CameraConfig = Field(default_factory=CameraConfig)
    yolo: YOLOConfig = Field(default_factory=YOLOConfig)
    tracker: TrackerConfig = Field(default_factory=TrackerConfig)
    depth: DepthConfig = Field(default_factory=DepthConfig)
    roi: ROIConfig = Field(default_factory=ROIConfig)
    hud: HUDConfig = Field(default_factory=HUDConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    benchmark: BenchmarkConfig = Field(default_factory=BenchmarkConfig)
    evidence: EvidenceConfig = Field(default_factory=EvidenceConfig)
    voice: VoiceConfig = Field(default_factory=VoiceConfig)


def load_config(config_path: str = "config.example.yaml") -> Config:
    """Load configuration from YAML file."""
    config_file = Path(config_path)
    
    if not config_file.exists():
        print(f"Config file {config_path} not found, using defaults")
        return Config()
    
    with open(config_file, 'r', encoding='utf-8') as f:
        config_dict = yaml.safe_load(f)
    
    return Config(**config_dict)
