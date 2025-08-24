"""
Neural Emotion Field (NEF) - Minimal bounded offset predictor for museum-grade vector art
"""
from __future__ import annotations
import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import List, Tuple, Optional
import logging

logger = logging.getLogger("nef")

# Emotion name to ID mapping
EMOTION_IDS = {
    "anxiety": 0, "melancholy": 1, "euphoria": 2, "clarity": 3,
    "nostalgia": 4, "tenderness": 5, "confusion": 6, "rage": 7,
    "serenity": 8, "wonder": 9, "grief": 10, "hope": 11
}

class FiLM(nn.Module):
    """Feature-wise Linear Modulation for conditioning"""
    def __init__(self, d, cond):
        super().__init__()
        self.fc = nn.Sequential(
            nn.Linear(cond, 2*d), 
            nn.GELU(), 
            nn.Linear(2*d, 2*d)
        )
        self.d = d
        
    def forward(self, x, c):
        gamma, beta = self.fc(c).chunk(2, dim=-1)
        return x * (1 + gamma[..., :self.d]) + beta[..., :self.d]

class NEF(nn.Module):
    """Neural Emotion Field - predicts bounded offsets and keep scores"""
    def __init__(self, d_model=128, d_cond=128, n_layers=4):
        super().__init__()
        self.inp = nn.Linear(2+2+1+16, d_model)  # (x,y),(tx,ty),k, strokeID embed
        self.films = nn.ModuleList([FiLM(d_model, d_cond) for _ in range(n_layers)])
        self.h = nn.ModuleList([nn.Linear(d_model, d_model) for _ in range(n_layers)])
        self.out = nn.Linear(d_model, 4)  # dx, dy, keep, width
        self.stage_emb = nn.Embedding(5, 8)  # stages 0-4
        self.emotion_emb = nn.Embedding(32, 64)
        self.strokeid_emb = nn.Embedding(4096, 16)
        self.global_fc = nn.Linear(64+64+8, d_cond)

    def forward(self, xy, tan, curv, stroke_id, emotion_id, stage_id, g_embed, max_disp):
        # xy,tan: (N,2), curv:(N,1)
        sid = self.strokeid_emb(stroke_id.clamp(min=0, max=4095))
        stg = self.stage_emb(stage_id.clamp(min=0, max=4))
        emo = self.emotion_emb(emotion_id.clamp(min=0, max=31))
        cond = self.global_fc(torch.cat([g_embed, emo, stg], dim=-1))
        x = torch.cat([xy, tan, curv, sid], dim=-1)
        x = self.inp(x)
        for lin, film in zip(self.h, self.films):
            x = F.gelu(film(lin(x), cond))
        o = self.out(x)
        dxdy = torch.tanh(o[..., :2]) * max_disp  # bounded, plot-safe
        keep = torch.sigmoid(o[..., 2:3])
        width = torch.sigmoid(o[..., 3:4])
        return dxdy, keep, width

def nef_available() -> bool:
    """Check if NEF model is available"""
    import os
    return os.path.exists("models/nef.pt")

def load_nef() -> NEF:
    """Load pre-trained NEF model"""
    model = NEF()
    try:
        state = torch.load("models/nef.pt", map_location="cpu")
        model.load_state_dict(state["model"])
        model.eval()
    except Exception as e:
        logger.warning(f"NEF weights not loaded: {e}")
    return model

def compute_tangent_curvature(pl: List[Tuple[float, float]]) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Compute tangent and curvature for a polyline"""
    if len(pl) < 2:
        return np.zeros((len(pl), 2)), np.zeros((len(pl), 2)), np.zeros((len(pl), 1))
    
    xy = np.array(pl, dtype=np.float32)
    tan = np.zeros_like(xy)
    curv = np.zeros((len(pl), 1), dtype=np.float32)
    
    # Forward differences for tangent
    for i in range(len(pl)-1):
        dx = xy[i+1,0] - xy[i,0]
        dy = xy[i+1,1] - xy[i,1]
        norm = np.sqrt(dx*dx + dy*dy) + 1e-9
        tan[i] = [dx/norm, dy/norm]
    tan[-1] = tan[-2]  # copy last
    
    # Angle changes for curvature
    for i in range(1, len(pl)-1):
        v1 = tan[i-1]
        v2 = tan[i]
        dot = np.clip(np.dot(v1, v2), -1.0, 1.0)
        curv[i] = np.arccos(dot)
    
    return xy, tan, curv

def apply_nef_to_document(
    polylines: List[List[Tuple[float, float]]],
    width: float,
    height: float,
    emotion: str,
    stage: int,
    intensity: float,
    max_disp_ratio: float,
    model: NEF
) -> Tuple[List[List[Tuple[float, float]]], List[float]]:
    """Apply NEF to all polylines in a document"""
    
    if not polylines:
        return polylines, []
    
    emotion_id = EMOTION_IDS.get(emotion, 8)  # default to serenity
    max_disp = max_disp_ratio * max(width, height)
    
    # Simple global embedding (mean of all points)
    all_points = []
    for pl in polylines:
        if pl:
            all_points.extend(pl)
    if not all_points:
        return polylines, []
    
    g_embed = np.mean(np.array(all_points), axis=0)
    g_embed = np.concatenate([g_embed, np.zeros(64-2)])  # pad to 64D
    g_embed = torch.tensor(g_embed, dtype=torch.float32).unsqueeze(0)
    
    new_polylines = []
    keep_priors = []
    
    with torch.no_grad():
        for stroke_idx, pl in enumerate(polylines):
            if not pl or len(pl) < 2:
                new_polylines.append(pl)
                keep_priors.append(0.5)
                continue
            
            xy, tan, curv = compute_tangent_curvature(pl)
            
            # Convert to tensors
            xy_t = torch.tensor(xy, dtype=torch.float32)
            tan_t = torch.tensor(tan, dtype=torch.float32)
            curv_t = torch.tensor(curv, dtype=torch.float32)
            sid_t = torch.tensor([stroke_idx], dtype=torch.long).expand(len(pl))
            eid_t = torch.tensor([emotion_id], dtype=torch.long).expand(len(pl))
            stage_t = torch.tensor([stage], dtype=torch.long).expand(len(pl))
            g_t = g_embed.expand(len(pl), -1)
            
            # Normalize coordinates
            xy_norm = xy_t.clone()
            xy_norm[:, 0] /= width
            xy_norm[:, 1] /= height
            
            # Run NEF
            dxdy, keep, _ = model(
                xy_norm, tan_t, curv_t, sid_t, eid_t, stage_t, g_t, max_disp
            )
            
            # Apply offsets
            new_xy = xy + dxdy.numpy() * intensity
            new_pl = [(float(x), float(y)) for x, y in new_xy]
            new_polylines.append(new_pl)
            
            # Average keep score for this stroke
            keep_priors.append(float(keep.mean().item()))
    
    return new_polylines, keep_priors