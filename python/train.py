"""
SNN Training Script - Verilog 검증용
=====================================

매 epoch마다 상태를 .hex 파일로 저장하여
Verilog testbench와 비교 가능하게 함.

실행:
    cd /root/workspace/90_2025_2_ais/proj3/python
    python train.py

Author: HW-SW Co-design Project
"""

import os
import sys
import json
from pathlib import Path
from datetime import datetime

import numpy as np

from config import SNNConfig
from snn_core import SNNCore


# 프로젝트 루트 경로 (python/ 의 상위)
PROJ_ROOT = Path(__file__).parent.parent.resolve()
OUTPUT_DIR = PROJ_ROOT / "outputs" / "training_log"


def save_strength_hex(strength: np.ndarray, filepath: str) -> None:
    """Strength 매트릭스를 hex 파일로 저장."""
    with open(filepath, 'w') as f:
        for j in range(strength.shape[0]):
            for i in range(strength.shape[1]):
                f.write(f"{strength[j, i]:01X}\n")


def save_input_sequence_hex(inputs: list, filepath: str) -> None:
    """입력 시퀀스를 hex 파일로 저장."""
    with open(filepath, 'w') as f:
        for x in inputs:
            f.write(f"{x:01X}\n")


def save_winner_sequence_hex(winners: list, filepath: str) -> None:
    """Winner 시퀀스를 hex 파일로 저장."""
    with open(filepath, 'w') as f:
        for w in winners:
            f.write(f"{w:01X}\n")


def train_with_logging(config: SNNConfig, output_dir: Path) -> dict:
    """학습 수행 + 매 epoch 상태 저장."""
    output_dir.mkdir(parents=True, exist_ok=True)
    hex_dir = output_dir / "hex"
    hex_dir.mkdir(exist_ok=True)
    
    # SNN 초기화
    snn = SNNCore(config)
    
    # 초기 상태 저장
    save_strength_hex(snn.strength, hex_dir / "strength_epoch00.hex")
    
    # 전체 입력/winner 기록
    all_inputs = []
    all_winners = []
    epoch_snapshots = []
    
    # 초기 스냅샷
    epoch_snapshots.append({
        'epoch': 0,
        'strength': snn.strength.copy(),
    })
    
    print("=" * 60)
    print("SNN Training with Per-Epoch Logging")
    print("=" * 60)
    print(f"  Epochs: {config.n_epochs}")
    print(f"  Patterns/Epoch: {config.patterns_per_epoch}")
    print(f"  Total Patterns: {config.n_epochs * config.patterns_per_epoch}")
    print(f"  Output: {output_dir}")
    print("=" * 60)
    
    print(f"\n[초기 strength]\n{snn.strength}\n")
    
    for epoch in range(config.n_epochs):
        epoch_inputs = []
        epoch_winners = []
        
        for _ in range(config.patterns_per_epoch):
            x = np.random.randint(0, config.n_input)
            winner = snn.train_step(x)
            
            epoch_inputs.append(x)
            epoch_winners.append(winner)
            all_inputs.append(x)
            all_winners.append(winner)
        
        # Epoch 완료 후 상태 저장
        epoch_num = epoch + 1
        save_strength_hex(
            snn.strength, 
            hex_dir / f"strength_epoch{epoch_num:02d}.hex"
        )
        
        epoch_snapshots.append({
            'epoch': epoch_num,
            'strength': snn.strength.copy(),
        })
        
        # 진행 상황 출력
        win_counts = [sum(1 for w in epoch_winners if w == j) 
                      for j in range(config.n_output)]
        print(f"Epoch {epoch_num:2d}: wins={win_counts}")
    
    # 전체 입력/winner 시퀀스 저장
    save_input_sequence_hex(all_inputs, hex_dir / "input_sequence.hex")
    save_winner_sequence_hex(all_winners, hex_dir / "winner_sequence.hex")
    
    # 결과 저장
    np.savez(
        output_dir / "results.npz",
        strength=snn.strength,
        all_inputs=np.array(all_inputs),
        all_winners=np.array(all_winners),
    )
    
    # Config 저장
    with open(output_dir / "config.json", 'w') as f:
        json.dump({
            'n_input': config.n_input,
            'n_output': config.n_output,
            't_w': config.t_w,
            't_steps': config.t_steps,
            'n_epochs': config.n_epochs,
            'patterns_per_epoch': config.patterns_per_epoch,
            'seed': config.seed,
        }, f, indent=2)
    
    print("\n" + "=" * 60)
    print("Training Complete!")
    print("=" * 60)
    print(f"\n[최종 strength]\n{snn.strength}")
    
    # 뉴런별 담당 구간 분석
    print(f"\n[뉴런별 담당 구간]")
    for j in range(config.n_output):
        high = np.where(snn.strength[j, :] >= 5)[0]
        if len(high) > 0:
            print(f"  뉴런 {j}: x ∈ [{high[0]}, {high[-1]}]")
        else:
            active = np.where(snn.strength[j, :] >= config.t_w)[0]
            if len(active) > 0:
                print(f"  뉴런 {j}: x ∈ [{active[0]}, {active[-1]}] (약함)")
            else:
                print(f"  뉴런 {j}: 학습 안됨")
    
    print(f"\n[저장된 파일] {output_dir}")
    print(f"  hex/strength_epoch00.hex ~ epoch{config.n_epochs:02d}.hex")
    print(f"  hex/input_sequence.hex ({len(all_inputs)} patterns)")
    print(f"  hex/winner_sequence.hex (ground truth)")
    
    return {
        'snn': snn,
        'snapshots': epoch_snapshots,
        'all_inputs': all_inputs,
        'all_winners': all_winners,
    }


def main():
    config = SNNConfig(
        n_epochs=10,
        patterns_per_epoch=16,
        seed=42,
    )
    
    results = train_with_logging(config, OUTPUT_DIR)
    
    # 시각화
    try:
        from visualize import create_strength_gif, create_summary_figure
        
        print("\n시각화 생성 중...")
        create_strength_gif(
            results['snapshots'],
            output_path=str(OUTPUT_DIR / "strength_evolution.gif"),
            fps=2,
        )
        create_summary_figure(
            results['snapshots'],
            output_path=str(OUTPUT_DIR / "strength_summary.png"),
        )
    except Exception as e:
        print(f"시각화 스킵: {e}")


if __name__ == "__main__":
    main()
