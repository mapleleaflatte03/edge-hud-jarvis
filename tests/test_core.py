"""Test core modules."""
import pytest
from pathlib import Path


def test_config_import():
    """Test config module import."""
    from src.core.config import load_config, Config
    assert Config is not None


def test_config_load():
    """Test loading config."""
    from src.core.config import load_config
    
    config = load_config("config.example.yaml")
    
    assert config is not None
    assert config.camera.width > 0
    assert config.camera.height > 0
    assert config.yolo.conf_threshold > 0


def test_logger_import():
    """Test logger import."""
    from src.core.logger import setup_logger
    assert setup_logger is not None


def test_metrics_collector():
    """Test metrics collector."""
    from src.core.metrics import MetricsCollector
    
    metrics = MetricsCollector()
    
    # Record some frames
    for i in range(10):
        metrics.record_frame(latency_ms=10.0 + i)
    
    summary = metrics.get_summary()
    
    assert summary['frame_count'] == 10
    assert summary['fps'] > 0
    assert summary['latency']['mean'] > 0
