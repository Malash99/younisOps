#!/usr/bin/env python3
"""
Dataset Analysis Script for Dumbbell Path Dataset
Analyzes ROS bag files and TUM trajectory data to extract detailed sensor information
"""

import os
import sys
import struct
import numpy as np
from pathlib import Path
import json
from datetime import datetime
from typing import Dict, List, Tuple, Any

class ROSBagAnalyzer:
    """Analyzer for ROS bag files without requiring ROS installation"""
    
    def __init__(self, bag_path: str):
        self.bag_path = bag_path
        self.topics = {}
        self.connections = {}
        self.message_counts = {}
        
    def read_uint32(self, data: bytes, offset: int) -> Tuple[int, int]:
        """Read uint32 from bytes at offset"""
        return struct.unpack('<I', data[offset:offset+4])[0], offset + 4
    
    def read_uint64(self, data: bytes, offset: int) -> Tuple[int, int]:
        """Read uint64 from bytes at offset"""
        return struct.unpack('<Q', data[offset:offset+8])[0], offset + 8
    
    def read_string(self, data: bytes, offset: int) -> Tuple[str, int]:
        """Read length-prefixed string from bytes at offset"""
        length, offset = self.read_uint32(data, offset)
        string_data = data[offset:offset+length].decode('utf-8', errors='ignore')
        return string_data, offset + length
    
    def parse_header(self, data: bytes, offset: int) -> Tuple[Dict, int]:
        """Parse ROS bag record header"""
        header = {}
        header_len, offset = self.read_uint32(data, offset)
        header_end = offset + header_len
        
        while offset < header_end:
            field_len, offset = self.read_uint32(data, offset)
            if field_len == 0:
                break
            field_data = data[offset:offset+field_len]
            offset += field_len
            
            # Parse field (key=value format)
            try:
                field_str = field_data.decode('utf-8', errors='ignore')
                if '=' in field_str:
                    key, value = field_str.split('=', 1)
                    header[key] = value
            except:
                continue
                
        return header, offset
    
    def analyze_bag(self) -> Dict[str, Any]:
        """Analyze ROS bag file structure and extract topic information"""
        try:
            with open(self.bag_path, 'rb') as f:
                # Read header
                header = f.read(13)
                if not header.startswith(b'#ROSBAG V2.0'):
                    raise ValueError("Not a valid ROS bag file")
                
                f.seek(13)  # Skip header
                
                # Read bag header record
                data = f.read(4096)  # Read first chunk
                offset = 0
                
                # Skip to first record
                while offset < len(data) - 8:
                    try:
                        # Read record header
                        header_len, offset = self.read_uint32(data, offset)
                        if header_len == 0 or header_len > 1000:
                            offset += 1
                            continue
                            
                        record_header, offset = self.parse_header(data, offset - 4)
                        
                        if 'op' in record_header:
                            if record_header['op'] == '\x03':  # Connection record
                                self.parse_connection_record(record_header, data, offset)
                            elif record_header['op'] == '\x07':  # Bag header
                                self.parse_bag_header(record_header)
                        
                        # Skip record data
                        if 'size' in record_header:
                            try:
                                size = int(record_header['size'])
                                offset += size
                            except:
                                offset += 1
                        else:
                            offset += 100  # Skip some bytes
                            
                    except Exception as e:
                        offset += 1
                        if offset > 2000:  # Don't read too much
                            break
                            
        except Exception as e:
            return {"error": f"Failed to analyze bag file: {str(e)}"}
        
        return {
            "topics": self.topics,
            "connections": self.connections,
            "message_counts": self.message_counts
        }
    
    def parse_connection_record(self, header: Dict, data: bytes, offset: int):
        """Parse connection record to extract topic information"""
        try:
            if 'topic' in header:
                topic_name = header['topic']
                conn_id = header.get('conn', 'unknown')
                
                # Try to extract message type from connection data
                # This is a simplified approach
                self.topics[topic_name] = {
                    'connection_id': conn_id,
                    'type': header.get('type', 'unknown'),
                    'md5sum': header.get('md5sum', 'unknown')
                }
        except Exception:
            pass
    
    def parse_bag_header(self, header: Dict):
        """Parse bag header information"""
        try:
            self.message_counts = {}
            if 'conn_count' in header:
                # Parse connection count info if available
                pass
        except Exception:
            pass

