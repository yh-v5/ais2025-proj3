"""
SNN Core - Verilog RTL 호환 간소화 버전
=======================================

Verilog와 1:1 대응을 위해 최소한의 기능만 구현:
- LIF 뉴런 (leak=0, 고정 threshold)
- WTA (argmax)
- STDP (LTP only)

Author: HW-SW Co-design Project
"""

from typing import Tuple, Optional
import numpy as np

from config import SNNConfig, DEFAULT_CONFIG


class SNNCore:
    """STDP + WTA SNN (Verilog RTL 호환).
    
    Attributes:
        strength: weight strength [n_output, n_input], 3-bit (0~7)
        v_mem: 막전위 [n_output], 4-bit (0~15)
    """
    
    def __init__(self, config: Optional[SNNConfig] = None):
        self.config = config or DEFAULT_CONFIG
        self.config.set_seed()
        self._init_state()
        
        # 통계용
        self.win_count = np.zeros(
            (self.config.n_output, self.config.n_input), 
            dtype=np.int32
        )
    
    def _init_state(self) -> None:
        """상태 초기화 - 약한 대칭 깨기.
        
        각 뉴런이 담당 구간에서 약간 높은 strength를 갖지만,
        다른 뉴런도 학습 기회가 있도록 설정.
        
        초기 상태:
        - 담당 구간: strength = t_w (=2) → 활성
        - 비담당 구간: strength = t_w - 1 (=1) → 비활성
        
        이렇게 하면 처음에는 담당 구간에서만 이기지만,
        STDP로 점진적으로 strength가 증가함.
        """
        n_per = self.config.n_input // self.config.n_output
        
        # 기본: t_w - 1 (비활성)
        self.strength = np.full(
            (self.config.n_output, self.config.n_input),
            self.config.t_w - 1,  # 1
            dtype=np.int32
        )
        
        # 약한 대칭 깨기: 담당 구간에서 t_w (활성)
        for j in range(self.config.n_output):
            start = j * n_per
            end = min(start + n_per, self.config.n_input)
            self.strength[j, start:end] = self.config.t_w  # 2
        
        # 막전위: 0
        self.v_mem = np.zeros(self.config.n_output, dtype=np.int32)
    
    def reset_vmem(self) -> None:
        """막전위 리셋."""
        self.v_mem.fill(0)
    
    def get_weight_bits(self) -> np.ndarray:
        """strength → binary weight (strength >= t_w → 1)."""
        return (self.strength >= self.config.t_w).astype(np.int32)
    
    def step(self, x: int) -> np.ndarray:
        """한 타임스텝 LIF 업데이트.
        
        v_mem[j] = clip(v_mem[j] + w[j][x], 0, vmem_max)
        """
        w_bits = self.get_weight_bits()
        delta = w_bits[:, x]
        
        v_new = self.v_mem + delta
        v_new = np.clip(v_new, 0, self.config.vmem_max)
        
        self.v_mem = v_new.astype(np.int32)
        return self.v_mem
    
    def run_pattern(self, x: int) -> Tuple[np.ndarray, int]:
        """패턴 시뮬레이션: T steps 후 WTA."""
        self.reset_vmem()
        
        for _ in range(self.config.t_steps):
            self.step(x)
        
        winner = self.wta()
        return self.v_mem.copy(), winner
    
    def wta(self) -> int:
        """Winner-Take-All: argmax(v_mem).
        
        동률 시 가장 작은 인덱스 선택.
        """
        return int(np.argmax(self.v_mem))
    
    def update_stdp(self, x: int, winner: int) -> None:
        """STDP 업데이트 (LTP only).
        
        strength[winner][x] = min(strength[winner][x] + 1, 7)
        """
        old = self.strength[winner, x]
        new = min(old + self.config.delta_ltp, self.config.strength_max)
        self.strength[winner, x] = new
    
    def train_step(self, x: int) -> int:
        """학습 스텝: 시뮬레이션 + STDP."""
        _, winner = self.run_pattern(x)
        self.update_stdp(x, winner)
        self.win_count[winner, x] += 1
        return winner
    
    def get_tuning_curves(self, trials: int = 50) -> np.ndarray:
        """튜닝 커브 측정."""
        tuning = np.zeros(
            (self.config.n_output, self.config.n_input), 
            dtype=np.float32
        )
        
        for x in range(self.config.n_input):
            for _ in range(trials):
                _, winner = self.run_pattern(x)
                tuning[winner, x] += 1
        
        return tuning / trials


if __name__ == "__main__":
    print("=" * 50)
    print("SNN Core Test")
    print("=" * 50)
    
    snn = SNNCore()
    
    print(f"\n[초기 상태 - 약한 대칭 깨기]")
    print(f"strength:\n{snn.strength}")
    print(f"\nweight bits (활성 시냅스):\n{snn.get_weight_bits()}")
    print(f"\n뉴런 0은 x=0~3에서만 활성")
    print(f"뉴런 1은 x=4~7에서만 활성 ...")
