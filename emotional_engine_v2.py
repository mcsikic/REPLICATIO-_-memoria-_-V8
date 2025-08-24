"""
Emotional Engine V2: Phenomenological Memory System
Based on Maurice Merleau-Ponty's phenomenology of perception
Memory as lived experience, not stored data
"""

import numpy as np
from typing import List, Tuple, Dict, Any
import math

class PhenomenologicalMemoryEngine:
    """
    Memory transformation based on phenomenological principles:
    - Memory is embodied experience
    - Past and present interpenetrate
    - Emotional tonality shapes recall
    - Memory is creative reconstruction
    """
    
    def __init__(self):
        self.emotional_horizons = {
            "anxiety": {
                "temporal_flow": "fragmented",
                "spatial_coherence": 0.3,
                "body_schema": "contracted",
                "affective_tone": "anticipatory_dread",
                "perceptual_style": "hypervigilant_scanning",
                "narrative": "The world fragments into threatening shards"
            },
            "melancholy": {
                "temporal_flow": "slow_heavy",
                "spatial_coherence": 0.5,
                "body_schema": "sinking",
                "affective_tone": "weighted_absence",
                "perceptual_style": "downward_gaze",
                "narrative": "Everything falls through heavy time"
            },
            "euphoria": {
                "temporal_flow": "accelerated",
                "spatial_coherence": 0.9,
                "body_schema": "expanded",
                "affective_tone": "luminous_overflow",
                "perceptual_style": "panoramic_embrace",
                "narrative": "The world dances in crystalline joy"
            },
            "dissolution": {
                "temporal_flow": "liquefied",
                "spatial_coherence": 0.1,
                "body_schema": "boundaryless",
                "affective_tone": "ego_death",
                "perceptual_style": "melting_forms",
                "narrative": "Self and world dissolve into flux"
            },
            "tenderness": {
                "temporal_flow": "gentle_waves",
                "spatial_coherence": 0.8,
                "body_schema": "soft_opening",
                "affective_tone": "warm_presence",
                "perceptual_style": "caressing_attention",
                "narrative": "Memory holds gently what it loves"
            },
            "nostalgia": {
                "temporal_flow": "circular_return",
                "spatial_coherence": 0.6,
                "body_schema": "reaching_backward",
                "affective_tone": "sweet_ache",
                "perceptual_style": "golden_haze",
                "narrative": "The past glows through sepia veils"
            },
            "confusion": {
                "temporal_flow": "tangled_loops",
                "spatial_coherence": 0.2,
                "body_schema": "disoriented",
                "affective_tone": "lost_meaning",
                "perceptual_style": "overlapping_doubles",
                "narrative": "Paths cross and recross without destination"
            },
            "clarity": {
                "temporal_flow": "crystalline_present",
                "spatial_coherence": 0.95,
                "body_schema": "aligned",
                "affective_tone": "transparent_seeing",
                "perceptual_style": "precise_focus",
                "narrative": "Each line finds its essential truth"
            },
            "rage": {
                "temporal_flow": "explosive_rupture",
                "spatial_coherence": 0.4,
                "body_schema": "striking_out",
                "affective_tone": "burning_force",
                "perceptual_style": "violent_gestures",
                "narrative": "Memory tears itself apart in fury"
            },
            "serenity": {
                "temporal_flow": "eternal_now",
                "spatial_coherence": 0.85,
                "body_schema": "centered_stillness",
                "affective_tone": "peaceful_acceptance",
                "perceptual_style": "equal_presence",
                "narrative": "All things rest in their perfect place"
            }
        }
        
        # Lived body movement patterns
        self.body_schemas = {
            "contracted": self._contract_space,
            "sinking": self._sink_downward,
            "expanded": self._expand_outward,
            "boundaryless": self._dissolve_boundaries,
            "soft_opening": self._gentle_opening,
            "reaching_backward": self._reach_to_past,
            "disoriented": self._disorient_space,
            "aligned": self._align_to_grid,
            "striking_out": self._violent_strikes,
            "centered_stillness": self._find_stillness
        }
        
        # Temporal flow patterns
        self.temporal_flows = {
            "fragmented": self._fragment_time,
            "slow_heavy": self._slow_time,
            "accelerated": self._accelerate_time,
            "liquefied": self._liquefy_time,
            "gentle_waves": self._wave_time,
            "circular_return": self._circular_time,
            "tangled_loops": self._tangle_time,
            "crystalline_present": self._crystallize_time,
            "explosive_rupture": self._rupture_time,
            "eternal_now": self._eternal_time
        }
    
    def transform(self, strokes: List[List[Tuple[float, float]]], 
                 emotion: str, intensity: float = 0.7,
                 time_depth: float = 0.5) -> List[List[Tuple[float, float]]]:
        """
        Transform strokes through phenomenological memory process
        
        Args:
            strokes: Original drawing strokes
            emotion: Emotional horizon of recall
            intensity: Strength of emotional coloring (0-1)
            time_depth: How far into past memory reaches (0-1)
        """
        if emotion not in self.emotional_horizons:
            emotion = "confusion"  # Default to confusion for unknown states
        
        horizon = self.emotional_horizons[emotion]
        
        # Apply lived body transformation
        body_schema = horizon["body_schema"]
        if body_schema in self.body_schemas:
            strokes = self.body_schemas[body_schema](strokes, intensity)
        
        # Apply temporal flow
        temporal_flow = horizon["temporal_flow"]
        if temporal_flow in self.temporal_flows:
            strokes = self.temporal_flows[temporal_flow](strokes, time_depth)
        
        # Apply spatial coherence
        coherence = horizon["spatial_coherence"]
        strokes = self._apply_coherence(strokes, coherence, intensity)
        
        # Apply perceptual style
        strokes = self._apply_perceptual_style(strokes, horizon["perceptual_style"], intensity)
        
        return strokes
    
    # Body Schema Transformations
    
    def _contract_space(self, strokes: List, intensity: float) -> List:
        """Anxiety contracts space around threat centers"""
        if not strokes:
            return strokes
        
        # Find center of drawing
        all_points = [p for stroke in strokes for p in stroke]
        if not all_points:
            return strokes
        
        center_x = np.mean([p[0] for p in all_points])
        center_y = np.mean([p[1] for p in all_points])
        
        new_strokes = []
        for stroke in strokes:
            new_stroke = []
            for x, y in stroke:
                # Contract toward center with tremor
                dx = (x - center_x) * (1 - intensity * 0.3)
                dy = (y - center_y) * (1 - intensity * 0.3)
                
                # Add anxiety tremor
                tremor_x = np.random.normal(0, intensity * 2)
                tremor_y = np.random.normal(0, intensity * 2)
                
                new_stroke.append((
                    center_x + dx + tremor_x,
                    center_y + dy + tremor_y
                ))
            new_strokes.append(new_stroke)
        
        return new_strokes
    
    def _sink_downward(self, strokes: List, intensity: float) -> List:
        """Melancholy makes everything sink"""
        new_strokes = []
        
        for stroke in strokes:
            new_stroke = []
            for i, (x, y) in enumerate(stroke):
                # Progressive sinking
                sink = intensity * 20 * (i / max(len(stroke), 1))
                new_stroke.append((x, y + sink))
            new_strokes.append(new_stroke)
        
        return new_strokes
    
    def _expand_outward(self, strokes: List, intensity: float) -> List:
        """Euphoria expands space outward"""
        if not strokes:
            return strokes
        
        all_points = [p for stroke in strokes for p in stroke]
        if not all_points:
            return strokes
        
        center_x = np.mean([p[0] for p in all_points])
        center_y = np.mean([p[1] for p in all_points])
        
        new_strokes = []
        for stroke in strokes:
            new_stroke = []
            for x, y in stroke:
                # Expand from center
                dx = (x - center_x) * (1 + intensity * 0.5)
                dy = (y - center_y) * (1 + intensity * 0.5)
                
                # Add joyful bounce
                bounce = np.sin(x * 0.1) * intensity * 5
                
                new_stroke.append((
                    center_x + dx,
                    center_y + dy + bounce
                ))
            new_strokes.append(new_stroke)
        
        return new_strokes
    
    def _dissolve_boundaries(self, strokes: List, intensity: float) -> List:
        """Dissolution melts boundaries between strokes"""
        if len(strokes) < 2:
            return strokes
        
        new_strokes = []
        num_strokes = len(strokes)
        
        for i, stroke in enumerate(strokes):
            new_stroke = []
            for j, (x, y) in enumerate(stroke):
                # Blend with neighboring strokes
                if i > 0 and j < len(strokes[i-1]):
                    prev_x, prev_y = strokes[i-1][j]
                    x = x * (1 - intensity * 0.3) + prev_x * intensity * 0.3
                    y = y * (1 - intensity * 0.3) + prev_y * intensity * 0.3
                
                # Add dissolution noise
                noise_x = np.random.normal(0, intensity * 10)
                noise_y = np.random.normal(0, intensity * 10)
                
                new_stroke.append((x + noise_x, y + noise_y))
            
            new_strokes.append(new_stroke)
        
        return new_strokes
    
    def _gentle_opening(self, strokes: List, intensity: float) -> List:
        """Tenderness gently opens and softens forms"""
        new_strokes = []
        
        for stroke in strokes:
            if len(stroke) < 3:
                new_strokes.append(stroke)
                continue
            
            # Smooth with moving average
            new_stroke = []
            window = min(5, len(stroke))
            
            for i in range(len(stroke)):
                start = max(0, i - window // 2)
                end = min(len(stroke), i + window // 2 + 1)
                
                avg_x = np.mean([stroke[j][0] for j in range(start, end)])
                avg_y = np.mean([stroke[j][1] for j in range(start, end)])
                
                # Blend original with smoothed
                x = stroke[i][0] * (1 - intensity * 0.5) + avg_x * intensity * 0.5
                y = stroke[i][1] * (1 - intensity * 0.5) + avg_y * intensity * 0.5
                
                new_stroke.append((x, y))
            
            new_strokes.append(new_stroke)
        
        return new_strokes
    
    def _reach_to_past(self, strokes: List, intensity: float) -> List:
        """Nostalgia reaches backward in golden spirals"""
        new_strokes = []
        
        for stroke in strokes:
            new_stroke = []
            for i, (x, y) in enumerate(stroke):
                # Create backward spiral motion
                t = i / max(len(stroke), 1)
                spiral = intensity * 10 * np.sin(t * np.pi * 2)
                drift = intensity * 5 * np.cos(t * np.pi)
                
                # Golden ratio scaling
                golden = 1.618
                scale = 1 + (intensity * 0.2 * np.sin(t * golden))
                
                new_stroke.append((
                    x * scale + spiral,
                    y * scale + drift
                ))
            
            new_strokes.append(new_stroke)
        
        return new_strokes
    
    def _disorient_space(self, strokes: List, intensity: float) -> List:
        """Confusion disorients spatial relationships"""
        new_strokes = []
        
        for i, stroke in enumerate(strokes):
            # Random rotation for each stroke
            angle = np.random.uniform(-np.pi, np.pi) * intensity
            cos_a = np.cos(angle)
            sin_a = np.sin(angle)
            
            # Random displacement
            dx = np.random.uniform(-50, 50) * intensity
            dy = np.random.uniform(-50, 50) * intensity
            
            new_stroke = []
            for x, y in stroke:
                # Rotate and displace
                new_x = x * cos_a - y * sin_a + dx
                new_y = x * sin_a + y * cos_a + dy
                
                # Add confusion jitter
                jitter_x = np.random.normal(0, intensity * 3)
                jitter_y = np.random.normal(0, intensity * 3)
                
                new_stroke.append((new_x + jitter_x, new_y + jitter_y))
            
            new_strokes.append(new_stroke)
        
        return new_strokes
    
    def _align_to_grid(self, strokes: List, intensity: float) -> List:
        """Clarity aligns to crystalline grid"""
        grid_size = 10  # Grid spacing
        
        new_strokes = []
        for stroke in strokes:
            new_stroke = []
            for x, y in stroke:
                # Snap to grid with intensity
                grid_x = round(x / grid_size) * grid_size
                grid_y = round(y / grid_size) * grid_size
                
                # Blend with original
                new_x = x * (1 - intensity * 0.7) + grid_x * intensity * 0.7
                new_y = y * (1 - intensity * 0.7) + grid_y * intensity * 0.7
                
                new_stroke.append((new_x, new_y))
            
            new_strokes.append(new_stroke)
        
        return new_strokes
    
    def _violent_strikes(self, strokes: List, intensity: float) -> List:
        """Rage creates violent, striking gestures"""
        new_strokes = []
        
        for stroke in strokes:
            # Randomly break strokes
            if np.random.random() < intensity * 0.5 and len(stroke) > 4:
                # Split stroke at random point
                split = len(stroke) // 2
                part1 = stroke[:split]
                part2 = stroke[split:]
                
                # Violently displace second part
                displacement = intensity * 30
                part2_displaced = [(x + np.random.uniform(-displacement, displacement),
                                   y + np.random.uniform(-displacement, displacement))
                                  for x, y in part2]
                
                new_strokes.append(part1)
                new_strokes.append(part2_displaced)
            else:
                # Apply violent distortion
                new_stroke = []
                for i, (x, y) in enumerate(stroke):
                    # Sharp angular displacements
                    if i % 3 == 0:
                        spike_x = np.random.uniform(-1, 1) * intensity * 20
                        spike_y = np.random.uniform(-1, 1) * intensity * 20
                    else:
                        spike_x = spike_y = 0
                    
                    new_stroke.append((x + spike_x, y + spike_y))
                
                new_strokes.append(new_stroke)
        
        return new_strokes
    
    def _find_stillness(self, strokes: List, intensity: float) -> List:
        """Serenity finds centered stillness"""
        if not strokes:
            return strokes
        
        # Find center of mass
        all_points = [p for stroke in strokes for p in stroke]
        if not all_points:
            return strokes
        
        center_x = np.mean([p[0] for p in all_points])
        center_y = np.mean([p[1] for p in all_points])
        
        new_strokes = []
        for stroke in strokes:
            new_stroke = []
            for x, y in stroke:
                # Gently pull toward center of stillness
                dx = (center_x - x) * intensity * 0.1
                dy = (center_y - y) * intensity * 0.1
                
                # Reduce variations
                new_x = x + dx
                new_y = y + dy
                
                new_stroke.append((new_x, new_y))
            
            # Simplify by removing some points
            if intensity > 0.5 and len(new_stroke) > 10:
                step = int(1 + intensity * 2)
                new_stroke = new_stroke[::step]
            
            new_strokes.append(new_stroke)
        
        return new_strokes
    
    # Temporal Flow Transformations
    
    def _fragment_time(self, strokes: List, depth: float) -> List:
        """Fragment temporal continuity"""
        new_strokes = []
        
        for stroke in strokes:
            if len(stroke) < 4:
                new_strokes.append(stroke)
                continue
            
            # Break into fragments
            fragment_size = max(2, int(len(stroke) * (1 - depth)))
            i = 0
            
            while i < len(stroke):
                fragment = stroke[i:i + fragment_size]
                if fragment:
                    new_strokes.append(fragment)
                i += fragment_size + int(depth * 5)  # Skip some points
        
        return new_strokes
    
    def _slow_time(self, strokes: List, depth: float) -> List:
        """Slow and heavy temporal flow"""
        new_strokes = []
        
        for stroke in strokes:
            # Reduce point density to show time slowing
            if len(stroke) > 3:
                step = 1 + int(depth * 3)
                new_stroke = stroke[::step]
                
                # Add temporal drag
                for i in range(1, len(new_stroke)):
                    prev_x, prev_y = new_stroke[i-1]
                    curr_x, curr_y = new_stroke[i]
                    
                    # Points drag toward previous position
                    new_stroke[i] = (
                        curr_x * (1 - depth * 0.3) + prev_x * depth * 0.3,
                        curr_y * (1 - depth * 0.3) + prev_y * depth * 0.3
                    )
                
                new_strokes.append(new_stroke)
            else:
                new_strokes.append(stroke)
        
        return new_strokes
    
    def _accelerate_time(self, strokes: List, depth: float) -> List:
        """Accelerate temporal flow"""
        new_strokes = []
        
        for stroke in strokes:
            if len(stroke) < 2:
                new_strokes.append(stroke)
                continue
            
            # Interpolate additional points for acceleration
            new_stroke = []
            for i in range(len(stroke) - 1):
                x1, y1 = stroke[i]
                x2, y2 = stroke[i + 1]
                
                new_stroke.append((x1, y1))
                
                # Add interpolated points
                num_interp = int(1 + depth * 3)
                for j in range(1, num_interp):
                    t = j / num_interp
                    interp_x = x1 * (1 - t) + x2 * t
                    interp_y = y1 * (1 - t) + y2 * t
                    
                    # Add acceleration distortion
                    accel = depth * 5 * np.sin(t * np.pi)
                    new_stroke.append((interp_x, interp_y + accel))
            
            new_stroke.append(stroke[-1])
            new_strokes.append(new_stroke)
        
        return new_strokes
    
    def _liquefy_time(self, strokes: List, depth: float) -> List:
        """Time becomes liquid, flowing"""
        new_strokes = []
        
        for stroke in strokes:
            new_stroke = []
            phase = np.random.random() * 2 * np.pi
            
            for i, (x, y) in enumerate(stroke):
                # Liquid wave motion
                t = i / max(len(stroke), 1)
                wave_x = depth * 10 * np.sin(t * 4 * np.pi + phase)
                wave_y = depth * 10 * np.cos(t * 3 * np.pi + phase)
                
                new_stroke.append((x + wave_x, y + wave_y))
            
            new_strokes.append(new_stroke)
        
        return new_strokes
    
    def _wave_time(self, strokes: List, depth: float) -> List:
        """Gentle temporal waves"""
        new_strokes = []
        
        for stroke in strokes:
            new_stroke = []
            
            for i, (x, y) in enumerate(stroke):
                # Gentle sine wave
                t = i / max(len(stroke), 1)
                wave = depth * 5 * np.sin(t * 2 * np.pi)
                
                new_stroke.append((x, y + wave))
            
            new_strokes.append(new_stroke)
        
        return new_strokes
    
    def _circular_time(self, strokes: List, depth: float) -> List:
        """Time returns in circles (nostalgia)"""
        new_strokes = []
        
        for stroke in strokes:
            if len(stroke) < 4:
                new_strokes.append(stroke)
                continue
            
            # Create circular echoes
            new_stroke = list(stroke)
            
            # Add partial echo from beginning
            echo_length = int(len(stroke) * depth * 0.3)
            if echo_length > 0:
                echo = stroke[:echo_length]
                # Fade and displace echo
                echo_displaced = [(x + depth * 20, y + depth * 10) for x, y in echo]
                new_strokes.append(echo_displaced)
            
            new_strokes.append(new_stroke)
        
        return new_strokes
    
    def _tangle_time(self, strokes: List, depth: float) -> List:
        """Time tangles and loops (confusion)"""
        if len(strokes) < 2:
            return strokes
        
        new_strokes = []
        
        for i, stroke in enumerate(strokes):
            # Sometimes swap with another stroke
            if np.random.random() < depth * 0.5 and i < len(strokes) - 1:
                # Swap segments with next stroke
                next_stroke = strokes[i + 1]
                
                if len(stroke) > 4 and len(next_stroke) > 4:
                    mid1 = len(stroke) // 2
                    mid2 = len(next_stroke) // 2
                    
                    # Create tangled version
                    tangled = stroke[:mid1] + next_stroke[mid2:]
                    new_strokes.append(tangled)
                else:
                    new_strokes.append(stroke)
            else:
                new_strokes.append(stroke)
        
        return new_strokes
    
    def _crystallize_time(self, strokes: List, depth: float) -> List:
        """Time crystallizes into clear moments"""
        new_strokes = []
        
        for stroke in strokes:
            # Select key moments
            if len(stroke) > 5:
                # Keep only significant points
                indices = [0]  # Always keep first
                
                for i in range(1, len(stroke) - 1):
                    prev = stroke[i - 1]
                    curr = stroke[i]
                    next = stroke[i + 1]
                    
                    # Check if this is a significant point (direction change)
                    v1 = (curr[0] - prev[0], curr[1] - prev[1])
                    v2 = (next[0] - curr[0], next[1] - curr[1])
                    
                    # Simple angle change detection
                    angle_change = abs(v1[0] * v2[1] - v1[1] * v2[0])
                    
                    if angle_change > depth * 10:
                        indices.append(i)
                
                indices.append(len(stroke) - 1)  # Always keep last
                
                new_stroke = [stroke[i] for i in indices]
                new_strokes.append(new_stroke)
            else:
                new_strokes.append(stroke)
        
        return new_strokes
    
    def _rupture_time(self, strokes: List, depth: float) -> List:
        """Time ruptures explosively"""
        new_strokes = []
        
        for stroke in strokes:
            if np.random.random() < depth and len(stroke) > 2:
                # Explosive rupture
                center = len(stroke) // 2
                
                # Before rupture
                before = stroke[:center]
                after = stroke[center:]
                
                # Explode after
                if after:
                    explosion_force = depth * 50
                    after_exploded = [
                        (x + np.random.uniform(-explosion_force, explosion_force),
                         y + np.random.uniform(-explosion_force, explosion_force))
                        for x, y in after
                    ]
                    
                    new_strokes.append(before)
                    new_strokes.append(after_exploded)
                else:
                    new_strokes.append(stroke)
            else:
                new_strokes.append(stroke)
        
        return new_strokes
    
    def _eternal_time(self, strokes: List, depth: float) -> List:
        """Time becomes eternal present"""
        # Simply return strokes with minimal change
        # The eternal now needs no transformation
        return strokes
    
    # Helper methods
    
    def _apply_coherence(self, strokes: List, coherence: float, intensity: float) -> List:
        """Apply spatial coherence level"""
        if coherence >= 0.9:
            return strokes  # High coherence, no change
        
        new_strokes = []
        disorder = (1 - coherence) * intensity
        
        for stroke in strokes:
            new_stroke = []
            for x, y in stroke:
                # Add disorder based on coherence
                noise_x = np.random.normal(0, disorder * 10)
                noise_y = np.random.normal(0, disorder * 10)
                
                new_stroke.append((x + noise_x, y + noise_y))
            
            new_strokes.append(new_stroke)
        
        return new_strokes
    
    def _apply_perceptual_style(self, strokes: List, style: str, intensity: float) -> List:
        """Apply specific perceptual style"""
        if style == "hypervigilant_scanning":
            # Quick, jerky movements
            return self._add_scanning_jitter(strokes, intensity)
        elif style == "downward_gaze":
            # Everything tends downward
            return self._add_downward_tendency(strokes, intensity)
        elif style == "panoramic_embrace":
            # Wide, sweeping movements
            return self._add_panoramic_sweep(strokes, intensity)
        elif style == "melting_forms":
            # Forms lose definition
            return self._melt_forms(strokes, intensity)
        elif style == "caressing_attention":
            # Gentle, caring traces
            return self._caress_forms(strokes, intensity)
        elif style == "golden_haze":
            # Soft, warm blur
            return self._add_golden_haze(strokes, intensity)
        elif style == "overlapping_doubles":
            # Double vision effect
            return self._create_doubles(strokes, intensity)
        elif style == "precise_focus":
            # Sharp, clear lines
            return self._sharpen_focus(strokes, intensity)
        elif style == "violent_gestures":
            # Aggressive marks
            return self._add_violent_gestures(strokes, intensity)
        elif style == "equal_presence":
            # Everything equally present
            return strokes  # No transformation needed
        
        return strokes
    
    def _add_scanning_jitter(self, strokes: List, intensity: float) -> List:
        """Add hypervigilant scanning pattern"""
        new_strokes = []
        
        for stroke in strokes:
            new_stroke = []
            for i, (x, y) in enumerate(stroke):
                # Rapid directional changes
                jitter_x = np.random.uniform(-1, 1) * intensity * 5
                jitter_y = np.random.uniform(-1, 1) * intensity * 5
                
                if i % 2 == 0:
                    jitter_x *= 2
                else:
                    jitter_y *= 2
                
                new_stroke.append((x + jitter_x, y + jitter_y))
            
            new_strokes.append(new_stroke)
        
        return new_strokes
    
    def _add_downward_tendency(self, strokes: List, intensity: float) -> List:
        """Add downward melancholic gaze"""
        new_strokes = []
        
        for stroke in strokes:
            new_stroke = []
            cumulative_drop = 0
            
            for x, y in stroke:
                cumulative_drop += intensity * 0.5
                new_stroke.append((x, y + cumulative_drop))
            
            new_strokes.append(new_stroke)
        
        return new_strokes
    
    def _add_panoramic_sweep(self, strokes: List, intensity: float) -> List:
        """Add panoramic sweeping motion"""
        new_strokes = []
        
        for i, stroke in enumerate(strokes):
            new_stroke = []
            sweep_phase = i * 0.5
            
            for j, (x, y) in enumerate(stroke):
                t = j / max(len(stroke), 1)
                sweep = intensity * 20 * np.sin(t * np.pi + sweep_phase)
                
                new_stroke.append((x + sweep, y))
            
            new_strokes.append(new_stroke)
        
        return new_strokes
    
    def _melt_forms(self, strokes: List, intensity: float) -> List:
        """Melt and dissolve forms"""
        new_strokes = []
        
        for stroke in strokes:
            new_stroke = []
            
            for i, (x, y) in enumerate(stroke):
                # Melting effect - points drift downward and spread
                melt_y = intensity * 10 * (i / max(len(stroke), 1))
                melt_x = np.random.normal(0, intensity * 5)
                
                new_stroke.append((x + melt_x, y + melt_y))
            
            new_strokes.append(new_stroke)
        
        return new_strokes
    
    def _caress_forms(self, strokes: List, intensity: float) -> List:
        """Gentle caressing attention"""
        new_strokes = []
        
        for stroke in strokes:
            if len(stroke) < 3:
                new_strokes.append(stroke)
                continue
            
            # Smooth with cubic interpolation feel
            new_stroke = []
            
            for i in range(len(stroke)):
                if i == 0 or i == len(stroke) - 1:
                    new_stroke.append(stroke[i])
                else:
                    prev = stroke[i - 1]
                    curr = stroke[i]
                    next = stroke[i + 1]
                    
                    # Weighted average for smoothing
                    smooth_x = (prev[0] + 2 * curr[0] + next[0]) / 4
                    smooth_y = (prev[1] + 2 * curr[1] + next[1]) / 4
                    
                    # Blend with original
                    x = curr[0] * (1 - intensity * 0.5) + smooth_x * intensity * 0.5
                    y = curr[1] * (1 - intensity * 0.5) + smooth_y * intensity * 0.5
                    
                    new_stroke.append((x, y))
            
            new_strokes.append(new_stroke)
        
        return new_strokes
    
    def _add_golden_haze(self, strokes: List, intensity: float) -> List:
        """Add nostalgic golden haze"""
        new_strokes = []
        
        for stroke in strokes:
            new_stroke = []
            
            for i, (x, y) in enumerate(stroke):
                # Soft sinusoidal drift
                t = i / max(len(stroke), 1)
                haze_x = intensity * 3 * np.sin(t * 2 * np.pi)
                haze_y = intensity * 3 * np.cos(t * 1.618 * np.pi)  # Golden ratio
                
                new_stroke.append((x + haze_x, y + haze_y))
            
            # Add echo stroke for haze effect
            if intensity > 0.5 and len(new_stroke) > 3:
                echo = [(x + 5, y + 5) for x, y in new_stroke[::2]]
                new_strokes.append(echo)
            
            new_strokes.append(new_stroke)
        
        return new_strokes
    
    def _create_doubles(self, strokes: List, intensity: float) -> List:
        """Create overlapping doubles (confusion)"""
        new_strokes = []
        
        for stroke in strokes:
            new_strokes.append(stroke)
            
            # Create displaced double
            if np.random.random() < intensity:
                offset_x = np.random.uniform(-20, 20) * intensity
                offset_y = np.random.uniform(-20, 20) * intensity
                
                double = [(x + offset_x, y + offset_y) for x, y in stroke]
                new_strokes.append(double)
        
        return new_strokes
    
    def _sharpen_focus(self, strokes: List, intensity: float) -> List:
        """Sharpen and clarify lines"""
        new_strokes = []
        
        for stroke in strokes:
            if len(stroke) < 2:
                new_strokes.append(stroke)
                continue
            
            # Remove redundant points
            new_stroke = [stroke[0]]
            
            for i in range(1, len(stroke) - 1):
                prev = new_stroke[-1]
                curr = stroke[i]
                next = stroke[i + 1]
                
                # Check if current point is necessary
                v1 = (curr[0] - prev[0], curr[1] - prev[1])
                v2 = (next[0] - curr[0], next[1] - curr[1])
                
                # Keep if direction changes significantly
                if abs(v1[0] - v2[0]) > 0.1 or abs(v1[1] - v2[1]) > 0.1:
                    new_stroke.append(curr)
            
            new_stroke.append(stroke[-1])
            new_strokes.append(new_stroke)
        
        return new_strokes
    
    def _add_violent_gestures(self, strokes: List, intensity: float) -> List:
        """Add violent, aggressive gestures"""
        new_strokes = []
        
        for stroke in strokes:
            # Randomly slash through
            if np.random.random() < intensity * 0.3:
                # Create violent slash
                if len(stroke) > 2:
                    start = stroke[0]
                    end = stroke[-1]
                    
                    # Violent straight line
                    slash = [start, end]
                    new_strokes.append(slash)
                    
                    # Broken original
                    for i in range(0, len(stroke), max(2, int(len(stroke) / 3))):
                        fragment = stroke[i:i+3]
                        if fragment:
                            # Violently displace
                            displaced = [(x + np.random.uniform(-30, 30) * intensity,
                                        y + np.random.uniform(-30, 30) * intensity)
                                       for x, y in fragment]
                            new_strokes.append(displaced)
            else:
                new_strokes.append(stroke)
        
        return new_strokes
    
    def get_narrative(self, emotion: str, intensity: float) -> Dict[str, str]:
        """Get phenomenological narrative for the transformation"""
        if emotion not in self.emotional_horizons:
            emotion = "confusion"
        
        horizon = self.emotional_horizons[emotion]
        
        return {
            "emotion": emotion,
            "intensity": intensity,
            "narrative": horizon["narrative"],
            "temporal_flow": horizon["temporal_flow"],
            "body_schema": horizon["body_schema"],
            "affective_tone": horizon["affective_tone"],
            "description": f"At {intensity:.0%} intensity, memory {horizon['narrative'].lower()}"
        }


# Compatibility layer for integration
def apply_phenomenological_transformation(strokes: List[List[Tuple[float, float]]], 
                                         emotion: str, 
                                         intensity: float = 0.7,
                                         time_hours: float = 0) -> List[List[Tuple[float, float]]]:
    """
    Compatibility wrapper for easy integration with time-based decay
    """
    engine = PhenomenologicalMemoryEngine()
    
    # Apply time-based decay to intensity
    # As time increases, the transformation should degrade
    decay_factor = max(0.1, 1.0 - (time_hours / 200))  # Gradual decay over time
    effective_intensity = intensity * decay_factor
    
    # For later stages, reduce stroke fidelity
    if time_hours > 24:
        # Apply memory degradation for week-old memories
        degraded_strokes = []
        for stroke in strokes:
            if len(stroke) > 2:
                # Keep fewer points as time passes
                keep_ratio = max(0.3, decay_factor)
                stride = max(1, int(1 / keep_ratio))
                degraded_stroke = stroke[::stride]
                if len(degraded_stroke) > 1:
                    degraded_strokes.append(degraded_stroke)
        strokes = degraded_strokes if degraded_strokes else strokes
    
    return engine.transform(strokes, emotion, effective_intensity)