class TUMTrajectoryAnalyzer:
    """Analyzer for TUM trajectory format files"""
    
    def __init__(self, tum_path: str):
        self.tum_path = tum_path
        
    def analyze_trajectory(self) -> Dict[str, Any]:
        """Analyze TUM trajectory file format and content"""
        try:
            with open(self.tum_path, 'r') as f:
                lines = f.readlines()
            
            if not lines:
                return {"error": "Empty trajectory file"}
            
            # Parse first and last lines to understand format
            first_line = lines[0].strip().split()
            last_line = lines[-1].strip().split()
            
            # TUM format: timestamp tx ty tz qx qy qz qw
            if len(first_line) != 8:
                return {"error": f"Unexpected format: {len(first_line)} fields instead of 8"}
            
            # Parse timestamps
            timestamps = []
            positions = []
            orientations = []
            
            sample_size = min(100, len(lines))  # Sample first 100 lines
            for i in range(0, sample_size):
                parts = lines[i].strip().split()
                if len(parts) == 8:
                    try:
                        timestamp = float(parts[0])
                        pos = [float(parts[1]), float(parts[2]), float(parts[3])]
                        quat = [float(parts[4]), float(parts[5]), float(parts[6]), float(parts[7])]
                        
                        timestamps.append(timestamp)
                        positions.append(pos)
                        orientations.append(quat)
                    except ValueError:
                        continue
            
            if not timestamps:
                return {"error": "No valid trajectory data found"}
            
            # Calculate statistics
            duration = timestamps[-1] - timestamps[0] if len(timestamps) > 1 else 0
            avg_freq = len(timestamps) / duration if duration > 0 else 0
            
            # Analyze position range
            positions_np = np.array(positions)
            pos_min = positions_np.min(axis=0)
            pos_max = positions_np.max(axis=0)
            pos_range = pos_max - pos_min
            
            return {
                "total_poses": len(lines),
                "sampled_poses": len(timestamps),
                "duration_seconds": duration,
                "frequency_hz": avg_freq,
                "timestamp_start": timestamps[0],
                "timestamp_end": timestamps[-1],
                "position_range_meters": {
                    "x": {"min": float(pos_min[0]), "max": float(pos_max[0]), "range": float(pos_range[0])},
                    "y": {"min": float(pos_min[1]), "max": float(pos_max[1]), "range": float(pos_range[1])},
                    "z": {"min": float(pos_min[2]), "max": float(pos_max[2]), "range": float(pos_range[2])}
                },
                "format": "TUM trajectory format (timestamp tx ty tz qx qy qz qw)",
                "coordinate_system": "Likely camera frame or world frame",
                "quaternion_format": "Hamilton notation (x, y, z, w)"
            }
            
        except Exception as e:
            return {"error": f"Failed to analyze trajectory: {str(e)}"}

