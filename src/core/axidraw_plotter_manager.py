# axidraw_plotter_manager.py
"""
AxiDraw-based plotter manager for simultaneous batch plotting
Correct implementation: Pause stays in place, Stop returns to origin
"""
from __future__ import annotations
import threading, queue, time, json
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from pathlib import Path
import serial.tools.list_ports

# Try to import AxiDraw
AXIDRAW_AVAILABLE = False
axidraw = None

try:
    from pyaxidraw import axidraw
    AXIDRAW_AVAILABLE = True
    print("Using pyaxidraw package")
except ImportError:
    try:
        from axidraw_deps.axidrawinternal import axidraw
        AXIDRAW_AVAILABLE = True
        print("Using axidraw_deps from extensions")
    except ImportError:
        print("AxiDraw not available - running in simulation mode")

# ---------- Job model ----------
@dataclass
class BatchPlotJob:
    """Represents a batch of 4 SVG files to plot simultaneously"""
    job_id: str
    svg_files: List[Path]  # List of 4 SVG files (one per plotter)
    metadata: dict = field(default_factory=dict)

# ---------- AxiDraw Worker ----------
class AxiDrawWorker(threading.Thread):
    def __init__(self, plotter_id: int, port: str):
        super().__init__(daemon=True)
        self.plotter_id = plotter_id
        self.port = port
        self.jobs: queue.Queue[Tuple[Path, int]] = queue.Queue(maxsize=16)
        self._pause = threading.Event()
        self._stop = threading.Event()
        self._connected = False
        self._ad = None
        self._status = "disconnected"
        self._progress = 0
        self._total_polylines = 0
        self._current_polyline = 0
        self._was_pen_down = False  # Track pen state before pause
        self._current_stage = 0
        
    def connect(self):
        """Connect to AxiDraw plotter"""
        if not AXIDRAW_AVAILABLE:
            print(f"AxiDraw library not available for plotter {self.plotter_id}")
            return False
            
        try:
            self._ad = axidraw.AxiDraw()
            self._ad.interactive()
            
            # Configure connection
            self._ad.options.port = self.port
            self._ad.options.model = 2  # A3 size
            
            # Connect
            if self._ad.connect():
                # Configure plotting parameters
                self._ad.options.speed_pendown = 25  # 25% speed for drawing
                self._ad.options.speed_penup = 75    # 75% speed for travel
                self._ad.options.accel = 50          # 50% acceleration
                self._ad.options.pen_pos_up = 65     # Pen up position
                self._ad.options.pen_pos_down = 30   # Pen down position
                self._ad.options.const_speed = True  # Constant speed mode
                self._ad.update()  # ONLY call update() after setting options
                
                # Initial pen up
                self._ad.penup()
                
                self._connected = True
                self._status = "idle"
                print(f"Plotter {self.plotter_id} connected on {self.port}")
                return True
            else:
                print(f"Failed to connect to plotter {self.plotter_id} on {self.port}")
                return False
                
        except Exception as e:
            print(f"Error connecting plotter {self.plotter_id}: {e}")
            return False
    
    def enqueue(self, svg_file: Path, stage: int):
        """Add SVG file to plot queue"""
        self.jobs.put((svg_file, stage))
    
    def run(self):
        """Worker thread main loop"""
        while True:
            # Check if we should fully stop
            if self._stop.is_set() and self.jobs.empty() and self._status == "stopped":
                # Only exit if we've completed the stop sequence
                break
                
            try:
                svg_file, stage = self.jobs.get(timeout=0.25)
                self._current_stage = stage
                # Clear stop flag when starting a new job
                if self._stop.is_set() and self._status != "stopped":
                    self._stop.clear()
            except queue.Empty:
                continue
                
            # Check for stop before starting
            if self._stop.is_set():
                self.jobs.task_done()
                continue
                
            try:
                self._status = f"plotting:stage{stage}"
                self._plot_svg(svg_file)
                
                # Only return to origin if stopped, not if completed normally
                if self._stop.is_set():
                    if self._ad and self._connected:
                        try:
                            print(f"Plotter {self.plotter_id} returning to origin after stop...")
                            self._ad.penup()
                            time.sleep(0.2)  # Give pen time to lift
                            self._ad.moveto(0, 0)
                            time.sleep(0.1)  # Give time to reach origin
                            self._status = "stopped"
                            print(f"✓ Plotter {self.plotter_id} stopped and at origin (0,0)")
                        except Exception as e:
                            print(f"Error returning to origin: {e}")
                            self._status = "error"
                else:
                    # Normal completion - just lift pen, don't go to origin
                    if self._ad and self._connected:
                        try:
                            self._ad.penup()
                        except:
                            pass
                    self._status = "idle"
                    print(f"Plotter {self.plotter_id} completed stage {stage}")
                    
            except Exception as e:
                self._status = f"error:{e}"
                print(f"Plotter {self.plotter_id} error: {e}")
                # On error, ensure pen is up
                if self._ad and self._connected:
                    try:
                        self._ad.penup()
                    except:
                        pass
            finally:
                self.jobs.task_done()
        
        # Cleanup on thread exit
        self._cleanup()
    
    def _plot_svg(self, svg_file: Path):
        """Plot SVG file using AxiDraw"""
        if not self._connected or not self._ad:
            print(f"Plotter {self.plotter_id} not connected")
            return
            
        try:
            # Load and plot SVG
            from vector_streamer import load_polylines, layout_polylines_for_plotter
            
            # Load polylines from SVG
            polylines = load_polylines(svg_file)
            
            # Apply A3 layout with plotter coordinate system
            margin_mm = 10
            laid_out = layout_polylines_for_plotter(polylines, margin_mm)
            
            # Convert mm to inches for AxiDraw
            MM_TO_INCH = 1.0 / 25.4
            
            # Initialize progress tracking
            self._total_polylines = len(laid_out)
            self._current_polyline = 0
            self._progress = 0
            
            # Plot each polyline
            for i, polyline in enumerate(laid_out):
                # Check stop flag
                if self._stop.is_set():
                    print(f"Plotter {self.plotter_id} stopping mid-plot")
                    return
                    
                if not polyline:
                    continue
                
                self._current_polyline = i + 1
                self._progress = int((self._current_polyline / self._total_polylines) * 100) if self._total_polylines > 0 else 0
                    
                # Move to start with pen up
                first_point = polyline[0]
                self._ad.moveto(first_point[0] * MM_TO_INCH, first_point[1] * MM_TO_INCH)
                
                # Wait if paused before pen down
                while self._pause.is_set() and not self._stop.is_set():
                    time.sleep(0.1)
                
                if self._stop.is_set():
                    return
                
                # Pen down for drawing
                self._ad.pendown()
                
                # Draw the polyline
                for j, point in enumerate(polyline[1:]):
                    # Check for stop every few points
                    if j % 5 == 0 and self._stop.is_set():
                        self._ad.penup()
                        print(f"Plotter {self.plotter_id} stopping mid-polyline")
                        return
                    
                    # Check for pause
                    if self._pause.is_set():
                        # Just lift pen and wait - DON'T MOVE
                        self._ad.penup()
                        self._was_pen_down = True
                        self._status = "paused"
                        print(f"Plotter {self.plotter_id} paused at current position")
                        
                        # Wait for unpause
                        while self._pause.is_set() and not self._stop.is_set():
                            time.sleep(0.1)
                        
                        # If stopped during pause, exit
                        if self._stop.is_set():
                            return
                        
                        # Resume: pen down and continue
                        self._status = f"plotting:stage{self._current_stage}"
                        self._ad.pendown()
                        self._was_pen_down = False
                        print(f"Plotter {self.plotter_id} resumed")
                    
                    # Continue drawing
                    self._ad.lineto(point[0] * MM_TO_INCH, point[1] * MM_TO_INCH)
                
                # Pen up after polyline
                self._ad.penup()
            
            # Mark complete
            self._progress = 100
                
        except Exception as e:
            print(f"Error plotting on plotter {self.plotter_id}: {e}")
            if self._ad:
                try:
                    self._ad.penup()
                except:
                    pass
    
    def pause(self, on: bool):
        """Pause/resume plotting - just set/clear flag"""
        if on:
            self._pause.set()
            print(f"Plotter {self.plotter_id} pause requested")
        else:
            self._pause.clear()
            print(f"Plotter {self.plotter_id} resume requested")
    
    def stop(self):
        """Stop plotting - set flag and let plot loop handle origin return"""
        print(f"Plotter {self.plotter_id} STOP requested - will stop after current movement")
        
        # Set stop flag - the plotting loop will handle the rest
        self._stop.set()
        self._pause.clear()
        
        # Clear job queue
        while not self.jobs.empty():
            try:
                self.jobs.get_nowait()
                self.jobs.task_done()
            except:
                break
        
        # Don't try to move here - let the plot loop handle it
        # This avoids USB disconnect from interrupting active movements
        self._status = "stopping"
    
    def _cleanup(self):
        """Clean up on shutdown"""
        if self._ad and self._connected:
            try:
                self._ad.penup()
                self._ad.moveto(0, 0)
                try:
                    self._ad.disconnect()
                except AttributeError:
                    pass
                self._connected = False
                print(f"Plotter {self.plotter_id} cleaned up")
            except Exception as e:
                print(f"Error cleaning up plotter {self.plotter_id}: {e}")
    
    def status(self) -> dict:
        """Get current status of this plotter"""
        if self._status.startswith("plotting"):
            status_msg = f"{self._status} ({self._progress}%)"
        else:
            status_msg = self._status
            
        return {
            "plotter_id": self.plotter_id,
            "port": self.port,
            "status": status_msg,
            "progress": self._progress,
            "queue": self.jobs.qsize(),
            "connected": self._connected,
            "paused": self._pause.is_set(),
            "stopped": self._stop.is_set()
        }

