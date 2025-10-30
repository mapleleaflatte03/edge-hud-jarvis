"""JSON-based logging with rotation."""
import json
import logging
import logging.handlers
from pathlib import Path
from datetime import datetime
from typing import Optional


class JSONFormatter(logging.Formatter):
    """Format log records as JSON Lines."""
    
    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
        
        # Add extra fields
        if hasattr(record, 'fps'):
            log_data['fps'] = record.fps
        if hasattr(record, 'latency_ms'):
            log_data['latency_ms'] = record.latency_ms
        if hasattr(record, 'cpu_percent'):
            log_data['cpu_percent'] = record.cpu_percent
        if hasattr(record, 'gpu_percent'):
            log_data['gpu_percent'] = record.gpu_percent
            
        return json.dumps(log_data, ensure_ascii=False)


_logger_initialized = False
_logger_instance: Optional[logging.Logger] = None


def setup_logger(
    name: str = "edge-hud-jarvis",
    log_dir: str = "logs",
    max_bytes: int = 10 * 1024 * 1024,  # 10 MB
    level: str = "INFO"
) -> logging.Logger:
    """Setup logger with JSON formatting and rotation."""
    global _logger_initialized, _logger_instance
    
    if _logger_initialized and _logger_instance:
        return _logger_instance
    
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level.upper()))
    logger.handlers.clear()
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)
    
    # File handler with rotation
    log_path = Path(log_dir)
    log_path.mkdir(exist_ok=True)
    
    file_handler = logging.handlers.RotatingFileHandler(
        log_path / "app.jsonl",
        maxBytes=max_bytes,
        backupCount=5,
        encoding='utf-8'
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(JSONFormatter())
    logger.addHandler(file_handler)
    
    _logger_initialized = True
    _logger_instance = logger
    
    return logger


def get_logger(name: Optional[str] = None) -> logging.Logger:
    """Get logger instance."""
    if name:
        return logging.getLogger(name)
    return logging.getLogger("edge-hud-jarvis")
