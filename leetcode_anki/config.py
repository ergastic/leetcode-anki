
from dataclasses import dataclass
from typing import Dict, List, Optional
import yaml

@dataclass
class Config:
    default_filters: Dict[str, any]
    custom_fields: List[str]
    rate_limit_delay: float
    card_template: str
    
    @classmethod
    def from_file(cls, path: str) -> 'Config':
        with open(path) as f:
            data = yaml.safe_load(f)
        return cls(**data)