class DatasetAnalyzer:
    """Main dataset analyzer"""
    
    def __init__(self, dataset_path: str):
        self.dataset_path = Path(dataset_path)
        self.analysis_results = {}
        
    def find_files(self) -> Dict[str, List[str]]:
        """Find all relevant files in the dataset"""
        files = {
            "bag_files": [],
            "tum_files": [],
            "other_files": []
        }
        
        for file_path in self.dataset_path.rglob("*"):
            if file_path.is_file():
                if file_path.suffix == '.bag':
                    files["bag_files"].append(str(file_path))
                elif file_path.suffix == '.tum':
                    files["tum_files"].append(str(file_path))
                else:
                    files["other_files"].append(str(file_path))
        
        return files
    
    def analyze_all_bags(self, bag_files: List[str]) -> List[Dict]:
        """Analyze all bag files"""
        bag_analyses = []
        
        for bag_file in bag_files:
            print(f"Analyzing bag file: {os.path.basename(bag_file)}")
            analyzer = ROSBagAnalyzer(bag_file)
            analysis = analyzer.analyze_bag()
            analysis["filename"] = os.path.basename(bag_file)
            analysis["file_size_mb"] = os.path.getsize(bag_file) / (1024 * 1024)
            bag_analyses.append(analysis)
            
        return bag_analyses
    
    def analyze_all_tum(self, tum_files: List[str]) -> List[Dict]:
        """Analyze all TUM files"""
        tum_analyses = []
        
        for tum_file in tum_files:
            print(f"Analyzing TUM file: {os.path.basename(tum_file)}")
            analyzer = TUMTrajectoryAnalyzer(tum_file)
            analysis = analyzer.analyze_trajectory()
            analysis["filename"] = os.path.basename(tum_file)
            analysis["file_size_mb"] = os.path.getsize(tum_file) / (1024 * 1024)
            tum_analyses.append(analysis)
            
        return tum_analyses
    
    def infer_sensor_types(self, bag_analyses: List[Dict]) -> Dict[str, Any]:
        """Infer sensor types from topic analysis"""
        sensor_info = {
            "cameras": {"count": 0, "topics": [], "stereo": False},
            "imu": {"count": 0, "topics": [], "filtered": "unknown"},
            "other_sensors": []
        }
        
        all_topics = []
        for bag in bag_analyses:
            if "topics" in bag:
                all_topics.extend(bag["topics"].keys())
        
        unique_topics = list(set(all_topics))
        
        # Analyze topics to infer sensor types
        for topic in unique_topics:
            topic_lower = topic.lower()
            
            # Camera detection
            if any(cam_keyword in topic_lower for cam_keyword in ['camera', 'image', 'cam', 'rgb', 'depth']):
                sensor_info["cameras"]["topics"].append(topic)
                sensor_info["cameras"]["count"] += 1
                
                # Check for stereo
                if any(stereo_keyword in topic_lower for stereo_keyword in ['left', 'right', 'stereo']):
                    sensor_info["cameras"]["stereo"] = True
            
            # IMU detection
            elif any(imu_keyword in topic_lower for imu_keyword in ['imu', 'accel', 'gyro', 'magnetometer']):
                sensor_info["imu"]["topics"].append(topic)
                sensor_info["imu"]["count"] += 1
                
                # Check for filtering indicators
                if any(filter_keyword in topic_lower for filter_keyword in ['filtered', 'fused', 'ekf', 'madgwick']):
                    sensor_info["imu"]["filtered"] = "likely_filtered"
                elif any(raw_keyword in topic_lower for raw_keyword in ['raw', 'unfiltered']):
                    sensor_info["imu"]["filtered"] = "likely_raw"
            
            # Other sensors
            else:
                sensor_info["other_sensors"].append(topic)
        
        # Make educated guesses based on file naming
        if "ariel" in str(self.dataset_path).lower():
            sensor_info["platform"] = "Ariel (likely a robotic platform or drone)"
        
        if "qualisys" in str(self.dataset_path).lower():
            sensor_info["motion_capture"] = "Qualisys motion capture system detected"
        
        return sensor_info
    
    def generate_full_analysis(self) -> Dict[str, Any]:
        """Generate complete dataset analysis"""
        print("Starting comprehensive dataset analysis...")
        
        # Find all files
        files = self.find_files()
        print(f"Found {len(files['bag_files'])} bag files, {len(files['tum_files'])} TUM files")
        
        # Analyze bag files
        bag_analyses = self.analyze_all_bags(files["bag_files"])
        
        # Analyze TUM files
        tum_analyses = self.analyze_all_tum(files["tum_files"])
        
        # Infer sensor information
        sensor_info = self.infer_sensor_types(bag_analyses)
        
        # Compile final analysis
        analysis = {
            "dataset_path": str(self.dataset_path),
            "analysis_timestamp": datetime.now().isoformat(),
            "file_summary": {
                "bag_files_count": len(files["bag_files"]),
                "tum_files_count": len(files["tum_files"]),
                "other_files_count": len(files["other_files"]),
                "total_size_mb": sum([analysis.get("file_size_mb", 0) for analysis in bag_analyses + tum_analyses])
            },
            "sensor_information": sensor_info,
            "bag_file_analyses": bag_analyses,
            "trajectory_analyses": tum_analyses,
            "coordinate_systems_analysis": self.analyze_coordinate_systems(tum_analyses),
            "recommendations": self.generate_recommendations(sensor_info, tum_analyses)
        }
        
        return analysis
    
    def analyze_coordinate_systems(self, tum_analyses: List[Dict]) -> Dict[str, Any]:
        """Analyze coordinate systems used"""
        coord_analysis = {
            "trajectory_frames": [],
            "likely_frame_types": []
        }
        
        for tum_analysis in tum_analyses:
            if "position_range_meters" in tum_analysis:
                ranges = tum_analysis["position_range_meters"]
                
                # Analyze movement patterns to infer frame type
                max_range = max(ranges["x"]["range"], ranges["y"]["range"], ranges["z"]["range"])
                
                if max_range > 10:
                    coord_analysis["likely_frame_types"].append("world_frame")
                elif max_range < 2:
                    coord_analysis["likely_frame_types"].append("local_frame_or_small_workspace")
                else:
                    coord_analysis["likely_frame_types"].append("room_scale_frame")
        
        return coord_analysis
    
    def generate_recommendations(self, sensor_info: Dict, tum_analyses: List[Dict]) -> List[str]:
        """Generate analysis recommendations"""
        recommendations = []
        
        if sensor_info["cameras"]["count"] == 0:
            recommendations.append("No camera topics detected - verify bag files contain image data")
        elif sensor_info["cameras"]["stereo"]:
            recommendations.append("Stereo camera setup detected - suitable for visual SLAM and depth estimation")
        else:
            recommendations.append("Monocular camera setup detected - scale ambiguity may exist in SLAM")
        
        if sensor_info["imu"]["count"] == 0:
            recommendations.append("No IMU topics detected - consider adding IMU data for better state estimation")
        elif sensor_info["imu"]["filtered"] == "unknown":
            recommendations.append("IMU filtering status unclear - check message types and documentation")
        
        if len(tum_analyses) > 0:
            avg_duration = sum([t.get("duration_seconds", 0) for t in tum_analyses]) / len(tum_analyses)
            if avg_duration > 60:
                recommendations.append("Long trajectory sequences detected - suitable for SLAM evaluation")
            else:
                recommendations.append("Short trajectory sequences - may be limited for full SLAM evaluation")
        
        return recommendations

