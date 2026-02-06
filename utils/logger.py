import logging
import os
from datetime import datetime

def setup_logger(name, log_file=None, level=logging.INFO):
    if log_file is None:
        os.makedirs('logs', exist_ok=True)
        log_file = f'logs/{name}_{datetime.now().strftime("%Y%m%d")}.log'
    
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    handler = logging.FileHandler(log_file)
    handler.setFormatter(formatter)
    
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    
    logger = logging.getLogger(name)
    logger.setLevel(level)
    logger.addHandler(handler)
    logger.addHandler(console_handler)
    
    return logger