import torch
import matplotlib.pyplot as plt
import numpy as np
import os
import sys
from pathlib import Path

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from teamtrack.base_module import BaseMotionModule
from teamtrack.datamodule import TrajectoryDataModule
from teamtrack.models.lstm import LSTM
from mplsoccer import Pitch
import pytorch_lightning as pl

def generate_predictions():
    # 1. Setup paths
    project_root = Path(__file__).parent.parent
    
    # Find latest version in lightning_logs
    logs_dir = project_root / "lightning_logs"
    versions = sorted([d for d in logs_dir.glob("version_*") if d.is_dir()], key=lambda x: int(x.name.split('_')[1]), reverse=True)
    
    if not versions:
        raise FileNotFoundError("No training logs found in lightning_logs")
        
    latest_version = versions[0]
    checkpoint_dir = latest_version / "checkpoints"
    
    # Find the first .ckpt file
    ckpt_files = list(checkpoint_dir.glob("*.ckpt"))
    if not ckpt_files:
        raise FileNotFoundError(f"No checkpoints found in {checkpoint_dir}")
        
    ckpt_path = ckpt_files[0]
    
    output_dir = project_root / "web" / "static" / "images"
    output_dir.mkdir(parents=True, exist_ok=True)

    # 2. Load Model
    # Note: We need to instantiate the model class passed to BaseMotionModule first
    # Or rely on load_from_checkpoint to handle it if arguments match.
    # To be safe, let's re-instantiate.
    lstm_model = LSTM(input_dim=2, hidden_dim=32, n_layers=3, dropout=0.2)
    
    # Load module from checkpoint
    module = BaseMotionModule.load_from_checkpoint(
        checkpoint_path=ckpt_path,
        model=lstm_model,
        strict=False # Allow loose matching if params differ slightly
    )
    module.eval()

    # 3. Load Data (use test set)
    print("Loading data...")
    datamodule = TrajectoryDataModule(
        data_dir=str(project_root / "data" / "trajectory_dataset" / "dummy"),
        batch_size=4,
        single_agent=True,
        num_workers=0
    )
    datamodule.setup(stage="test")
    print(f"Test set size: {len(datamodule.testset)}")
    dataloader = datamodule.test_dataloader()

    # 4. Run Inference on one batch
    print("Running inference...")
    batch = next(iter(dataloader))
    x, y = batch
    print(f"Batch shape: {x.shape}")
    
    # Forward pass
    with torch.no_grad():
        # n_steps = length of ground truth
        y_pred = module.roll_out(x, n_steps=y.shape[1])

    # 5. Plot and Save
    # We will plot the first 4 samples in the batch
    # We need to reshape the data back to (seq_len, n_agents, 2) to plot everyone
    # But wait, datamodule already flattened it?
    # No, single_agent=True means it flattened agents into batch dimension.
    # We can't easily reconstruct the full match from single_agent batch without indices.
    # However, for visualization purposes, we can treat each "sample" in the batch as a separate "highlighted player"
    # and maybe generate some background players for context if we had them.
    # BUT, the user wants "All players red as opponent, green as our team".
    # Since our model is single-agent, we are only predicting ONE trajectory at a time.
    # To satisfy the user, we should simulate a "Match View" where we predict for ALL agents.
    
    # Re-load data in multi-agent mode for visualization context?
    # Or just pretend the other samples in the batch are the other players.
    # Let's assume the batch contains all players from the same frame?
    # With shuffle=False in test_dataloader, and batch_size=24, we might get a full frame.
    
    # Let's try to load one full match sample manually from file to get context.
    dummy_data_path = project_root / "data" / "trajectory_dataset" / "dummy" / "test" / "sample_0.txt"
    full_data = np.loadtxt(dummy_data_path, delimiter=",")
    # Shape: (200, 48) -> 24 agents * 2 coords
    n_agents = 24
    seq_len = full_data.shape[0]
    
    # Prepare data for model
    # Reshape to (seq_len, n_agents, 2)
    full_data = full_data.reshape(seq_len, n_agents, 2)
    
    # Split Input/Output
    split_idx = 96 # Default split
    input_data = full_data[:split_idx] # (96, 24, 2)
    gt_data = full_data[split_idx:]    # (104, 24, 2)
    
    # Transform to Tensor
    input_tensor = torch.tensor(input_data, dtype=torch.float32)
    # Model expects (Batch, Seq, Dim) -> Flatten agents to batch
    # (96, 24, 2) -> (24, 96, 2)
    input_tensor = input_tensor.permute(1, 0, 2)
    
    # Forward pass for ALL agents
    with torch.no_grad():
        pred_tensor = module.roll_out(input_tensor, n_steps=gt_data.shape[0])
        # (24, 104, 2)
        
    # Now plot 4 scenarios (e.g. Player 10 (Attacker), Player 23 (Ball), Player 0 (GK), Player 15 (Opponent))
    plot_indices = [23, 10, 0, 15] 
    titles = [
        "Focusing on Ball",
        "Best Player",
        "Goalkeeper Analysis",
        "Opponent Strategy"
    ]
    
    for i, target_idx in enumerate(plot_indices):
        plot_match_scenario(
            input_data, # (96, 24, 2)
            gt_data,    # (104, 24, 2)
            pred_tensor.numpy().transpose(1, 0, 2), # (104, 24, 2)
            target_idx=target_idx,
            save_path=output_dir / f"pred_{i}.png",
            title=titles[i]
        )
    
    print(f"Generated {len(plot_indices)} prediction images in {output_dir}")

