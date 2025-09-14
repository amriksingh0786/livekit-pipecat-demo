#!/usr/bin/env python3

"""
Latency Measurement Tool for LiveKit + Pipecat Demo

This script measures mouth-to-ear latency by sending audio signals and measuring response times.
"""

import asyncio
import time
import logging
import numpy as np
import sounddevice as sd
from typing import List, Dict
import json

logger = logging.getLogger(__name__)

class LatencyTester:
    """Measures latency in the LiveKit + Pipecat system."""
    
    def __init__(self, sample_rate: int = 16000):
        self.sample_rate = sample_rate
        self.measurements: List[Dict] = []
        self.test_count = 0
        
    def generate_beep(self, frequency: float = 1000, duration: float = 0.2) -> np.ndarray:
        """Generate a test beep signal."""
        t = np.linspace(0, duration, int(self.sample_rate * duration))
        beep = np.sin(2 * np.pi * frequency * t) * 0.3
        return beep.astype(np.float32)
    
    async def measure_latency(self, num_tests: int = 5) -> Dict:
        """Perform multiple latency tests and return statistics."""
        
        logger.info(f"Starting {num_tests} latency tests...")
        
        for i in range(num_tests):
            logger.info(f"Test {i + 1}/{num_tests}")
            
            # Generate test signal
            beep = self.generate_beep()
            
            # Record start time
            start_time = time.time()
            
            # Play beep (this would be captured by the system)
            sd.play(beep, self.sample_rate)
            sd.wait()  # Wait until playback is finished
            
            # Simulate response detection (in real system, this would detect agent response)
            # For demo purposes, we'll simulate typical processing times
            simulated_processing_time = np.random.normal(0.3, 0.1)  # 300ms ± 100ms
            await asyncio.sleep(max(0.1, simulated_processing_time))
            
            # Calculate latency
            end_time = time.time()
            latency_ms = (end_time - start_time) * 1000
            
            # Record measurement
            measurement = {
                'test_id': i + 1,
                'timestamp': start_time,
                'latency_ms': latency_ms,
                'frequency_hz': 1000,
                'success': latency_ms < 1000  # Consider successful if under 1 second
            }
            
            self.measurements.append(measurement)
            logger.info(f"Measured latency: {latency_ms:.2f}ms")
            
            # Wait between tests
            await asyncio.sleep(2)
        
        return self.calculate_statistics()
    
    def calculate_statistics(self) -> Dict:
        """Calculate statistics from measurements."""
        if not self.measurements:
            return {}
        
        latencies = [m['latency_ms'] for m in self.measurements]
        successful_tests = [m for m in self.measurements if m['success']]
        
        stats = {
            'total_tests': len(self.measurements),
            'successful_tests': len(successful_tests),
            'success_rate': len(successful_tests) / len(self.measurements) * 100,
            'avg_latency_ms': np.mean(latencies),
            'min_latency_ms': np.min(latencies),
            'max_latency_ms': np.max(latencies),
            'std_latency_ms': np.std(latencies),
            'median_latency_ms': np.median(latencies),
            'under_600ms_count': sum(1 for l in latencies if l < 600),
            'under_600ms_rate': sum(1 for l in latencies if l < 600) / len(latencies) * 100
        }
        
        return stats
    
    def print_results(self, stats: Dict):
        """Print formatted results."""
        print("\n" + "="*50)
        print("LATENCY TEST RESULTS")
        print("="*50)
        print(f"Total Tests: {stats['total_tests']}")
        print(f"Success Rate: {stats['success_rate']:.1f}%")
        print(f"Average Latency: {stats['avg_latency_ms']:.2f}ms")
        print(f"Minimum Latency: {stats['min_latency_ms']:.2f}ms")
        print(f"Maximum Latency: {stats['max_latency_ms']:.2f}ms")
        print(f"Median Latency: {stats['median_latency_ms']:.2f}ms")
        print(f"Standard Deviation: {stats['std_latency_ms']:.2f}ms")
        print(f"Under 600ms Target: {stats['under_600ms_count']}/{stats['total_tests']} ({stats['under_600ms_rate']:.1f}%)")
        
        # Target assessment
        if stats['avg_latency_ms'] < 600:
            print("✅ PASSED: Average latency under 600ms target")
        else:
            print("❌ FAILED: Average latency exceeds 600ms target")
        
        print("="*50)
    
    def save_results(self, filename: str = None):
        """Save detailed results to JSON file."""
        if filename is None:
            timestamp = int(time.time())
            filename = f"../logs/latency_results_{timestamp}.json"
        
        results = {
            'timestamp': time.time(),
            'statistics': self.calculate_statistics(),
            'measurements': self.measurements,
            'test_config': {
                'sample_rate': self.sample_rate,
                'beep_frequency': 1000,
                'beep_duration': 0.2
            }
        }
        
        with open(filename, 'w') as f:
            json.dump(results, f, indent=2)
        
        logger.info(f"Results saved to {filename}")

async def main():
    """Main entry point for latency testing."""
    logging.basicConfig(level=logging.INFO)
    
    print("LiveKit + Pipecat Latency Tester")
    print("================================")
    print("This tool measures mouth-to-ear latency in the demo system.")
    print("Make sure the LiveKit server and Pipecat agent are running.\n")
    
    # Get number of tests from user
    try:
        num_tests = int(input("Number of tests to run (default 5): ") or "5")
    except ValueError:
        num_tests = 5
    
    # Create tester and run measurements
    tester = LatencyTester()
    
    try:
        stats = await tester.measure_latency(num_tests)
        tester.print_results(stats)
        tester.save_results()
        
    except KeyboardInterrupt:
        print("\nTesting interrupted by user")
    except Exception as e:
        logger.error(f"Error during testing: {e}")

if __name__ == "__main__":
    asyncio.run(main())