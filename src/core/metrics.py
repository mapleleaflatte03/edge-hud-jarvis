"""Metrics collection for FPS, latency, CPU/GPU usage."""
import time
import numpy as np
import psutil
from typing import List, Dict, Any, Optional
from collections import deque


class MetricsCollector:
    """Collect and compute metrics (FPS, p50, p95, CPU/GPU%)."""
    
    def __init__(self, window_size: int = 100):
        self.window_size = window_size
        self.frame_times: deque = deque(maxlen=window_size)
        self.latencies: deque = deque(maxlen=window_size)
        self.cpu_usage: deque = deque(maxlen=window_size)
        self.gpu_usage: deque = deque(maxlen=window_size)
        
        self.last_time = time.perf_counter()
        self.frame_count = 0
        
    def record_frame(self, latency_ms: Optional[float] = None):
        """Record a frame and its latency."""
        current_time = time.perf_counter()
        frame_time = current_time - self.last_time
        self.frame_times.append(frame_time)
        self.last_time = current_time
        self.frame_count += 1
        
        if latency_ms is not None:
            self.latencies.append(latency_ms)
            
    def record_cpu_usage(self, percent: float):
        """Record CPU usage."""
        self.cpu_usage.append(percent)
        
    def record_gpu_usage(self, percent: float):
        """Record GPU usage (if available)."""
        self.gpu_usage.append(percent)
        
    def get_fps(self) -> float:
        """Calculate FPS from recent frames."""
        if len(self.frame_times) == 0:
            return 0.0
        avg_frame_time = np.mean(self.frame_times)
        if avg_frame_time > 0:
            return 1.0 / avg_frame_time
        return 0.0
    
    def get_latency_stats(self) -> Dict[str, float]:
        """Get latency statistics (mean, p50, p95)."""
        if len(self.latencies) == 0:
            return {"mean": 0.0, "p50": 0.0, "p95": 0.0, "min": 0.0, "max": 0.0}
        
        latencies_array = np.array(self.latencies)
        return {
            "mean": float(np.mean(latencies_array)),
            "p50": float(np.percentile(latencies_array, 50)),
            "p95": float(np.percentile(latencies_array, 95)),
            "min": float(np.min(latencies_array)),
            "max": float(np.max(latencies_array)),
        }
    
    def get_cpu_stats(self) -> Dict[str, float]:
        """Get CPU usage statistics."""
        if len(self.cpu_usage) == 0:
            # Fallback to current CPU usage
            current = psutil.cpu_percent(interval=0.1)
            return {"mean": current, "current": current}
        
        cpu_array = np.array(self.cpu_usage)
        return {
            "mean": float(np.mean(cpu_array)),
            "current": float(cpu_array[-1]) if len(cpu_array) > 0 else 0.0,
        }
    
    def get_gpu_stats(self) -> Dict[str, float]:
        """Get GPU usage statistics (placeholder for DirectML)."""
        if len(self.gpu_usage) == 0:
            return {"mean": 0.0, "current": 0.0}
        
        gpu_array = np.array(self.gpu_usage)
        return {
            "mean": float(np.mean(gpu_array)),
            "current": float(gpu_array[-1]) if len(gpu_array) > 0 else 0.0,
        }
    
    def get_avg_latency(self) -> float:
        """Get average latency."""
        if len(self.latencies) == 0:
            return 0.0
        return float(np.mean(self.latencies))
    
    def get_percentile_latency(self, percentile: int) -> float:
        """Get percentile latency."""
        if len(self.latencies) == 0:
            return 0.0
        return float(np.percentile(self.latencies, percentile))
    
    def get_summary(self) -> Dict[str, Any]:
        """Get all metrics summary."""
        return {
            "fps": self.get_fps(),
            "frame_count": self.frame_count,
            "latency": self.get_latency_stats(),
            "cpu": self.get_cpu_stats(),
            "gpu": self.get_gpu_stats(),
        }
    
    def reset(self):
        """Reset all metrics."""
        self.frame_times.clear()
        self.latencies.clear()
        self.cpu_usage.clear()
        self.gpu_usage.clear()
        self.last_time = time.perf_counter()
        self.frame_count = 0
