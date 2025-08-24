#!/usr/bin/env python3
"""
NEF Training with validation, early stopping, and stage variety
"""
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
import numpy as np
import glob
import random
import argparse
import os
from pathlib import Path

from src.ai.nef import NEF, EMOTION_IDS, compute_tangent_curvature

class StrokeDataset(Dataset):
    """Dataset for training NEF on vector strokes"""
    
    def __init__(self, svg_paths, emotions, max_points=500, is_val=False):
        self.strokes = []
        self.emotions = []
        
        # Split 90/10 train/val by SVG path
        n = len(svg_paths)
        split_idx = int(0.9 * n)
        if is_val:
            svg_paths = svg_paths[split_idx:]
            emotions = emotions[split_idx:] if len(emotions) > split_idx else emotions[-len(svg_paths):]
        else:
            svg_paths = svg_paths[:split_idx]
            emotions = emotions[:split_idx] if len(emotions) > split_idx else emotions[:len(svg_paths)]
        
        for svg_path, emotion in zip(svg_paths, emotions):
            try:
                from src.utils.svg_handler import load_svg_polylines
                with open(svg_path, 'rb') as f:
                    doc = load_svg_polylines(f.read())
                
                for pl in doc.polylines[:50]:  # Max 50 strokes per SVG
                    if len(pl) < 2:
                        continue
                    if len(pl) > max_points:
                        # Downsample
                        indices = np.linspace(0, len(pl)-1, max_points, dtype=int)
                        pl = [pl[i] for i in indices]
                    
                    self.strokes.append(pl)
                    self.emotions.append(emotion)
            except Exception as e:
                print(f"Error loading {svg_path}: {e}")
    
    def __len__(self):
        return len(self.strokes)
    
    def __getitem__(self, idx):
        pl = self.strokes[idx]
        emotion = self.emotions[idx]
        
        # Compute features
        xy, tan, curv = compute_tangent_curvature(pl)
        
        # Sample stage from {2, 3, 4} for variety
        stage_id = random.choice([2, 3, 4])
        
        # Create global embedding (simple mean)
        g_embed = np.mean(xy, axis=0)
        g_embed = np.concatenate([g_embed, np.zeros(64-2)])
        
        # Target: small random offset (supervised by reconstruction)
        target_offset = np.random.randn(len(pl), 2) * 0.01
        target_keep = np.ones((len(pl), 1)) * 0.8 + np.random.randn(len(pl), 1) * 0.1
        target_keep = np.clip(target_keep, 0.3, 1.0)
        
        return {
            "xy": xy.astype(np.float32),
            "tan": tan.astype(np.float32),
            "curv": curv.astype(np.float32),
            "stroke_id": np.array([idx % 4096], np.int64),
            "emotion_id": np.array([EMOTION_IDS.get(emotion, 0)], np.int64),
            "stage_id": np.array([stage_id], np.int64),
            "g_embed": g_embed.astype(np.float32),
            "target_offset": target_offset.astype(np.float32),
            "target_keep": target_keep.astype(np.float32),
        }

def train_epoch(model, loader, optimizer, device):
    model.train()
    losses = []
    
    for batch in loader:
        # Move to device
        xy = batch["xy"].to(device)
        tan = batch["tan"].to(device)
        curv = batch["curv"].to(device)
        stroke_id = batch["stroke_id"].to(device)
        emotion_id = batch["emotion_id"].to(device)
        stage_id = batch["stage_id"].to(device)
        g_embed = batch["g_embed"].to(device)
        target_offset = batch["target_offset"].to(device)
        target_keep = batch["target_keep"].to(device)
        
        # Flatten batch for processing
        B, N = xy.shape[0], xy.shape[1]
        xy_flat = xy.reshape(-1, 2)
        tan_flat = tan.reshape(-1, 2)
        curv_flat = curv.reshape(-1, 1)
        stroke_flat = stroke_id.repeat_interleave(N)
        emotion_flat = emotion_id.repeat_interleave(N)
        stage_flat = stage_id.repeat_interleave(N)
        g_flat = g_embed.unsqueeze(1).repeat(1, N, 1).reshape(-1, 64)
        
        # Forward
        max_disp = 0.02  # 2% of canvas during training
        dxdy, keep, _ = model(
            xy_flat, tan_flat, curv_flat, stroke_flat,
            emotion_flat, stage_flat, g_flat, max_disp
        )
        
        # Reshape predictions
        dxdy = dxdy.reshape(B, N, 2)
        keep = keep.reshape(B, N, 1)
        
        # Losses
        loss_dx = nn.MSELoss()(dxdy, target_offset)
        loss_keep = nn.BCELoss()(keep, target_keep)
        loss = loss_dx + 0.5 * loss_keep
        
        # Backward
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        
        losses.append(loss.item())
    
    return np.mean(losses)

