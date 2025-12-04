"""
SNN Visualization - Strength 변화 GIF 생성
==========================================

Author: HW-SW Co-design Project
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from matplotlib.colors import LinearSegmentedColormap
from pathlib import Path

# 사이버펑크 컬러맵
COLORS = ['#0a0a1a', '#1a1a4e', '#3d3d9e', '#e94560', '#ff6b6b', '#ffd93d']
CYBER_CMAP = LinearSegmentedColormap.from_list('cyber', COLORS)


def create_strength_gif(
    snapshots: list,
    output_path: str = "strength_evolution.gif",
    fps: int = 2,
    figsize: tuple = (10, 4),
) -> None:
    """Strength 변화 GIF 생성."""
    print(f"GIF 생성 중... ({len(snapshots)} frames)")
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=figsize)
    fig.patch.set_facecolor('#1a1a2e')
    
    def update(frame_idx):
        ax1.clear()
        ax2.clear()
        
        snapshot = snapshots[frame_idx]
        strength = snapshot['strength']
        epoch = snapshot['epoch']
        
        n_output, n_input = strength.shape
        
        # 1. Strength Heatmap
        ax1.set_facecolor('#16213e')
        im = ax1.imshow(strength, cmap=CYBER_CMAP, aspect='auto',
                       vmin=0, vmax=7, interpolation='nearest')
        ax1.set_xlabel('Input Index (x)', color='white', fontsize=11)
        ax1.set_ylabel('Neuron', color='white', fontsize=11)
        ax1.set_title(f'Strength Matrix - Epoch {epoch}', 
                     color='#e94560', fontsize=14, fontweight='bold')
        ax1.set_xticks(range(0, n_input, 2))
        ax1.set_yticks(range(n_output))
        ax1.tick_params(colors='white')
        
        for j in range(n_output):
            for i in range(n_input):
                val = strength[j, i]
                color = 'white' if val < 4 else 'black'
                ax1.text(i, j, str(val), ha='center', va='center',
                        color=color, fontsize=8, fontweight='bold')
        
        # 2. 뉴런별 Strength 프로파일
        ax2.set_facecolor('#16213e')
        colors = ['#ff6b6b', '#4ecdc4', '#45b7d1', '#96ceb4']
        x_vals = np.arange(n_input)
        
        for j in range(n_output):
            ax2.plot(x_vals, strength[j, :], 
                    color=colors[j % len(colors)],
                    linewidth=2.5, marker='o', markersize=5,
                    label=f'Neuron {j}', alpha=0.9)
        
        ax2.set_xlabel('Input Index (x)', color='white', fontsize=11)
        ax2.set_ylabel('Strength', color='white', fontsize=11)
        ax2.set_title('Strength Profile', color='#4ecdc4', 
                     fontsize=14, fontweight='bold')
        ax2.set_xlim(-0.5, n_input - 0.5)
        ax2.set_ylim(-0.5, 8)
        ax2.set_xticks(range(0, n_input, 2))
        ax2.tick_params(colors='white')
        ax2.legend(loc='upper right', fontsize=9, 
                  facecolor='#16213e', edgecolor='#e94560',
                  labelcolor='white')
        ax2.grid(True, alpha=0.3, color='#0f3460')
        ax2.axhline(y=2, color='#e94560', linestyle='--', 
                   alpha=0.7, linewidth=1.5)
        
        plt.tight_layout()
        return [im]
    
    anim = animation.FuncAnimation(
        fig, update, frames=len(snapshots),
        interval=1000 // fps, blit=False
    )
    
    anim.save(output_path, writer='pillow', fps=fps, dpi=100)
    plt.close()
    
    print(f"✅ GIF 저장: {output_path}")


def create_summary_figure(
    snapshots: list,
    output_path: str = "strength_summary.png",
) -> None:
    """주요 에폭 스냅샷을 한 그림에 정리."""
    n = len(snapshots)
    n_show = min(5, n)
    indices = np.linspace(0, n-1, n_show, dtype=int)
    selected = [snapshots[i] for i in indices]
    
    fig, axes = plt.subplots(1, n_show, figsize=(3*n_show, 3))
    fig.patch.set_facecolor('#1a1a2e')
    
    if n_show == 1:
        axes = [axes]
    
    for idx, (ax, snap) in enumerate(zip(axes, selected)):
        ax.set_facecolor('#16213e')
        strength = snap['strength']
        
        im = ax.imshow(strength, cmap=CYBER_CMAP, aspect='auto',
                      vmin=0, vmax=7, interpolation='nearest')
        ax.set_title(f"Epoch {snap['epoch']}", color='white', fontsize=11)
        ax.set_xticks([0, 7, 15])
        ax.set_yticks([0, 1, 2, 3])
        ax.tick_params(colors='white', labelsize=8)
        
        if idx == 0:
            ax.set_ylabel('Neuron', color='white', fontsize=10)
    
    cbar = fig.colorbar(im, ax=axes, shrink=0.8, pad=0.02)
    cbar.ax.tick_params(colors='white')
    cbar.set_label('Strength', color='white', fontsize=10)
    
    plt.suptitle('Strength Evolution During Training', 
                color='#e94560', fontsize=14, fontweight='bold', y=1.05)
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches='tight',
               facecolor=fig.get_facecolor())
    plt.close()
    
    print(f"✅ Summary 저장: {output_path}")