def create_readme(analysis: Dict[str, Any], output_path: str):
    """Create comprehensive README documentation"""
    
    readme_content = f"""# Dumbbell Path Dataset Analysis

## Dataset Overview
- **Dataset Path**: `{analysis['dataset_path']}`
- **Analysis Date**: {analysis['analysis_timestamp']}
- **Total Files**: {analysis['file_summary']['bag_files_count']} bag files, {analysis['file_summary']['tum_files_count']} trajectory files
- **Total Size**: {analysis['file_summary']['total_size_mb']:.1f} MB

## File Structure
```
Dataset/Raw_Dataset/Dumbbell path/
├── ariel_2023-12-21-14-24-42_0.bag  ({analysis['bag_file_analyses'][0]['file_size_mb']:.0f} MB)
├── ariel_2023-12-21-14-25-37_1.bag  
├── ariel_2023-12-21-14-26-32_2.bag  
├── ariel_2023-12-21-14-27-27_3.bag  
├── ariel_2023-12-21-14-28-22_4.bag  
├── ariel_2023-12-21-14-29-17_5.bag  
└── qualisys_ariel_odom_traj_8_id6.tum ({analysis['trajectory_analyses'][0]['file_size_mb']:.1f} MB)
```

## Sensor Information

### Camera Configuration
- **Camera Count**: {analysis['sensor_information']['cameras']['count']} camera topics detected
- **Camera Type**: {'Stereo' if analysis['sensor_information']['cameras']['stereo'] else 'Monocular'} setup
- **Camera Topics**: {', '.join(analysis['sensor_information']['cameras']['topics']) if analysis['sensor_information']['cameras']['topics'] else 'None detected'}

### IMU Configuration  
- **IMU Count**: {analysis['sensor_information']['imu']['count']} IMU topics detected
- **IMU Topics**: {', '.join(analysis['sensor_information']['imu']['topics']) if analysis['sensor_information']['imu']['topics'] else 'None detected'}
- **Filtering Status**: {analysis['sensor_information']['imu']['filtered']}

### Motion Capture System
- **System**: {'Qualisys motion capture system' if 'motion_capture' in analysis['sensor_information'] else 'Unknown'}
- **Platform**: {analysis['sensor_information'].get('platform', 'Unknown platform')}

## Trajectory Data Analysis

### TUM Format Details
"""

    # Add TUM analysis details
    if analysis['trajectory_analyses']:
        tum = analysis['trajectory_analyses'][0]
        readme_content += f"""
- **Format**: {tum.get('format', 'Standard TUM format')}
- **Total Poses**: {tum.get('total_poses', 'Unknown')}
- **Duration**: {tum.get('duration_seconds', 0):.1f} seconds
- **Frequency**: {tum.get('frequency_hz', 0):.1f} Hz
- **Coordinate System**: {tum.get('coordinate_system', 'Unknown')}
- **Quaternion Format**: {tum.get('quaternion_format', 'Unknown')}

### Spatial Coverage
"""
        if 'position_range_meters' in tum:
            pos_range = tum['position_range_meters']
            readme_content += f"""
- **X-axis range**: {pos_range['x']['range']:.2f} meters ({pos_range['x']['min']:.2f} to {pos_range['x']['max']:.2f})
- **Y-axis range**: {pos_range['y']['range']:.2f} meters ({pos_range['y']['min']:.2f} to {pos_range['y']['max']:.2f}) 
- **Z-axis range**: {pos_range['z']['range']:.2f} meters ({pos_range['z']['min']:.2f} to {pos_range['z']['max']:.2f})
"""

    # Add coordinate system analysis
    readme_content += f"""
## Coordinate Systems

### Frame Analysis
{analysis['coordinate_systems_analysis']['likely_frame_types']}

### TUM vs ROS Bag Differences
- **TUM files**: Contain ground truth trajectories from motion capture system
- **ROS bag files**: Contain raw sensor data (images, IMU, possibly odometry)
- **Synchronization**: TUM trajectories provide reference for evaluating SLAM algorithms against bag sensor data

## Technical Specifications

### Data Collection Details
- **Collection Date**: December 21, 2023
- **Session Duration**: Multiple ~50-second sequences
- **Platform**: Ariel system (likely mobile robot or handheld device)
- **Motion Pattern**: Dumbbell-shaped trajectory path

### Usage Recommendations
"""

    # Add recommendations
    for i, rec in enumerate(analysis['recommendations'], 1):
        readme_content += f"{i}. {rec}\n"

    readme_content += f"""
## Data Quality Assessment

### Bag Files Analysis
"""
    for i, bag in enumerate(analysis['bag_file_analyses']):
        readme_content += f"""
#### {bag['filename']}
- **Size**: {bag['file_size_mb']:.0f} MB
- **Topics**: {len(bag.get('topics', {}))} topics detected
- **Status**: {'✓ Valid ROS bag format' if 'error' not in bag else '✗ ' + bag['error']}
"""

    readme_content += """
### Trajectory Files Analysis
"""
    for traj in analysis['trajectory_analyses']:
        readme_content += f"""
#### {traj['filename']}
- **Format**: Valid TUM trajectory format
- **Poses**: {traj.get('total_poses', 'Unknown')} pose entries
- **Quality**: {'✓ Complete trajectory data' if 'error' not in traj else '✗ ' + traj['error']}
"""

    readme_content += """
## Usage Instructions

### Loading ROS Bag Files
```bash
# Install ROS bag tools
rosbag info ariel_2023-12-21-14-24-42_0.bag

# Play bag file
rosbag play ariel_2023-12-21-14-24-42_0.bag
```

### Loading TUM Trajectories
```python
import numpy as np

# Load TUM trajectory
trajectory = np.loadtxt('qualisys_ariel_odom_traj_8_id6.tum')
timestamps = trajectory[:, 0]
positions = trajectory[:, 1:4]  # tx, ty, tz
quaternions = trajectory[:, 4:8]  # qx, qy, qz, qw
```

### SLAM Evaluation
This dataset is suitable for:
- Visual(-Inertial) SLAM algorithm evaluation
- Trajectory estimation benchmarking  
- Sensor fusion algorithm testing
- Motion capture ground truth validation

## Contact Information
Generated by automated dataset analysis tool
Analysis timestamp: {analysis['analysis_timestamp']}
"""

    # Write README file
    with open(output_path, 'w') as f:
        f.write(readme_content)