# ---------- Batch Plotter Manager ----------
class BatchPlotterManager:
    def __init__(self):
        self.workers: List[AxiDrawWorker] = []
        self.detected_ports: List[str] = []
        self.batch_queue: queue.Queue[BatchPlotJob] = queue.Queue(maxsize=10)
        self.batch_thread: Optional[threading.Thread] = None
        self._stop_batch = threading.Event()
        
    def detect_plotters(self) -> List[str]:
        """Detect potential AxiDraw plotters"""
        ports = serial.tools.list_ports.comports()
        plotter_keywords = ['acm', 'usbmodem', 'usbserial', 'axidraw', 'idraw', 'eibotboard']
        potential_plotters = []
        
        for port in ports:
            port_str = str(port.device).lower()
            for keyword in plotter_keywords:
                if keyword in port_str:
                    potential_plotters.append(port.device)
                    break
        
        self.detected_ports = potential_plotters
        return potential_plotters
    
    def connect_plotters(self, ports: List[str]) -> List[str]:
        """Connect to 1-4 plotters for flexible batch plotting"""
        connected = []
        
        # Support 1 to 4 plotters
        ports_to_connect = ports[:4]  # Max 4 plotters
        
        # Disconnect existing workers
        self.disconnect_all()
        
        # Create and connect new workers
        for i, port in enumerate(ports_to_connect):
            worker = AxiDrawWorker(plotter_id=i+1, port=port)
            
            if worker.connect():
                worker.start()
                self.workers.append(worker)
                connected.append(port)
            else:
                print(f"Failed to connect to {port}")
        
        # Start batch processing thread if we have any plotters
        if self.workers and not self.batch_thread:
            self._stop_batch.clear()
            self.batch_thread = threading.Thread(target=self._batch_processor, daemon=True)
            self.batch_thread.start()
        
        return connected
    
    def enqueue_batch(self, svg_files: List[Path]) -> bool:
        """Enqueue SVG files for plotting (1-4 files, matched to available plotters)"""
        num_plotters = len(self.workers)
        num_files = len(svg_files)
        
        if num_plotters == 0:
            print("No plotters connected")
            return False
            
        if num_files > 4:
            print(f"Maximum 4 files supported, got {num_files}")
            return False
        
        # Allow flexible plotting: use min of files and plotters
        files_to_plot = svg_files[:num_plotters]
        
        job = BatchPlotJob(
            job_id=f"batch_{time.time()}",
            svg_files=files_to_plot
        )
        
        try:
            self.batch_queue.put(job, timeout=1)
            print(f"Enqueued {len(files_to_plot)} files to {num_plotters} plotter(s)")
            return True
        except queue.Full:
            print("Batch queue is full")
            return False
    
    def _batch_processor(self):
        """Process batch jobs"""
        while not self._stop_batch.is_set():
            try:
                job = self.batch_queue.get(timeout=0.5)
            except queue.Empty:
                continue
            
            print(f"Starting batch job {job.job_id}")
            
            # Distribute files to plotters
            for i, svg_file in enumerate(job.svg_files):
                if i < len(self.workers):
                    self.workers[i].enqueue(svg_file, i+1)
            
            # Wait for all plotters to finish
            for worker in self.workers:
                worker.jobs.join()
            
            print(f"Batch job {job.job_id} completed")
            self.batch_queue.task_done()
    
    def pause_all(self, on: bool):
        """Pause/resume all plotters (pen up, stay in place)"""
        action = "Pausing" if on else "Resuming"
        print(f"\n=== {action} all plotters ===")
        for worker in self.workers:
            worker.pause(on)
        print(f"=== All plotters {action.lower()}d ===\n")
    
    def stop_all(self):
        """Stop all plotters and return to origin"""
        print("\n=== EMERGENCY STOP - All plotters returning to origin ===")
        
        # Stop all workers and ensure they go to origin
        for i, worker in enumerate(self.workers, 1):
            print(f"Stopping plotter {i} and returning to origin...")
            worker.stop()
        
        # Clear the batch queue
        while not self.batch_queue.empty():
            try:
                self.batch_queue.get_nowait()
            except:
                break
        
        # Give a moment for all plotters to return to origin
        time.sleep(0.5)
        
        print("=== All plotters stopped and at origin (0,0) ===\n")
    
    def disconnect_all(self):
        """Disconnect all plotters"""
        # Stop batch processor
        if self.batch_thread:
            self._stop_batch.set()
            self.batch_thread.join(timeout=2)
            self.batch_thread = None
        
        # Stop and cleanup workers
        for worker in self.workers:
            worker.stop()
            worker.join(timeout=2)
        
        self.workers.clear()
    
    def status(self) -> Dict:
        """Get status of all plotters"""
        return {
            "plotters": [w.status() for w in self.workers],
            "batch_queue": self.batch_queue.qsize(),
            "ready_for_batch": len(self.workers) > 0
        }
    
    def test_pattern(self):
        """Send A3 test pattern with 5 crosses to all plotters"""
        from vector_streamer import make_test_pattern_svg_for_plotter
        
        # Create test pattern
        test_svg = make_test_pattern_svg_for_plotter("A3", "portrait", 10)
        
        # Send to each plotter
        for i, worker in enumerate(self.workers):
            worker.enqueue(test_svg, 0)
            print(f"Test pattern sent to plotter {i+1}")

# Global manager instance
BATCH_PLOTTERS = BatchPlotterManager()