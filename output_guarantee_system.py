"""
Output Guarantee System for REPLICATIO_memoria
-----------------------------------------------
Ensures meaningful output at every stage while maintaining
the honest purity of memory transformation.

Core Principles:
1. Every stage must produce visible output
2. Empty or near-empty outputs are unacceptable
3. The protocol's honesty is preserved through minimum trace guarantees
4. Memory never completely disappears - it transforms

Author: MCSK + Claude
"""

import numpy as np
from typing import List, Tuple, Dict, Any
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)

@dataclass
class StageGuarantees:
    """Minimum guarantees for each temporal stage"""
    min_strokes: int
    min_points_per_stroke: int
    trace_preservation_ratio: float
    ghost_stroke_probability: float
    memory_echo_strength: float

# Define guarantees for each time stage
STAGE_GUARANTEES = {
    0: StageGuarantees(  # Immediate (0 hours)
        min_strokes=3,
        min_points_per_stroke=10,
        trace_preservation_ratio=0.9,  # 90% preserved
        ghost_stroke_probability=0.1,
        memory_echo_strength=1.0
    ),
    6: StageGuarantees(  # 6 hours
        min_strokes=3,
        min_points_per_stroke=8,
        trace_preservation_ratio=0.7,  # 70% preserved
        ghost_stroke_probability=0.2,
        memory_echo_strength=0.8
    ),
    24: StageGuarantees(  # 1 day
        min_strokes=2,
        min_points_per_stroke=6,
        trace_preservation_ratio=0.5,  # 50% preserved
        ghost_stroke_probability=0.3,
        memory_echo_strength=0.6
    ),
    168: StageGuarantees(  # 1 week
        min_strokes=2,
        min_points_per_stroke=5,
        trace_preservation_ratio=0.3,  # 30% preserved
        ghost_stroke_probability=0.5,
        memory_echo_strength=0.4
    )
}

