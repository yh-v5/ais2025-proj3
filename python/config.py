"""
SNN Configuration - Verilog RTL 호환 간소화 버전
================================================

Author: HW-SW Co-design Project
"""

from dataclasses import dataclass
from typing import Optional
import numpy as np


@dataclass
class SNNConfig:
    """SNN 파라미터 (Verilog RTL과 1:1 매핑)."""
    
    # 네트워크 구조
    n_input: int = 16           # 입력 뉴런 수
    n_output: int = 4           # 출력 뉴런 수
    
    # 비트폭
    strength_bits: int = 3      # 0~7
    vmem_bits: int = 4          # 0~15
    
    # LIF 파라미터
    thresh: int = 4             # 고정 threshold
    t_w: int = 2                # weight bit threshold
    
    # STDP 파라미터
    delta_ltp: int = 1          # LTP 증가량
    
    # 시뮬레이션
    t_steps: int = 8            # 패턴당 time steps
    n_epochs: int = 10          # 10 epoch (변경됨)
    patterns_per_epoch: int = 16  # epoch당 패턴 수 (줄임)
    
    # 재현성
    seed: Optional[int] = 42
    
    @property
    def strength_max(self) -> int:
        return (1 << self.strength_bits) - 1  # 7
    
    @property
    def vmem_max(self) -> int:
        return (1 << self.vmem_bits) - 1  # 15
    
    def set_seed(self) -> None:
        if self.seed is not None:
            np.random.seed(self.seed)


DEFAULT_CONFIG = SNNConfig()