def validate(model, loader, device):
    model.eval()
    losses_dx = []
    losses_keep = []
    
    with torch.no_grad():
        for batch in loader:
            xy = batch["xy"].to(device)
            tan = batch["tan"].to(device)
            curv = batch["curv"].to(device)
            stroke_id = batch["stroke_id"].to(device)
            emotion_id = batch["emotion_id"].to(device)
            stage_id = batch["stage_id"].to(device)
            g_embed = batch["g_embed"].to(device)
            target_offset = batch["target_offset"].to(device)
            target_keep = batch["target_keep"].to(device)
            
            B, N = xy.shape[0], xy.shape[1]
            xy_flat = xy.reshape(-1, 2)
            tan_flat = tan.reshape(-1, 2)
            curv_flat = curv.reshape(-1, 1)
            stroke_flat = stroke_id.repeat_interleave(N)
            emotion_flat = emotion_id.repeat_interleave(N)
            stage_flat = stage_id.repeat_interleave(N)
            g_flat = g_embed.unsqueeze(1).repeat(1, N, 1).reshape(-1, 64)
            
            max_disp = 0.02
            dxdy, keep, _ = model(
                xy_flat, tan_flat, curv_flat, stroke_flat,
                emotion_flat, stage_flat, g_flat, max_disp
            )
            
            dxdy = dxdy.reshape(B, N, 2)
            keep = keep.reshape(B, N, 1)
            
            loss_dx = nn.MSELoss()(dxdy, target_offset)
            loss_keep = nn.BCELoss()(keep, target_keep)
            
            losses_dx.append(loss_dx.item())
            losses_keep.append(loss_keep.item())
    
    return np.mean(losses_dx), np.mean(losses_keep)

def main():
    parser = argparse.ArgumentParser(description="Train NEF model")
    parser.add_argument("--data_glob", default="data/svg/**/*.svg", help="Glob pattern for SVG files")
    parser.add_argument("--emotion_file", default=None, help="JSON file mapping SVG names to emotions")
    parser.add_argument("--out", default="models/nef.pt", help="Output model path")
    parser.add_argument("--epochs", type=int, default=12, help="Number of epochs")
    parser.add_argument("--batch", type=int, default=32, help="Batch size")
    parser.add_argument("--lr", type=float, default=1e-3, help="Learning rate")
    parser.add_argument("--patience", type=int, default=8, help="Early stopping patience")
    args = parser.parse_args()
    
    # Load SVG paths
    svg_paths = sorted(glob.glob(args.data_glob, recursive=True))
    if not svg_paths:
        print(f"No SVG files found with pattern: {args.data_glob}")
        return
    
    print(f"Found {len(svg_paths)} SVG files")
    
    # Load or generate emotion labels
    if args.emotion_file:
        import json
        with open(args.emotion_file, 'r') as f:
            emotion_map = json.load(f)
        emotions = [emotion_map.get(Path(p).stem, "serenity") for p in svg_paths]
    else:
        # Default: random emotions for demonstration
        available = list(EMOTION_IDS.keys())
        emotions = [random.choice(available) for _ in svg_paths]
    
    # Create datasets
    train_dataset = StrokeDataset(svg_paths, emotions, is_val=False)
    val_dataset = StrokeDataset(svg_paths, emotions, is_val=True)
    
    print(f"Train strokes: {len(train_dataset)}, Val strokes: {len(val_dataset)}")
    
    train_loader = DataLoader(train_dataset, batch_size=args.batch, shuffle=True)
    val_loader = DataLoader(val_dataset, batch_size=args.batch, shuffle=False)
    
    # Model
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = NEF().to(device)
    
    # Optimizer with decay
    optimizer = optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    scheduler = optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=args.epochs)
    
    # Training with early stopping
    best_val_loss = float('inf')
    patience_counter = 0
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    
    for epoch in range(args.epochs):
        # Train
        train_loss = train_epoch(model, train_loader, optimizer, device)
        
        # Validate
        val_dx, val_keep = validate(model, val_loader, device)
        val_loss = val_dx + 0.5 * val_keep
        
        # Schedule
        scheduler.step()
        
        print(f"Epoch {epoch+1}/{args.epochs}: "
              f"Train={train_loss:.4f}, Val={val_loss:.4f} "
              f"(dx={val_dx:.4f}, keep={val_keep:.4f})")
        
        # Early stopping
        if val_loss < best_val_loss:
            best_val_loss = val_loss
            patience_counter = 0
            # Save best model
            torch.save({
                "model": model.state_dict(),
                "epoch": epoch,
                "val_loss": val_loss,
            }, args.out)
            print(f"  → Saved best model (val_loss={val_loss:.4f})")
        else:
            patience_counter += 1
            if patience_counter >= args.patience:
                print(f"Early stopping at epoch {epoch+1}")
                break
    
    print(f"\nTraining complete. Best model saved to {args.out}")

if __name__ == "__main__":
    main()