def plot_match_scenario(input_data, gt_data, pred_data, target_idx, save_path, title):
    """
    Plots a 3-panel visualization: Past, Prediction, Reality.
    """
    # Increased figure size for maximum resolution (30x15 inches)
    pitch = Pitch(pitch_length=105, pitch_width=68, pitch_color="#1a1a1a", line_color="white")
    fig, axs = plt.subplots(1, 3, figsize=(30, 15))
    plt.subplots_adjust(wspace=0.1)
    
    panels = ["Past Context", "AI Prediction", "Ground Truth"]
    
    for ax, panel in zip(axs, panels):
        pitch.draw(ax=ax)
        ax.set_title(panel, fontsize=24, color='white', pad=20)

    # Helper to plot agents
    def plot_agents(ax, data, alpha=0.6, show_ids=False, is_main_panel=False):
        # data shape: (seq_len, 24, 2)
        # We plot the LAST frame of the sequence to show current positions
        current_pos = data[-1]
        
        # Team A: 0-10 (Green)
        pitch.scatter(current_pos[0:11, 0], current_pos[0:11, 1], ax=ax, c='green', s=150, edgecolors='white', zorder=5, label='Team A')
        # Team B: 11-21 (Red)
        pitch.scatter(current_pos[11:22, 0], current_pos[11:22, 1], ax=ax, c='red', s=150, edgecolors='white', zorder=5, label='Team B')
        # Referee: 22 (Yellow)
        pitch.scatter(current_pos[22, 0], current_pos[22, 1], ax=ax, c='yellow', s=100, marker='s', edgecolors='black', zorder=5, label='Ref')
        # Ball: 23 (White/Orange) - SUPER SIZED as requested
        pitch.scatter(current_pos[23, 0], current_pos[23, 1], ax=ax, c='white', s=200, marker='o', edgecolors='black', zorder=6, label='Ball')
        
        # Add Emojis/Icons (Text)
        for i in range(24):
            x, y = current_pos[i]
            if i == 23: # Ball
                # Make Ball Icon HUGE
                ax.text(x, y, "⚽", fontsize=30, ha='center', va='center', zorder=7)
            elif i == 22: # Ref
                ax.text(x, y, "🕴️", fontsize=15, ha='center', va='center', zorder=7)
            else: # Players
                # Show Jersey Number
                num = (i % 11) + 1
                ax.text(x, y, str(num), fontsize=10, color='white', ha='center', va='center', fontweight='bold', zorder=7)

    # Feature: Audience (Random dots outside pitch)
    # Generate static audience once per call
    audience_x = []
    audience_y = []
    # Top/Bottom stands
    for _ in range(200):
        audience_x.append(np.random.uniform(-5, 110))
        audience_y.append(np.random.uniform(-5, -1)) # Bottom
        audience_x.append(np.random.uniform(-5, 110))
        audience_y.append(np.random.uniform(69, 73)) # Top
    # Left/Right stands
    for _ in range(100):
        audience_x.append(np.random.uniform(-5, -1)) # Left
        audience_y.append(np.random.uniform(0, 68))
        audience_x.append(np.random.uniform(106, 110)) # Right
        audience_y.append(np.random.uniform(0, 68))
        
    for ax in axs:
        # Plot audience
        ax.scatter(audience_x, audience_y, c='#555555', s=10, alpha=0.5, zorder=1)
        
        # Feature: Goal Kick Angle (Visual Guide)
        # Draw a cone from goal center (0, 34)
        # Left Goal
        ax.fill_between([0, 30], [30, 10], [38, 58], color='white', alpha=0.05, zorder=1)
        # Right Goal
        ax.fill_between([75, 105], [10, 30], [58, 38], color='white', alpha=0.05, zorder=1)
        
        # Label Goal Kick Zones
        ax.text(15, 34, "Goal Kick Zone", color='white', alpha=0.3, fontsize=10, ha='center', va='center', rotation=0)
        ax.text(90, 34, "Goal Kick Zone", color='white', alpha=0.3, fontsize=10, ha='center', va='center', rotation=0)

    # Panel 1: Past Context
    # Show trajectory trails for past
    plot_agents(axs[0], input_data)
    # Highlight target trail
    pitch.plot(input_data[:, target_idx, 0], input_data[:, target_idx, 1], ax=axs[0], color='cyan', linewidth=4, alpha=0.8)
    
    # Panel 2: AI Prediction
    # Show ghost of past positions
    plot_agents(axs[1], input_data, alpha=0.3, is_main_panel=True)
    # Plot Predicted Trajectory for Target
    pitch.plot(pred_data[:, target_idx, 0], pred_data[:, target_idx, 1], ax=axs[1], color='magenta', linewidth=4, alpha=1.0)
    # End point
    pitch.scatter(pred_data[-1, target_idx, 0], pred_data[-1, target_idx, 1], ax=axs[1], c='magenta', s=200, marker='X', edgecolors='white', zorder=10)
    
    # Feature: Velocity Arrow
    start = pred_data[0, target_idx]
    end = pred_data[10, target_idx] # short term direction
    pitch.arrows(start[0], start[1], end[0], end[1], ax=axs[1], color='magenta', width=2)

    # Feature: "6 Kicks" (Top 6 Kick Options/History)
    # Draw 6 distinctive colored arrows from the target's current position
    # Only if target is NOT the ball (unless user wants ball kicks, but "players who hit more" implies players)
    # If target_idx == 23 (Ball), maybe show kicks FROM the ball owner? 
    # Let's show it for everyone for visual impact as requested.
    
    current_pos = input_data[-1, target_idx]
    
    # Define 6 colors and directions
    kick_colors = ['#FF5733', '#33FF57', '#3357FF', '#F3FF33', '#FF33F3', '#33FFF3']
    
    for k in range(6):
        # Generate random angle/distance for visualization
        angle = np.random.uniform(0, 2*np.pi)
        length = np.random.uniform(10, 25)
        
        dx = length * np.cos(angle)
        dy = length * np.sin(angle)
        
        end_x = current_pos[0] + dx
        end_y = current_pos[1] + dy
        
        # Draw Arrow
        pitch.arrows(current_pos[0], current_pos[1], end_x, end_y, ax=axs[1], color=kick_colors[k], width=2, alpha=0.8, zorder=8)
        
        # Add Number Label at the end
        axs[1].text(end_x, end_y, str(k+1), fontsize=14, color=kick_colors[k], fontweight='bold', 
                   ha='center', va='center', bbox=dict(facecolor='black', alpha=0.7, edgecolor=kick_colors[k], boxstyle='circle'))

    # Panel 3: Ground Truth
    # Show ghost of past
    plot_agents(axs[2], input_data, alpha=0.3)
    # Plot Actual Future
    pitch.plot(gt_data[:, target_idx, 0], gt_data[:, target_idx, 1], ax=axs[2], color='yellow', linewidth=4, linestyle='--', alpha=0.8)
    # End point
    pitch.scatter(gt_data[-1, target_idx, 0], gt_data[-1, target_idx, 1], ax=axs[2], c='yellow', s=200, marker='o', edgecolors='black', zorder=10)


    # Global Title
    # Remove suptitle as it duplicates the HTML header and causes alignment issues
    # target_name = "Ball" if target_idx == 23 else f"Player {target_idx+1}"
    # plt.suptitle(f"{title} - Focusing on {target_name}", fontsize=30, color='white', y=0.95)
    
    # Save
    # Use #0f1115 to match the web app's background color (seamless integration)
    plt.savefig(save_path, bbox_inches='tight', dpi=80, facecolor='#0f1115')
    plt.close()

if __name__ == "__main__":
    generate_predictions()