class OutputGuaranteeSystem:
    """
    Ensures every stage produces meaningful output
    """
    
    def __init__(self):
        self.trace_memory = {}  # Store original traces
        
    def guarantee_output(self, 
                        strokes: List[List[Tuple[float, float]]], 
                        time_hours: float,
                        emotion: str,
                        original_strokes: List[List[Tuple[float, float]]] = None) -> List[List[Tuple[float, float]]]:
        """
        Ensure output meets minimum requirements for the stage
        
        Args:
            strokes: Current transformed strokes
            time_hours: Time since memory formation
            emotion: Current emotion
            original_strokes: Original input strokes for reference
            
        Returns:
            Guaranteed strokes that meet minimum requirements
        """
        
        # Get stage guarantees
        if time_hours <= 0:
            guarantees = STAGE_GUARANTEES[0]
        elif time_hours <= 6:
            guarantees = STAGE_GUARANTEES[6]
        elif time_hours <= 24:
            guarantees = STAGE_GUARANTEES[24]
        else:
            guarantees = STAGE_GUARANTEES[168]
        
        # Store original if first time
        if original_strokes and time_hours == 0:
            self.trace_memory[emotion] = original_strokes
        
        # Apply guarantees
        guaranteed_strokes = self._apply_guarantees(
            strokes, guarantees, emotion, time_hours
        )
        
        return guaranteed_strokes
    
    def _apply_guarantees(self, 
                         strokes: List[List[Tuple[float, float]]], 
                         guarantees: StageGuarantees,
                         emotion: str,
                         time_hours: float) -> List[List[Tuple[float, float]]]:
        """
        Apply specific guarantees to ensure meaningful output
        """
        
        result = []
        
        # 1. Ensure minimum number of strokes
        valid_strokes = [s for s in strokes if len(s) >= 2]
        
        if len(valid_strokes) < guarantees.min_strokes:
            # Add ghost strokes from memory
            result = self._add_ghost_strokes(
                valid_strokes, guarantees, emotion
            )
        else:
            result = valid_strokes
        
        # 2. Ensure minimum points per stroke
        result = self._ensure_minimum_points(result, guarantees)
        
        # 3. Add memory echoes if too sparse
        if self._is_too_sparse(result):
            result = self._add_memory_echoes(
                result, guarantees, emotion, time_hours
            )
        
        # 4. Apply trace preservation
        result = self._preserve_essential_traces(
            result, guarantees, emotion
        )
        
        return result
    
    def _add_ghost_strokes(self, 
                          strokes: List[List[Tuple[float, float]]], 
                          guarantees: StageGuarantees,
                          emotion: str) -> List[List[Tuple[float, float]]]:
        """
        Add ghost strokes from memory when too few strokes exist
        """
        result = list(strokes)
        
        # Get original traces if available
        original = self.trace_memory.get(emotion, [])
        if not original and strokes:
            # Use existing strokes as reference
            original = strokes
        
        while len(result) < guarantees.min_strokes and original:
            # Select a random original stroke to ghost
            ghost_source = original[np.random.randint(0, len(original))]
            
            if len(ghost_source) < 3:
                continue
            
            # Create ghost version
            ghost = []
            for i, point in enumerate(ghost_source):
                if np.random.random() < guarantees.ghost_stroke_probability:
                    # Add drift to ghost points
                    drift_x = np.random.normal(0, 10 * (1 - guarantees.memory_echo_strength))
                    drift_y = np.random.normal(0, 10 * (1 - guarantees.memory_echo_strength))
                    ghost.append((
                        point[0] + drift_x,
                        point[1] + drift_y
                    ))
            
            if len(ghost) >= guarantees.min_points_per_stroke:
                result.append(ghost)
        
        return result
    
    def _ensure_minimum_points(self, 
                               strokes: List[List[Tuple[float, float]]], 
                               guarantees: StageGuarantees) -> List[List[Tuple[float, float]]]:
        """
        Ensure each stroke has minimum points
        """
        result = []
        
        for stroke in strokes:
            if len(stroke) < guarantees.min_points_per_stroke and len(stroke) >= 2:
                # Interpolate to add points
                enhanced = self._interpolate_stroke(
                    stroke, guarantees.min_points_per_stroke
                )
                result.append(enhanced)
            else:
                result.append(stroke)
        
        return result
    
    def _interpolate_stroke(self, 
                           stroke: List[Tuple[float, float]], 
                           min_points: int) -> List[Tuple[float, float]]:
        """
        Interpolate stroke to have minimum points
        """
        if len(stroke) >= min_points:
            return stroke
        
        # Use numpy for smooth interpolation
        points = np.array(stroke)
        
        # Create parameter t for original points
        t_orig = np.linspace(0, 1, len(points))
        
        # Create new parameter for interpolated points
        t_new = np.linspace(0, 1, min_points)
        
        # Interpolate x and y separately
        x_interp = np.interp(t_new, t_orig, points[:, 0])
        y_interp = np.interp(t_new, t_orig, points[:, 1])
        
        # Add slight wobble to maintain organic feel
        wobble = np.random.normal(0, 0.5, (min_points, 2))
        
        result = []
        for i in range(min_points):
            result.append((
                x_interp[i] + wobble[i, 0],
                y_interp[i] + wobble[i, 1]
            ))
        
        return result
    
    def _is_too_sparse(self, strokes: List[List[Tuple[float, float]]]) -> bool:
        """
        Check if output is too sparse
        """
        total_points = sum(len(s) for s in strokes)
        return total_points < 20  # Threshold for sparsity
    
    def _add_memory_echoes(self, 
                          strokes: List[List[Tuple[float, float]]], 
                          guarantees: StageGuarantees,
                          emotion: str,
                          time_hours: float) -> List[List[Tuple[float, float]]]:
        """
        Add faint memory echoes to prevent emptiness
        """
        result = list(strokes)
        
        # Create echoes based on existing strokes
        for stroke in strokes[:2]:  # Echo first two strokes
            if len(stroke) < 3:
                continue
            
            echo = []
            # Create fragmented echo
            for i in range(0, len(stroke), 3):  # Sample every 3rd point
                if i < len(stroke):
                    point = stroke[i]
                    # Apply time-based decay to echo
                    decay = np.exp(-time_hours / 168)  # Exponential decay
                    offset = 20 * (1 - decay)
                    
                    echo.append((
                        point[0] + offset,
                        point[1] + offset * 0.5
                    ))
            
            if len(echo) >= 3:
                result.append(echo)
        
        return result
    
    def _preserve_essential_traces(self, 
                                   strokes: List[List[Tuple[float, float]]], 
                                   guarantees: StageGuarantees,
                                   emotion: str) -> List[List[Tuple[float, float]]]:
        """
        Preserve essential traces based on preservation ratio
        """
        if not strokes:
            return strokes
        
        # Get original for comparison
        original = self.trace_memory.get(emotion, strokes)
        
        # Calculate how many points to preserve
        total_original_points = sum(len(s) for s in original)
        target_preserved = int(total_original_points * guarantees.trace_preservation_ratio)
        current_points = sum(len(s) for s in strokes)
        
        if current_points < target_preserved:
            # Need to add more preserved traces
            result = list(strokes)
            
            # Add traces from original
            for orig_stroke in original:
                if current_points >= target_preserved:
                    break
                
                # Create preserved trace
                preserved = []
                sample_rate = max(1, len(orig_stroke) // 10)  # Sample 10 points max
                
                for i in range(0, len(orig_stroke), sample_rate):
                    if i < len(orig_stroke):
                        point = orig_stroke[i]
                        # Add slight modification to show time passage
                        preserved.append((
                            point[0] + np.random.normal(0, 2),
                            point[1] + np.random.normal(0, 2)
                        ))
                        current_points += 1
                
                if len(preserved) >= 3:
                    result.append(preserved)
            
            return result
        
        return strokes

# Global instance
OUTPUT_GUARANTOR = OutputGuaranteeSystem()

def enforce_output_guarantees(strokes: List[List[Tuple[float, float]]], 
                             time_hours: float,
                             emotion: str,
                             original_strokes: List[List[Tuple[float, float]]] = None) -> List[List[Tuple[float, float]]]:
    """
    Main entry point for output guarantee enforcement
    
    This ensures every stage produces meaningful output while
    preserving the artistic integrity of memory transformation.
    """
    return OUTPUT_GUARANTOR.guarantee_output(
        strokes, time_hours, emotion, original_strokes
    )

# Stage-specific rules that maintain protocol purity
class ProtocolPurityRules:
    """
    Rules that maintain the honest purity of the protocol
    while ensuring output
    """
    
    @staticmethod
    def get_stage_character(time_hours: float) -> Dict[str, Any]:
        """
        Define the character of each stage
        """
        if time_hours <= 0:
            return {
                'name': 'Immediate Recall',
                'character': 'Sharp, detailed, slightly trembling with emotion',
                'preservation': 'Nearly complete with emotional distortion',
                'additions': 'Emotional amplification, slight tremor'
            }
        elif time_hours <= 6:
            return {
                'name': 'Short-term Consolidation',
                'character': 'Softening edges, beginning fragmentation',
                'preservation': 'Core structure intact, details fading',
                'additions': 'Memory echoes, emotional residue'
            }
        elif time_hours <= 24:
            return {
                'name': 'Day-old Memory',
                'character': 'Significant gaps, but emotional core remains',
                'preservation': 'Essential gestures, emotional peaks',
                'additions': 'Ghost traces, confabulated connections'
            }
        else:
            return {
                'name': 'Week-old Trace',
                'character': 'Fragments floating in space',
                'preservation': 'Only the most significant marks',
                'additions': 'Dream-like reconstructions, false memories'
            }
    
    @staticmethod
    def validate_stage_output(strokes: List[List[Tuple[float, float]]], 
                             time_hours: float) -> Tuple[bool, str]:
        """
        Validate that output matches stage character
        """
        character = ProtocolPurityRules.get_stage_character(time_hours)
        
        total_points = sum(len(s) for s in strokes)
        num_strokes = len(strokes)
        
        # Stage-specific validation
        if time_hours <= 0:
            # Immediate should be rich
            if total_points < 30:
                return False, "Immediate recall too sparse"
            if num_strokes < 2:
                return False, "Immediate recall needs multiple strokes"
        
        elif time_hours <= 6:
            # 6 hours should show degradation but maintain structure
            if total_points < 20:
                return False, "6-hour memory too degraded"
            if num_strokes < 2:
                return False, "6-hour memory needs visible structure"
        
        elif time_hours <= 24:
            # 1 day should have gaps but emotional core
            if total_points < 15:
                return False, "Day-old memory too empty"
            if num_strokes < 1:
                return False, "Day-old memory needs at least one trace"
        
        else:
            # 1 week should have fragments
            if total_points < 10:
                return False, "Week-old memory completely lost"
            if num_strokes < 1:
                return False, "Week-old memory needs ghost traces"
        
        return True, f"Valid {character['name']}"

if __name__ == "__main__":
    # Test the guarantee system
    print("Testing Output Guarantee System")
    print("=" * 50)
    
    # Create test strokes that degrade
    test_strokes = [
        [(i*10, 100 + 20*np.sin(i*0.3)) for i in range(20)],
        [(i*10, 200) for i in range(15)]
    ]
    
    for hours in [0, 6, 24, 168]:
        # Simulate degradation
        degraded = []
        for stroke in test_strokes:
            if np.random.random() < (1 - hours/200):  # Increasing loss
                # Keep only some points
                keep_ratio = max(0.1, 1 - hours/200)
                indices = np.random.choice(
                    len(stroke), 
                    int(len(stroke) * keep_ratio),
                    replace=False
                )
                degraded_stroke = [stroke[i] for i in sorted(indices)]
                if len(degraded_stroke) >= 2:
                    degraded.append(degraded_stroke)
        
        # Apply guarantees
        guaranteed = enforce_output_guarantees(
            degraded, hours, "test_emotion", test_strokes
        )
        
        # Validate
        valid, message = ProtocolPurityRules.validate_stage_output(
            guaranteed, hours
        )
        
        print(f"\nTime: {hours}h")
        print(f"  Input: {len(degraded)} strokes, {sum(len(s) for s in degraded)} points")
        print(f"  Output: {len(guaranteed)} strokes, {sum(len(s) for s in guaranteed)} points")
        print(f"  Validation: {message}")
        print(f"  Character: {ProtocolPurityRules.get_stage_character(hours)['character']}")