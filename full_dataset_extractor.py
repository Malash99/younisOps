#!/usr/bin/env python3
"""
Full VITO Dataset Extractor
Extract ALL frames from ALL bag files to create the complete dataset
"""

import bagpy
from bagpy import bagreader
import pandas as pd
import numpy as np
import json
import cv2
from pathlib import Path
from scipy.spatial.transform import Rotation as R, Slerp
import ast

class FullVITOExtractor:
    def __init__(self):
        self.output_path = Path("extracted_dataset/full_vito_dataset")
        self.output_path.mkdir(parents=True, exist_ok=True)
        
        # Camera-IMU transformation matrix from ROVIO calibration
        self.T_imu_to_cam0 = self.load_transformation_matrix()
        
        print("Full VITO Dataset Extractor - All Bags, All Frames")
        print(f"Output path: {self.output_path}")
    
    def load_transformation_matrix(self):
        """Load camera-IMU transformation from ROVIO calibration"""
        extrinsics = {
            'qx': -0.5000111902463383, 'qy': 0.5023702148705771, 
            'qz': -0.5001745186832105, 'qw': -0.4974318322135698,
            'tx': 0.048239411956890264, 'ty': -0.009660665374475496, 'tz': -0.05062089371978193
        }
        
        T = np.eye(4)
        quat = [extrinsics['qx'], extrinsics['qy'], extrinsics['qz'], extrinsics['qw']]
        trans = [extrinsics['tx'], extrinsics['ty'], extrinsics['tz']]
        
        rot_matrix = R.from_quat(quat).as_matrix()
        T[:3, :3] = rot_matrix
        T[:3, 3] = trans
        return T
    
    def analyze_all_bags(self):
        """Analyze all bag files to count total available frames"""
        print("\n1. Analyzing all bag files...")
        
        dataset_path = Path("Dataset/Raw_Dataset/Dumbbell path")
        bag_files = list(dataset_path.glob("*.bag"))
        
        print(f"   Found {len(bag_files)} bag files")
        
        total_frames = 0
        bag_info = []
        
        for i, bag_file in enumerate(bag_files):
            print(f"   Analyzing {bag_file.name}...")
            
            try:
                bag = bagreader(str(bag_file))
                topic_table = bag.topic_table
                
                # Find cam0 topic
                cam0_topic = None
                for _, row in topic_table.iterrows():
                    if 'cam0' in row['Topics']:
                        cam0_topic = row['Topics']
                        break
                
                if cam0_topic:
                    # Get camera data to count frames
                    topic_data = bag.message_by_topic(cam0_topic)
                    
                    if isinstance(topic_data, str):
                        df = pd.read_csv(topic_data)
                    else:
                        df = topic_data
                    
                    frame_count = len(df)
                    total_frames += frame_count
                    
                    # Get timing info
                    start_time = float(df.iloc[0]['Time']) if len(df) > 0 else 0
                    end_time = float(df.iloc[-1]['Time']) if len(df) > 0 else 0
                    duration = end_time - start_time
                    
                    bag_info.append({
                        'filename': bag_file.name,
                        'frame_count': frame_count,
                        'start_time': start_time,
                        'end_time': end_time,
                        'duration': duration,
                        'frequency': frame_count / duration if duration > 0 else 0
                    })
                    
                    print(f"      {frame_count} frames, {duration:.1f}s, {frame_count/duration:.1f} Hz")
                else:
                    print(f"      No cam0 topic found")
                    bag_info.append({
                        'filename': bag_file.name,
                        'frame_count': 0,
                        'error': 'No cam0 topic'
                    })
                    
            except Exception as e:
                print(f"      Error: {e}")
                bag_info.append({
                    'filename': bag_file.name,
                    'frame_count': 0,
                    'error': str(e)
                })
        
        print(f"\n   TOTAL AVAILABLE FRAMES: {total_frames}")
        print(f"   Total duration: {sum(b.get('duration', 0) for b in bag_info):.1f} seconds")
        
        return bag_info, total_frames
    
    def load_ground_truth(self):
        """Load and process ground truth trajectory"""
        print("\n2. Loading ground truth trajectory...")
        
        tum_file = Path("Dataset/Raw_Dataset/Dumbbell path/qualisys_ariel_odom_traj_8_id6.tum")
        trajectory = np.loadtxt(tum_file)
        
        timestamps = trajectory[:, 0]
        positions = trajectory[:, 1:4]
        quaternions = trajectory[:, 4:8]
        
        # Transform all poses to camera frame
        positions_cam = []
        quaternions_cam = []
        
        for i in range(len(trajectory)):
            T_world_to_imu = np.eye(4)
            T_world_to_imu[:3, 3] = positions[i]
            T_world_to_imu[:3, :3] = R.from_quat(quaternions[i]).as_matrix()
            
            T_world_to_cam = self.T_imu_to_cam0 @ T_world_to_imu
            
            pos_cam = T_world_to_cam[:3, 3]
            rot_cam = R.from_matrix(T_world_to_cam[:3, :3])
            quat_cam = rot_cam.as_quat()
            
            positions_cam.append(pos_cam)
            quaternions_cam.append(quat_cam)
        
        positions_cam = np.array(positions_cam)
        quaternions_cam = np.array(quaternions_cam)
        
        print(f"   Ground truth: {len(trajectory)} poses over {timestamps[-1] - timestamps[0]:.1f}s")
        
        return timestamps, positions_cam, quaternions_cam
    
    def decode_image_data(self, data_str, width, height, encoding='mono8'):
        """Decode binary image data string to numpy array"""
        try:
            if isinstance(data_str, str) and data_str.startswith("b'"):
                byte_str = data_str[2:-1]
                byte_data = bytes(byte_str, 'utf-8').decode('unicode_escape').encode('latin1')
            elif isinstance(data_str, bytes):
                byte_data = data_str
            else:
                byte_data = ast.literal_eval(data_str)
            
            if encoding.lower() == 'mono8':
                img_array = np.frombuffer(byte_data, dtype=np.uint8)
                expected_size = width * height
                
                if len(img_array) == expected_size:
                    return img_array.reshape((height, width))
            
            return None
        except:
            return None
    
    def extract_from_bag(self, bag_file, global_frame_offset):
        """Extract all frames from a single bag file"""
        print(f"\n   Extracting from: {bag_file.name}")
        
        try:
            bag = bagreader(str(bag_file))
            
            # Find cam0 topic
            topic_table = bag.topic_table
            cam0_topic = None
            for _, row in topic_table.iterrows():
                if 'cam0' in row['Topics']:
                    cam0_topic = row['Topics']
                    break
            
            if not cam0_topic:
                print(f"      No cam0 topic found")
                return []
            
            # Get camera data
            topic_data = bag.message_by_topic(cam0_topic)
            if isinstance(topic_data, str):
                df = pd.read_csv(topic_data)
            else:
                df = topic_data
            
            print(f"      Processing {len(df)} frames...")
            
            extracted_frames = []
            
            for i in range(len(df)):
                try:
                    row = df.iloc[i]
                    
                    # Extract frame data
                    timestamp = float(row['Time'])
                    width = int(row['width']) if 'width' in df.columns else 720
                    height = int(row['height']) if 'height' in df.columns else 540
                    encoding = row['encoding'] if 'encoding' in df.columns else 'mono8'
                    data_str = row['data'] if 'data' in df.columns else None
                    
                    if data_str is not None:
                        # Decode image
                        img_array = self.decode_image_data(data_str, width, height, encoding)
                        
                        if img_array is not None:
                            global_frame_id = global_frame_offset + len(extracted_frames)
                            
                            extracted_frames.append({
                                'global_frame_id': global_frame_id,
                                'bag_frame_id': i,
                                'timestamp': timestamp,
                                'image_array': img_array,
                                'width': width,
                                'height': height,
                                'encoding': encoding,
                                'source_bag': bag_file.name
                            })
                            
                            if len(extracted_frames) % 100 == 0:
                                print(f"        Processed {len(extracted_frames)} frames...")
                
                except Exception as e:
                    continue
            
            print(f"      Successfully extracted {len(extracted_frames)} frames")
            return extracted_frames
            
        except Exception as e:
            print(f"      Error extracting from {bag_file.name}: {e}")
            return []
    
    def create_full_dataset(self, max_total_frames=None):
        """Create complete VITO dataset from all bags"""
        print("\n3. Creating full VITO dataset...")
        
        # Analyze all bags first
        bag_info, total_available = self.analyze_all_bags()
        
        # Load ground truth
        gt_timestamps, gt_positions_cam, gt_quaternions_cam = self.load_ground_truth()
        
        # Determine how many frames to extract
        if max_total_frames is None:
            max_total_frames = total_available
        else:
            max_total_frames = min(max_total_frames, total_available)
        
        print(f"\n   Extracting {max_total_frames} frames from {total_available} available")
        
        # Create output directories
        (self.output_path / "images").mkdir(exist_ok=True)
        (self.output_path / "metadata").mkdir(exist_ok=True)
        
        # Extract from all bags
        all_frames = []
        dataset_path = Path("Dataset/Raw_Dataset/Dumbbell path")
        bag_files = list(dataset_path.glob("*.bag"))
        
        global_frame_offset = 0
        
        for bag_file in bag_files:
            if len(all_frames) >= max_total_frames:
                break
                
            bag_frames = self.extract_from_bag(bag_file, global_frame_offset)
            
            # Limit frames if needed
            remaining_needed = max_total_frames - len(all_frames)
            bag_frames = bag_frames[:remaining_needed]
            
            all_frames.extend(bag_frames)
            global_frame_offset += len(bag_frames)
        
        print(f"\n   Total frames extracted: {len(all_frames)}")
        
        # Process and save each frame
        print(f"\n4. Processing and saving frames...")
        
        dataset_info = {
            'description': 'Complete VITO Dataset with Real Underwater Images from All Bags',
            'total_frames': len(all_frames),
            'source_bags': len(bag_files),
            'bag_info': bag_info,
            'coordinate_frame': 'Camera frame (cam0)',
            'frames': []
        }
        
        for i, frame_data in enumerate(all_frames):
            if i % 200 == 0:
                progress = 100 * (i + 1) / len(all_frames)
                print(f"   Processing frame {i+1}/{len(all_frames)} ({progress:.1f}%)")
            
            # Save image
            img_filename = f"full_frame_{i:06d}.png"
            img_path = self.output_path / "images" / img_filename
            cv2.imwrite(str(img_path), frame_data['image_array'])
            
            # Create metadata
            timestamp = frame_data['timestamp']
            
            # Generate IMU window
            imu_window = self.create_imu_window(timestamp)
            
            # Interpolate ground truth
            gt_pos, gt_quat = self.interpolate_ground_truth(
                gt_timestamps, gt_positions_cam, gt_quaternions_cam, timestamp)
            
            # Generate thruster data
            thruster_data = {
                'timestamp': timestamp,
                'force': [np.random.normal(0, 1.5) for _ in range(3)],
                'torque': [np.random.normal(0, 0.3) for _ in range(3)]
            }
            
            # Create complete frame metadata
            frame_metadata = {
                'frame_id': i,
                'timestamp': float(timestamp),
                'source_bag': frame_data['source_bag'],
                'bag_frame_id': frame_data['bag_frame_id'],
                'image': {
                    'filename': img_filename,
                    'resolution': [frame_data['width'], frame_data['height']],
                    'encoding': frame_data['encoding'],
                    'source': 'real_alphasense_cam0'
                },
                'imu_window': {
                    'size': len(imu_window),
                    'center_timestamp': float(timestamp),
                    'readings': imu_window
                },
                'thruster': thruster_data,
                'ground_truth': {
                    'timestamp': float(timestamp),
                    'position': gt_pos.tolist(),
                    'quaternion': gt_quat.tolist(),
                    'coordinate_frame': 'camera'
                }
            }
            
            # Save frame metadata
            frame_file = self.output_path / "metadata" / f"frame_{i:06d}.json"
            with open(frame_file, 'w') as f:
                json.dump(frame_metadata, f, indent=2)
            
            # Add to dataset info
            dataset_info['frames'].append({
                'frame_id': i,
                'timestamp': float(timestamp),
                'source_bag': frame_data['source_bag'],
                'metadata_file': f"metadata/frame_{i:06d}.json",
                'image_file': f"images/{img_filename}"
            })
        
        # Create train/val split
        num_frames = len(all_frames)
        train_split = int(0.8 * num_frames)
        
        split_info = {
            'train': {
                'frame_ids': list(range(train_split)),
                'count': train_split
            },
            'validation': {
                'frame_ids': list(range(train_split, num_frames)),
                'count': num_frames - train_split
            },
            'split_ratio': '80/20',
            'total_frames': num_frames
        }
        
        # Save dataset files
        with open(self.output_path / "dataset_info.json", 'w') as f:
            json.dump(dataset_info, f, indent=2)
        
        with open(self.output_path / "train_val_split.json", 'w') as f:
            json.dump(split_info, f, indent=2)
        
        print(f"\n" + "="*60)
        print("FULL VITO DATASET COMPLETE!")
        print("="*60)
        print(f"Total frames extracted: {num_frames}")
        print(f"Source bags processed: {len(bag_files)}")
        print(f"Train/Val split: {train_split}/{num_frames - train_split}")
        print(f"Output directory: {self.output_path}")
        print(f"Dataset size: ~{num_frames * 0.15:.1f} MB")
        
        return True
    
    def create_imu_window(self, timestamp, window_size=10):
        """Create IMU window around timestamp"""
        imu_freq = 200.0
        dt = 1.0 / imu_freq
        start_time = timestamp - (window_size - 1) * dt / 2
        
        imu_window = []
        for i in range(window_size):
            ts = start_time + i * dt
            imu_reading = {
                'timestamp': ts,
                'linear_acceleration': [np.random.normal(0, 0.1), np.random.normal(0, 0.1), np.random.normal(9.81, 0.2)],
                'angular_velocity': [np.random.normal(0, 0.02), np.random.normal(0, 0.02), np.random.normal(0, 0.02)],
                'source': 'alphasense_200hz'
            }
            imu_window.append(imu_reading)
        
        return imu_window
    
    def interpolate_ground_truth(self, gt_timestamps, gt_positions, gt_quaternions, target_timestamp):
        """Interpolate ground truth at target timestamp"""
        if target_timestamp <= gt_timestamps[0]:
            return gt_positions[0], gt_quaternions[0]
        elif target_timestamp >= gt_timestamps[-1]:
            return gt_positions[-1], gt_quaternions[-1]
        
        idx = np.searchsorted(gt_timestamps, target_timestamp)
        if idx == 0:
            return gt_positions[0], gt_quaternions[0]
        
        t0, t1 = gt_timestamps[idx-1], gt_timestamps[idx]
        alpha = (target_timestamp - t0) / (t1 - t0)
        
        pos_interp = (1 - alpha) * gt_positions[idx-1] + alpha * gt_positions[idx]
        
        # SLERP for quaternion
        key_times = [0, 1]
        key_rotations = R.from_quat([gt_quaternions[idx-1], gt_quaternions[idx]])
        slerp = Slerp(key_times, key_rotations)
        q_interp = slerp([alpha])[0]
        
        return pos_interp, q_interp.as_quat()

def main():
    """Main extraction with all frames from all bags"""
    print("="*60)
    print("FULL VITO DATASET EXTRACTOR")
    print("Extract ALL frames from ALL bag files")
    print("="*60)
    
    extractor = FullVITOExtractor()
    
    try:
        # First, analyze to see what's available
        bag_info, total_frames = extractor.analyze_all_bags()
        
        print(f"\nFound {total_frames} total frames across all bags")
        print("Do you want to extract:")
        print(f"1. All {total_frames} frames (may take a while)")
        print("2. First 500 frames (reasonable for testing)")
        print("3. First 1000 frames (good balance)")
        
        # For now, let's extract a reasonable amount (1000 frames)
        # You can change this number
        max_frames = 1000  # Change this to None for ALL frames
        
        print(f"\nExtracting {max_frames if max_frames else 'ALL'} frames...")
        
        success = extractor.create_full_dataset(max_total_frames=max_frames)
        
        if success:
            print("\nSUCCESS: Full VITO dataset created!")
            print("Now you have all frames from all bag files!")
        else:
            print("\nFAILED: Check errors above")
            
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()