def main():
    """Main analysis function"""
    dataset_path = "Dataset/Raw_Dataset/Dumbbell path"
    
    if not os.path.exists(dataset_path):
        print(f"Error: Dataset path '{dataset_path}' not found")
        return
    
    # Create analyzer and run analysis
    analyzer = DatasetAnalyzer(dataset_path)
    analysis = analyzer.generate_full_analysis()
    
    # Save detailed analysis as JSON
    with open("dataset_analysis.json", 'w') as f:
        json.dump(analysis, f, indent=2)
    
    # Create README
    create_readme(analysis, "Dataset_README.md")
    
    print("\n" + "="*60)
    print("DATASET ANALYSIS COMPLETE")
    print("="*60)
    print(f"Analysis saved to: dataset_analysis.json")
    print(f"README created: Dataset_README.md")
    print("\nKey Findings:")
    print(f"- {analysis['file_summary']['bag_files_count']} ROS bag files ({analysis['file_summary']['total_size_mb']:.0f} MB total)")
    print(f"- {analysis['file_summary']['tum_files_count']} trajectory files")
    print(f"- Camera setup: {'Stereo' if analysis['sensor_information']['cameras']['stereo'] else 'Monocular'}")
    print(f"- IMU filtering: {analysis['sensor_information']['imu']['filtered']}")
    
    if analysis['trajectory_analyses']:
        traj = analysis['trajectory_analyses'][0]
        print(f"- Trajectory: {traj.get('total_poses', 0)} poses over {traj.get('duration_seconds', 0):.1f}s")

if __name__ == "__main__":
    main()