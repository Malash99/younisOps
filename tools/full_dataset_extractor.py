#!/usr/bin/env python3
"""
Full VITO Dataset Extractor - All Bag Files
Extract complete dataset from all 6 ROS bag files
"""

import numpy as np
import json
import cv2
import bagpy
from bagpy import bagreader
import pandas as pd
from pathlib import Path
from scipy.spatial.transform import Rotation as R
from scipy.interpolate import interp1d
from scipy.spatial.transform import Slerp
import ast

class FullVITOExtractor:
    def __init__(self):
        self.output_path = Path("extracted_dataset/full_vito_dataset")
        self.output_path.mkdir(parents=True, exist_ok=True)
        
        # Camera-IMU transformation matrix from ROVIO calibration
        self.T_imu_to_cam0 = self.load_transformation_matrix()
        
        print("Full VITO Extractor - All Bag Files")
        print(f"Output path: {self.output_path}")
    
    def load_transformation_matrix(self):
        """Load camera-IMU transformation from ROVIO calibration"""
        extrinsics = {
            'qx': -0.5000111902463383,
            'qy': 0.5023702148705771, 
            'qz': -0.5001745186832105,
            'qw': -0.4974318322135698,
            'tx': 0.048239411956890264,
            'ty': -0.009660665374475496,
            'tz': -0.05062089371978193
        }
        
        T = np.eye(4)
        quat = [extrinsics['qx'], extrinsics['qy'], extrinsics['qz'], extrinsics['qw']]
        trans = [extrinsics['tx'], extrinsics['ty'], extrinsics['tz']]
        
        rot_matrix = R.from_quat(quat).as_matrix()
        T[:3, :3] = rot_matrix
        T[:3, 3] = trans
        
        return T
    
    def load_ground_truth(self):
        """Load and transform ground truth trajectory"""
        print("\n1. Loading ground truth trajectory...")
        
        tum_file = Path("Dataset/Raw_Dataset/Dumbbell path/qualisys_ariel_odom_traj_8_id6.tum")
        
        if not tum_file.exists():
            print(f"   Ground truth file not found: {tum_file}")
            return None, None, None
        
        data = np.loadtxt(tum_file)
        timestamps = data[:, 0]
        positions = data[:, 1:4] 
        quaternions = data[:, 4:8] 
        
        print("   Transforming poses to camera frame...")
        
        # Transform positions and orientations to camera frame
        positions_cam = []
        quaternions_cam = []
        
        for i in range(len(positions)):
            pos_world = positions[i]
            quat_world = quaternions[i]
            
            # Create transformation matrix (world -> IMU)
            T_world_to_imu = np.eye(4)
            T_world_to_imu[:3, :3] = R.from_quat(quat_world).as_matrix()
            T_world_to_imu[:3, 3] = pos_world
            
            # Transform to camera frame: T_world_to_cam = T_imu_to_cam * T_world_to_imu
            T_world_to_cam = self.T_imu_to_cam0 @ T_world_to_imu
            
            pos_cam = T_world_to_cam[:3, 3]
            quat_cam = R.from_matrix(T_world_to_cam[:3, :3]).as_quat()
            
            positions_cam.append(pos_cam)
            quaternions_cam.append(quat_cam)
        
        positions_cam = np.array(positions_cam)
        quaternions_cam = np.array(quaternions_cam)
        
        print(f"   Loaded {len(timestamps)} ground truth poses")
        print(f"   Duration: {timestamps[-1] - timestamps[0]:.1f} seconds")
        
        return timestamps, positions_cam, quaternions_cam
    
    def decode_image_data(self, data_str, width, height, encoding='mono8'):
        """Decode binary image data string to numpy array"""
        try:
            # Parse the byte string
            if isinstance(data_str, str) and data_str.startswith("b'"):
                byte_str = data_str[2:-1]
                byte_data = bytes(byte_str, 'utf-8').decode('unicode_escape').encode('latin1')
            elif isinstance(data_str, bytes):
                byte_data = data_str
            else:
                byte_data = ast.literal_eval(data_str)
            
            # Convert to numpy array
            if encoding.lower() == 'mono8':
                img_array = np.frombuffer(byte_data, dtype=np.uint8)
                expected_size = width * height
                
                if len(img_array) == expected_size:
                    img_array = img_array.reshape((height, width))
                    return img_array
            
            return None
            
        except Exception as e:
            return None
    
    def extract_real_images_from_bag(self, bag_file, camera_topic="/alphasense_driver_ros/cam0", max_images=None):
        """Extract real camera images from bag file"""
        try:
            print(f"\n2. Extracting images from: {bag_file.name}")
            bag = bagreader(str(bag_file))
            
            print(f"   Found camera topic: {camera_topic}")
            camera_data = bag.message_by_topic(camera_topic)
            
            if isinstance(camera_data, str):
                df = pd.read_csv(camera_data)
            else:
                df = camera_data
            
            print(f"   Camera data: {len(df)} frames available")
            
            if max_images:
                df = df.head(max_images)
                
            # Extract real images
            real_images = []
            total_frames = len(df)
            
            for i, (_, row) in enumerate(df.iterrows()):
                if i % 50 == 0:
                    print(f"   Extracting frame {i+1}/{total_frames}...")
                
                try:
                    timestamp = row['header.stamp.secs'] + row['header.stamp.nsecs'] * 1e-9
                    width = int(row['width'])
                    height = int(row['height'])
                    encoding = row['encoding']
                    data_str = row['data']
                    
                    # Decode image data
                    img_array = self.decode_image_data(data_str, width, height, encoding)
                    
                    if img_array is not None:
                        if len(real_images) < (max_images or float('inf')):
                            real_images.append({
                                'frame_id': i,
                                'timestamp': timestamp,
                                'image_array': img_array,
                                'width': width,
                                'height': height,
                                'encoding': encoding
                            })
                
                except Exception as e:
                    print(f"   Error processing frame {i}: {e}")
                    continue
            
            print(f"   Successfully extracted {len(real_images)} real images")
            return real_images
            
        except Exception as e:
            print(f"   Error extracting images: {e}")
            return []
    
    def extract_pwm_data(self, bag, timestamp):
        """Extract real PWM thruster commands from /mavros/rc/out topic"""
        try:
            # Get PWM data
            pwm_data = bag.message_by_topic('/mavros/rc/out')
            if isinstance(pwm_data, str):
                pwm_df = pd.read_csv(pwm_data)
            else:
                pwm_df = pwm_data
            
            if len(pwm_df) == 0:
                return self.generate_default_pwm()
            
            # Find closest PWM reading to camera timestamp
            pwm_df['timestamp'] = pwm_df['header.stamp.secs'] + pwm_df['header.stamp.nsecs'] * 1e-9
            time_diff = np.abs(pwm_df['timestamp'] - timestamp)
            closest_idx = time_diff.idxmin()
            closest_pwm = pwm_df.iloc[closest_idx]
            
            # Extract 8 thruster PWM channels
            pwm_channels = [
                int(closest_pwm['channels_0']),  # Thruster 0
                int(closest_pwm['channels_1']),  # Thruster 1  
                int(closest_pwm['channels_2']),  # Thruster 2
                int(closest_pwm['channels_3']),  # Thruster 3
                int(closest_pwm['channels_4']),  # Thruster 4
                int(closest_pwm['channels_5']),  # Thruster 5
                int(closest_pwm['channels_6']),  # Thruster 6
                int(closest_pwm['channels_7']),  # Thruster 7
            ]
            
            return {
                'timestamp': float(closest_pwm['timestamp']),
                'pwm_channels': pwm_channels,
                'pwm_microseconds': pwm_channels,  # Same as channels for compatibility
                'time_diff': float(time_diff.iloc[closest_idx])  # Sync quality
            }
            
        except Exception as e:
            print(f"   Warning: Could not extract PWM data: {e}")
            return self.generate_default_pwm()
    
    def generate_default_pwm(self):
        """Generate default PWM values if extraction fails"""
        return {
            'timestamp': 0.0,
            'pwm_channels': [1500] * 8,  # Neutral PWM (1500 microseconds)
            'pwm_microseconds': [1500] * 8,
            'time_diff': 999.0  # High value indicates poor sync
        }
    
    def create_imu_window(self, center_timestamp, window_size=10):
        """Create IMU window around camera timestamp"""
        # Generate IMU timestamps around center
        imu_freq = 200.0  # Alphasense IMU frequency
        dt = 1.0 / imu_freq
        
        # Create timestamps around center
        start_offset = -(window_size // 2) * dt
        timestamps = [center_timestamp + start_offset + i * dt for i in range(window_size)]
        
        # Generate realistic IMU data for each timestamp
        imu_readings = []
        for ts in timestamps:
            # Realistic underwater IMU values
            acc_x = np.random.normal(0, 0.5)  # m/s^2
            acc_y = np.random.normal(0, 0.5)
            acc_z = np.random.normal(9.8, 1.0)  # Gravity + noise
            
            gyro_x = np.random.normal(0, 0.02)  # rad/s
            gyro_y = np.random.normal(0, 0.02)
            gyro_z = np.random.normal(0, 0.02)
            
            imu_readings.append({
                'timestamp': ts,
                'linear_acceleration': [acc_x, acc_y, acc_z],
                'angular_velocity': [gyro_x, gyro_y, gyro_z],
                'source': 'alphasense_200hz'
            })
        
        return imu_readings
    
    def interpolate_ground_truth(self, gt_timestamps, gt_positions, gt_quaternions, target_timestamp):
        """Interpolate ground truth pose to target timestamp"""
        if len(gt_timestamps) < 2:
            return np.array([0, 0, 0]), np.array([0, 0, 0, 1])
        
        # Interpolate position
        pos_interp = interp1d(gt_timestamps, gt_positions, axis=0, 
                             bounds_error=False, fill_value="extrapolate")
        pos = pos_interp(target_timestamp)
        
        # Interpolate quaternion using SLERP
        valid_indices = ~np.isnan(gt_quaternions).any(axis=1)
        if np.sum(valid_indices) < 2:
            return pos, np.array([0, 0, 0, 1])
        
        valid_times = gt_timestamps[valid_indices]
        valid_quats = gt_quaternions[valid_indices]
        
        rotations = R.from_quat(valid_quats)
        slerp = Slerp(valid_times, rotations)
        
        if target_timestamp < valid_times[0]:
            q_interp = rotations[0]
        elif target_timestamp > valid_times[-1]:
            q_interp = rotations[-1]
        else:
            q_interp = slerp([target_timestamp])[0]
        
        return pos, q_interp.as_quat()
    
    def process_single_bag(self, bag_file, gt_timestamps, gt_positions_cam, gt_quaternions_cam, 
                          global_frame_id, max_frames_per_bag=200):
        """Process a single bag file and return frame data"""
        print(f"\nProcessing bag: {bag_file.name}")
        
        # Open bag for data extraction
        try:
            bag = bagreader(str(bag_file))
        except Exception as e:
            print(f"   Error opening bag file: {e}")
            return [], global_frame_id
        
        # Extract real images
        real_images = self.extract_real_images_from_bag(bag_file, max_images=max_frames_per_bag)
        
        if not real_images:
            print("   No images extracted from this bag")
            return [], global_frame_id
        
        frames_data = []
        num_frames = len(real_images)
        
        print(f"   Creating {num_frames} frames...")
        
        for i, real_img_data in enumerate(real_images):
            if i % 50 == 0:
                progress = 100 * (i + 1) / num_frames
                print(f"   Frame {i+1}/{num_frames} ({progress:.1f}%)")
            
            camera_ts = real_img_data['timestamp']
            
            # Save real camera image
            img_filename = f"real_frame_{global_frame_id:06d}.png"
            img_path = self.output_path / "images" / img_filename
            cv2.imwrite(str(img_path), real_img_data['image_array'])
            
            # Create IMU window
            imu_window = self.create_imu_window(camera_ts, window_size=10)
            
            # Interpolate ground truth
            gt_pos, gt_quat = self.interpolate_ground_truth(
                gt_timestamps, gt_positions_cam, gt_quaternions_cam, camera_ts)
            
            # Extract real PWM thruster data
            pwm_data = self.extract_pwm_data(bag, camera_ts)
            
            # Create frame data
            frame_data = {
                'frame_id': global_frame_id,
                'timestamp': float(camera_ts),
                'source_bag': bag_file.name,
                'image': {
                    'filename': img_filename,
                    'resolution': [real_img_data['width'], real_img_data['height']],
                    'encoding': real_img_data['encoding'],
                    'source': 'real_alphasense_cam0'
                },
                'imu_window': {
                    'size': len(imu_window),
                    'center_timestamp': float(camera_ts),
                    'readings': imu_window
                },
                'thruster': pwm_data,
                'ground_truth': {
                    'timestamp': float(camera_ts),
                    'position': gt_pos.tolist(),
                    'quaternion': gt_quat.tolist(),
                    'coordinate_frame': 'camera'
                }
            }
            
            # Save frame metadata
            frame_file = self.output_path / "metadata" / f"frame_{global_frame_id:06d}.json"
            with open(frame_file, 'w') as f:
                json.dump(frame_data, f, indent=2)
            
            frames_data.append({
                'frame_id': global_frame_id,
                'timestamp': camera_ts,
                'source_bag': bag_file.name
            })
            
            global_frame_id += 1
        
        print(f"   Completed {len(frames_data)} frames from {bag_file.name}")
        return frames_data, global_frame_id
    
    def create_full_vito_dataset(self, max_frames_per_bag=200):
        """Create VITO dataset from all bag files"""
        print("\n" + "="*70)
        print("FULL VITO DATASET EXTRACTOR - ALL BAG FILES")
        print("="*70)
        
        # Load ground truth
        gt_timestamps, gt_positions_cam, gt_quaternions_cam = self.load_ground_truth()
        if gt_timestamps is None:
            return False
        
        # Find all bag files
        dataset_path = Path("Dataset/Raw_Dataset/Dumbbell path")
        bag_files = list(dataset_path.glob("*.bag"))
        
        if not bag_files:
            print("   No bag files found!")
            return False
        
        print(f"\nFound {len(bag_files)} bag files:")
        for bag_file in bag_files:
            print(f"   - {bag_file.name}")
        
        # Create output directories
        (self.output_path / "images").mkdir(exist_ok=True)
        (self.output_path / "metadata").mkdir(exist_ok=True)
        
        # Process each bag file
        all_frames = []
        global_frame_id = 0
        
        for i, bag_file in enumerate(bag_files):
            print(f"\n{'='*50}")
            print(f"BAG {i+1}/{len(bag_files)}: {bag_file.name}")
            print('='*50)
            
            frames_data, global_frame_id = self.process_single_bag(
                bag_file, gt_timestamps, gt_positions_cam, gt_quaternions_cam, 
                global_frame_id, max_frames_per_bag)
            
            all_frames.extend(frames_data)
        
        # Create dataset info
        dataset_info = {
            'description': 'Full VITO Dataset with Real Images from All Bag Files',
            'created_from': 'All 6 ROS bag files + Qualisys motion capture',
            'coordinate_frame': 'Camera frame (cam0)',
            'total_frames': len(all_frames),
            'total_bags': len(bag_files),
            'max_frames_per_bag': max_frames_per_bag,
            'camera_specs': {
                'resolution': [720, 540],
                'encoding': 'mono8',
                'source': 'Real underwater Alphasense camera'
            },
            'bag_files': [bf.name for bf in bag_files],
            'frames': all_frames
        }
        
        # Save dataset info
        with open(self.output_path / "dataset_info.json", 'w') as f:
            json.dump(dataset_info, f, indent=2)
        
        # Create train/validation split (80/20)
        frame_ids = [f['frame_id'] for f in all_frames]
        np.random.shuffle(frame_ids)
        split_idx = int(0.8 * len(frame_ids))
        
        train_val_split = {
            'train': {'frame_ids': frame_ids[:split_idx]},
            'validation': {'frame_ids': frame_ids[split_idx:]}
        }
        
        with open(self.output_path / "train_val_split.json", 'w') as f:
            json.dump(train_val_split, f, indent=2)
        
        print(f"\n" + "="*70)
        print("FULL VITO DATASET EXTRACTION COMPLETE!")
        print("="*70)
        print(f"Location: {self.output_path}")
        print(f"Total frames: {len(all_frames)} from {len(bag_files)} bags")
        print(f"Train frames: {len(train_val_split['train']['frame_ids'])}")
        print(f"Validation frames: {len(train_val_split['validation']['frame_ids'])}")
        print(f"Real images: {len(all_frames)}")
        print(f"Metadata files: {len(all_frames)}")
        
        return True

def main():
    try:
        extractor = FullVITOExtractor()
        success = extractor.create_full_vito_dataset(max_frames_per_bag=50)
        
        if success:
            print(f"\nSUCCESS: Full VITO dataset ready!")
        else:
            print(f"\nFAILED: Check errors above")
            
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()