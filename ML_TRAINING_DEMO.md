# 🤖 VITO Dataset ML Training Demo

**Visual-Inertial-Thruster Odometry with Real Underwater Images**

This guide demonstrates how to use the VITO dataset for machine learning training with PyTorch, TensorFlow, and other frameworks.

---

## 📊 Dataset Overview

- **300 Real Underwater Images** (720×540 grayscale)
- **8-Channel PWM Thruster Commands** (1000-2000 μs)
- **10-Reading IMU Windows** per frame (200Hz Alphasense)
- **Ground Truth Poses** in camera coordinate frame
- **Multi-Modal Synchronization** across all sensors

---

## 🚀 Quick Start - PyTorch DataLoader

### Basic VITO Dataset Class

```python
import torch
import cv2
import pandas as pd
import numpy as np
from torch.utils.data import Dataset, DataLoader
from pathlib import Path
import json

class VITODataset(Dataset):
    """VITO Dataset for Visual-Inertial-Thruster Odometry"""
    
    def __init__(self, dataset_path, split='train', transform=None):
        self.dataset_path = Path(dataset_path)
        self.transform = transform
        
        # Load CSV for fast access (300 frames, 32 columns)
        self.df = pd.read_csv(self.dataset_path / 'dataset_metadata.csv')
        
        # Load train/validation split
        with open(self.dataset_path / 'train_val_split.json') as f:
            splits = json.load(f)
        
        # Filter by split
        frame_ids = splits[split]['frame_ids']
        self.df = self.df[self.df['frame_id'].isin(frame_ids)].reset_index(drop=True)
        
        print(f"Loaded {len(self.df)} {split} frames")
    
    def __len__(self):
        return len(self.df)
    
    def __getitem__(self, idx):
        row = self.df.iloc[idx]
        
        # Load real underwater image
        image_path = self.dataset_path / 'images' / row['image_file']
        image = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
        
        if self.transform:
            image = self.transform(image)
        else:
            image = torch.from_numpy(image).float().unsqueeze(0) / 255.0
        
        # IMU data (6-DOF - acceleration + gyroscope)
        imu = torch.tensor([
            row['imu_acc_x'], row['imu_acc_y'], row['imu_acc_z'],    # m/s²
            row['imu_gyro_x'], row['imu_gyro_y'], row['imu_gyro_z']  # rad/s
        ], dtype=torch.float32)
        
        # PWM thruster commands (8 channels in microseconds)
        pwm = torch.tensor([
            row['pwm_channel_0'], row['pwm_channel_1'], row['pwm_channel_2'], row['pwm_channel_3'],
            row['pwm_channel_4'], row['pwm_channel_5'], row['pwm_channel_6'], row['pwm_channel_7']
        ], dtype=torch.float32)
        
        # Ground truth pose (position + quaternion in camera frame)
        gt_pose = torch.tensor([
            row['gt_pos_x'], row['gt_pos_y'], row['gt_pos_z'],      # Position (m)
            row['gt_quat_x'], row['gt_quat_y'], row['gt_quat_z'], row['gt_quat_w']  # Quaternion
        ], dtype=torch.float32)
        
        return {
            'image': image,           # [1, 540, 720] - Real underwater image
            'imu': imu,              # [6] - IMU readings
            'pwm': pwm,              # [8] - Thruster PWM commands  
            'pose': gt_pose,         # [7] - Ground truth pose
            'timestamp': row['timestamp'],
            'frame_id': row['frame_id']
        }

# Usage Example
dataset = VITODataset('extracted_dataset/full_vito_dataset', split='train')
dataloader = DataLoader(dataset, batch_size=8, shuffle=True, num_workers=4)

# Test batch
batch = next(iter(dataloader))
print(f"Image shape: {batch['image'].shape}")      # [8, 1, 540, 720]
print(f"IMU shape: {batch['imu'].shape}")          # [8, 6] 
print(f"PWM shape: {batch['pwm'].shape}")          # [8, 8]
print(f"Pose shape: {batch['pose'].shape}")        # [8, 7]
```

---

## 🎯 ML Training Examples

### 1. Visual Odometry Model

```python
import torch.nn as nn
import torch.nn.functional as F

class VITONet(nn.Module):
    """Visual-Inertial-Thruster Odometry Network"""
    
    def __init__(self):
        super(VITONet, self).__init__()
        
        # Visual encoder (CNN for images)
        self.visual_encoder = nn.Sequential(
            nn.Conv2d(1, 32, 7, stride=2, padding=3),  # 720x540 -> 360x270
            nn.ReLU(),
            nn.Conv2d(32, 64, 5, stride=2, padding=2), # 360x270 -> 180x135
            nn.ReLU(), 
            nn.Conv2d(64, 128, 3, stride=2, padding=1), # 180x135 -> 90x68
            nn.ReLU(),
            nn.AdaptiveAvgPool2d((8, 8)),               # -> 8x8
            nn.Flatten(),                               # -> 8192
            nn.Linear(8192, 256)                       # -> 256 features
        )
        
        # IMU encoder
        self.imu_encoder = nn.Sequential(
            nn.Linear(6, 64),   # 6 IMU channels -> 64 features
            nn.ReLU(),
            nn.Linear(64, 64)
        )
        
        # PWM encoder  
        self.pwm_encoder = nn.Sequential(
            nn.Linear(8, 32),   # 8 PWM channels -> 32 features
            nn.ReLU(),
            nn.Linear(32, 32)
        )
        
        # Fusion and pose prediction
        self.fusion = nn.Sequential(
            nn.Linear(256 + 64 + 32, 256),  # Visual + IMU + PWM -> 256
            nn.ReLU(),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 7)    # -> [x, y, z, qx, qy, qz, qw]
        )
    
    def forward(self, image, imu, pwm):
        # Extract features from each modality
        visual_feat = self.visual_encoder(image)    # [B, 256]
        imu_feat = self.imu_encoder(imu)           # [B, 64]  
        pwm_feat = self.pwm_encoder(pwm)           # [B, 32]
        
        # Fuse all modalities
        fused = torch.cat([visual_feat, imu_feat, pwm_feat], dim=1)  # [B, 352]
        
        # Predict pose
        pose = self.fusion(fused)  # [B, 7]
        
        return pose

# Training setup
model = VITONet()
optimizer = torch.optim.Adam(model.parameters(), lr=1e-4)
criterion = nn.MSELoss()

# Training loop
model.train()
for epoch in range(100):
    for batch in dataloader:
        optimizer.zero_grad()
        
        # Forward pass
        pred_pose = model(batch['image'], batch['imu'], batch['pwm'])
        
        # Loss computation
        loss = criterion(pred_pose, batch['pose'])
        
        # Backward pass
        loss.backward()
        optimizer.step()
        
    print(f"Epoch {epoch}, Loss: {loss.item():.4f}")
```

### 2. Sequence-Based LSTM Model

```python
class VITOSequenceDataset(Dataset):
    """VITO Dataset with temporal sequences"""
    
    def __init__(self, dataset_path, split='train', sequence_length=10):
        self.dataset_path = Path(dataset_path)
        self.sequence_length = sequence_length
        
        # Load full dataset
        self.df = pd.read_csv(self.dataset_path / 'dataset_metadata.csv')
        
        # Load split
        with open(self.dataset_path / 'train_val_split.json') as f:
            splits = json.load(f)
        frame_ids = splits[split]['frame_ids']
        self.df = self.df[self.df['frame_id'].isin(frame_ids)].sort_values('frame_id')
        
        # Create valid sequence indices
        self.valid_indices = []
        for i in range(len(self.df) - sequence_length + 1):
            # Check if frames are consecutive
            frame_ids = self.df.iloc[i:i+sequence_length]['frame_id'].values
            if np.all(np.diff(frame_ids) == 1):  # Consecutive frames
                self.valid_indices.append(i)
        
        print(f"Created {len(self.valid_indices)} valid sequences of length {sequence_length}")
    
    def __len__(self):
        return len(self.valid_indices)
    
    def __getitem__(self, idx):
        start_idx = self.valid_indices[idx]
        sequence_data = self.df.iloc[start_idx:start_idx + self.sequence_length]
        
        # Load image sequence
        images = []
        for _, row in sequence_data.iterrows():
            img_path = self.dataset_path / 'images' / row['image_file']
            img = cv2.imread(str(img_path), cv2.IMREAD_GRAYSCALE)
            img = torch.from_numpy(img).float().unsqueeze(0) / 255.0
            images.append(img)
        images = torch.stack(images)  # [seq_len, 1, H, W]
        
        # Load sensor sequences
        imu_seq = torch.tensor(sequence_data[['imu_acc_x', 'imu_acc_y', 'imu_acc_z', 
                                           'imu_gyro_x', 'imu_gyro_y', 'imu_gyro_z']].values, 
                              dtype=torch.float32)  # [seq_len, 6]
        
        pwm_seq = torch.tensor(sequence_data[[f'pwm_channel_{i}' for i in range(8)]].values,
                              dtype=torch.float32)  # [seq_len, 8]
        
        poses = torch.tensor(sequence_data[['gt_pos_x', 'gt_pos_y', 'gt_pos_z',
                                         'gt_quat_x', 'gt_quat_y', 'gt_quat_z', 'gt_quat_w']].values,
                           dtype=torch.float32)  # [seq_len, 7]
        
        return {
            'images': images,      # [seq_len, 1, 540, 720]
            'imu_seq': imu_seq,    # [seq_len, 6]
            'pwm_seq': pwm_seq,    # [seq_len, 8]  
            'poses': poses         # [seq_len, 7]
        }

class VITOLSTMNet(nn.Module):
    """LSTM-based VITO network for temporal sequences"""
    
    def __init__(self, hidden_size=128):
        super(VITOLSTMNet, self).__init__()
        
        # Image feature extractor (same as before but smaller output)
        self.cnn = nn.Sequential(
            nn.Conv2d(1, 32, 7, stride=4),
            nn.ReLU(),
            nn.Conv2d(32, 64, 5, stride=4), 
            nn.ReLU(),
            nn.AdaptiveAvgPool2d((4, 4)),
            nn.Flatten(),
            nn.Linear(1024, 128)
        )
        
        # Sensor encoders
        self.imu_proj = nn.Linear(6, 32)
        self.pwm_proj = nn.Linear(8, 32)
        
        # LSTM for temporal modeling
        self.lstm = nn.LSTM(
            input_size=128 + 32 + 32,  # visual + imu + pwm
            hidden_size=hidden_size,
            num_layers=2,
            batch_first=True,
            dropout=0.1
        )
        
        # Output head
        self.output = nn.Linear(hidden_size, 7)
    
    def forward(self, images, imu_seq, pwm_seq):
        batch_size, seq_len = images.shape[:2]
        
        # Extract visual features for each frame
        images_flat = images.view(batch_size * seq_len, 1, 540, 720)
        visual_features = self.cnn(images_flat)  # [B*T, 128]
        visual_features = visual_features.view(batch_size, seq_len, 128)
        
        # Project sensor data
        imu_features = self.imu_proj(imu_seq)    # [B, T, 32]
        pwm_features = self.pwm_proj(pwm_seq)    # [B, T, 32]
        
        # Concatenate all features
        fused_features = torch.cat([visual_features, imu_features, pwm_features], dim=2)
        
        # LSTM processing
        lstm_out, _ = self.lstm(fused_features)  # [B, T, hidden_size]
        
        # Predict poses for each timestep
        poses = self.output(lstm_out)  # [B, T, 7]
        
        return poses

# Usage
seq_dataset = VITOSequenceDataset('extracted_dataset/full_vito_dataset', sequence_length=5)
seq_dataloader = DataLoader(seq_dataset, batch_size=4, shuffle=True)

model = VITOLSTMNet()
criterion = nn.MSELoss()
optimizer = torch.optim.Adam(model.parameters(), lr=1e-4)
```

---

## 🔬 Advanced Usage - Detailed Sensor Data

### Accessing Complete IMU Windows

```python
def load_detailed_frame_data(dataset_path, frame_id):
    """Load complete frame data including full IMU window"""
    
    # Load detailed JSON
    json_path = Path(dataset_path) / 'metadata' / f'frame_{frame_id:06d}.json'
    with open(json_path) as f:
        frame_data = json.load(f)
    
    # Load image
    img_path = Path(dataset_path) / 'images' / frame_data['image']['filename']
    image = cv2.imread(str(img_path), cv2.IMREAD_GRAYSCALE)
    
    # Extract complete IMU window (10 readings)
    imu_window = []
    for reading in frame_data['imu_window']['readings']:
        imu_window.append([
            reading['linear_acceleration'][0],  # acc_x
            reading['linear_acceleration'][1],  # acc_y  
            reading['linear_acceleration'][2],  # acc_z
            reading['angular_velocity'][0],     # gyro_x
            reading['angular_velocity'][1],     # gyro_y
            reading['angular_velocity'][2]      # gyro_z
        ])
    imu_window = np.array(imu_window)  # [10, 6]
    
    # PWM thruster data
    pwm_data = np.array(frame_data['thruster']['pwm_channels'])  # [8]
    sync_quality = frame_data['thruster']['time_diff']  # Synchronization quality
    
    # Ground truth
    gt_pos = np.array(frame_data['ground_truth']['position'])     # [3]
    gt_quat = np.array(frame_data['ground_truth']['quaternion'])  # [4]
    
    return {
        'image': image,                    # [540, 720]
        'imu_window': imu_window,          # [10, 6] - Full IMU sequence
        'pwm_channels': pwm_data,          # [8] - PWM microseconds
        'pwm_sync_quality': sync_quality,  # Sync timestamp difference
        'gt_position': gt_pos,             # [3] - Camera frame position
        'gt_quaternion': gt_quat,          # [4] - Camera frame orientation
        'timestamp': frame_data['timestamp'],
        'source_bag': frame_data.get('source_bag', 'unknown')
    }

# Example usage
frame_data = load_detailed_frame_data('extracted_dataset/full_vito_dataset', frame_id=42)
print(f"IMU window shape: {frame_data['imu_window'].shape}")
print(f"PWM values: {frame_data['pwm_channels']}")
print(f"Sync quality: {frame_data['pwm_sync_quality']:.3f}s")
```

### Multi-Modal Data Analysis

```python
import matplotlib.pyplot as plt

def analyze_vito_data():
    """Analyze multi-modal VITO dataset"""
    
    # Load CSV for fast analysis
    df = pd.read_csv('extracted_dataset/full_vito_dataset/dataset_metadata.csv')
    
    # Create analysis plots
    fig, axes = plt.subplots(2, 3, figsize=(15, 10))
    
    # Trajectory plot
    axes[0, 0].plot(df['gt_pos_x'], df['gt_pos_y'])
    axes[0, 0].set_title('XY Trajectory (Camera Frame)')
    axes[0, 0].set_xlabel('X (m)')
    axes[0, 0].set_ylabel('Y (m)')
    
    # Depth profile
    time_rel = df['timestamp'] - df['timestamp'].iloc[0]
    axes[0, 1].plot(time_rel, df['gt_pos_z'])
    axes[0, 1].set_title('Depth Profile')
    axes[0, 1].set_xlabel('Time (s)')
    axes[0, 1].set_ylabel('Z (m)')
    
    # IMU accelerations
    axes[0, 2].plot(time_rel, df['imu_acc_x'], label='X')
    axes[0, 2].plot(time_rel, df['imu_acc_y'], label='Y') 
    axes[0, 2].plot(time_rel, df['imu_acc_z'], label='Z')
    axes[0, 2].set_title('IMU Accelerations')
    axes[0, 2].set_xlabel('Time (s)')
    axes[0, 2].set_ylabel('Acceleration (m/s²)')
    axes[0, 2].legend()
    
    # PWM thruster commands
    for i in range(4):  # Show first 4 channels
        axes[1, 0].plot(time_rel, df[f'pwm_channel_{i}'], label=f'Ch{i}')
    axes[1, 0].set_title('PWM Thruster Commands')
    axes[1, 0].set_xlabel('Time (s)')
    axes[1, 0].set_ylabel('PWM (μs)')
    axes[1, 0].legend()
    
    # PWM sync quality
    axes[1, 1].hist(df['pwm_sync_quality'], bins=50)
    axes[1, 1].set_title('PWM Sync Quality')
    axes[1, 1].set_xlabel('Time Difference (s)')
    axes[1, 1].set_ylabel('Count')
    
    # Velocity estimation (from position differences)
    dt = np.diff(time_rel)
    dx = np.diff(df['gt_pos_x'])
    dy = np.diff(df['gt_pos_y'])
    velocity = np.sqrt(dx**2 + dy**2) / dt
    axes[1, 2].plot(time_rel[1:], velocity)
    axes[1, 2].set_title('Estimated Velocity')
    axes[1, 2].set_xlabel('Time (s)') 
    axes[1, 2].set_ylabel('Speed (m/s)')
    
    plt.tight_layout()
    plt.savefig('vito_dataset_analysis.png', dpi=300)
    plt.show()
    
    # Print statistics
    print("=" * 50)
    print("VITO DATASET STATISTICS")
    print("=" * 50)
    print(f"Total frames: {len(df)}")
    print(f"Duration: {time_rel.iloc[-1]:.1f} seconds") 
    print(f"Frequency: {len(df)/time_rel.iloc[-1]:.1f} Hz")
    print(f"Position range:")
    print(f"  X: [{df['gt_pos_x'].min():.2f}, {df['gt_pos_x'].max():.2f}] m")
    print(f"  Y: [{df['gt_pos_y'].min():.2f}, {df['gt_pos_y'].max():.2f}] m")
    print(f"  Z: [{df['gt_pos_z'].min():.2f}, {df['gt_pos_z'].max():.2f}] m")
    print(f"PWM range: [{df[[f'pwm_channel_{i}' for i in range(8)]].values.min()}, {df[[f'pwm_channel_{i}' for i in range(8)]].values.max()}] μs")
    print(f"Average sync quality: {df['pwm_sync_quality'].mean():.3f} ± {df['pwm_sync_quality'].std():.3f} s")

# Run analysis
analyze_vito_data()
```

---

## 🧪 TensorFlow/Keras Example

```python
import tensorflow as tf
from tensorflow.keras import layers, Model

def create_vito_model():
    """Create VITO model using TensorFlow/Keras"""
    
    # Input layers
    image_input = layers.Input(shape=(540, 720, 1), name='image')
    imu_input = layers.Input(shape=(6,), name='imu')
    pwm_input = layers.Input(shape=(8,), name='pwm')
    
    # Visual branch
    x = layers.Conv2D(32, 7, strides=2, activation='relu')(image_input)
    x = layers.Conv2D(64, 5, strides=2, activation='relu')(x)
    x = layers.Conv2D(128, 3, strides=2, activation='relu')(x)
    x = layers.GlobalAveragePooling2D()(x)
    visual_features = layers.Dense(256, activation='relu')(x)
    
    # IMU branch
    imu_features = layers.Dense(64, activation='relu')(imu_input)
    imu_features = layers.Dense(64, activation='relu')(imu_features)
    
    # PWM branch  
    pwm_features = layers.Dense(32, activation='relu')(pwm_input)
    pwm_features = layers.Dense(32, activation='relu')(pwm_features)
    
    # Fusion
    fused = layers.Concatenate()([visual_features, imu_features, pwm_features])
    fused = layers.Dense(256, activation='relu')(fused)
    fused = layers.Dense(128, activation='relu')(fused)
    
    # Output (pose prediction)
    pose_output = layers.Dense(7, name='pose')(fused)
    
    model = Model(
        inputs=[image_input, imu_input, pwm_input],
        outputs=pose_output
    )
    
    return model

# Create and compile model
model = create_vito_model()
model.compile(
    optimizer='adam',
    loss='mse',
    metrics=['mae']
)

# Convert dataset to TensorFlow format
def vito_data_generator():
    """Generator for TensorFlow training"""
    dataset = VITODataset('extracted_dataset/full_vito_dataset', split='train')
    
    for i in range(len(dataset)):
        sample = dataset[i]
        
        # Convert to TensorFlow format
        image = sample['image'].numpy().transpose(1, 2, 0)  # [H, W, C]
        imu = sample['imu'].numpy()
        pwm = sample['pwm'].numpy()
        pose = sample['pose'].numpy()
        
        yield (image, imu, pwm), pose

# Create tf.data.Dataset
tf_dataset = tf.data.Dataset.from_generator(
    vito_data_generator,
    output_signature=(
        (
            tf.TensorSpec(shape=(540, 720, 1), dtype=tf.float32),  # image
            tf.TensorSpec(shape=(6,), dtype=tf.float32),           # imu
            tf.TensorSpec(shape=(8,), dtype=tf.float32)            # pwm
        ),
        tf.TensorSpec(shape=(7,), dtype=tf.float32)                # pose
    )
)

tf_dataset = tf_dataset.batch(8).prefetch(tf.data.AUTOTUNE)

# Train model
model.fit(tf_dataset, epochs=10)
```

---

## 📋 Dataset Validation & Testing

```python
def validate_dataset():
    """Validate dataset integrity and synchronization"""
    
    print("Validating VITO dataset...")
    
    # Load dataset
    df = pd.read_csv('extracted_dataset/full_vito_dataset/dataset_metadata.csv')
    
    # Check completeness
    print(f"✓ Total frames: {len(df)}")
    print(f"✓ Unique frame IDs: {df['frame_id'].nunique()}")
    print(f"✓ Missing values: {df.isnull().sum().sum()}")
    
    # Check image files
    image_dir = Path('extracted_dataset/full_vito_dataset/images')
    missing_images = 0
    for _, row in df.iterrows():
        img_path = image_dir / row['image_file']
        if not img_path.exists():
            missing_images += 1
    print(f"✓ Missing images: {missing_images}")
    
    # Check PWM ranges (should be 1000-2000 μs typically)
    pwm_cols = [f'pwm_channel_{i}' for i in range(8)]
    pwm_min = df[pwm_cols].values.min()
    pwm_max = df[pwm_cols].values.max()
    print(f"✓ PWM range: [{pwm_min}, {pwm_max}] μs")
    
    # Check sync quality
    avg_sync = df['pwm_sync_quality'].mean()
    max_sync = df['pwm_sync_quality'].max()
    print(f"✓ PWM sync quality: {avg_sync:.3f} ± {df['pwm_sync_quality'].std():.3f} s (max: {max_sync:.3f} s)")
    
    # Check temporal consistency
    time_diffs = np.diff(df['timestamp'].values)
    avg_dt = np.mean(time_diffs)
    print(f"✓ Average time step: {avg_dt:.3f} s ({1/avg_dt:.1f} Hz)")
    
    return True

# Run validation
validate_dataset()
```

---

## 🎯 Model Evaluation Examples

```python
def evaluate_vito_model(model, test_dataloader):
    """Evaluate trained VITO model"""
    
    model.eval()
    
    position_errors = []
    rotation_errors = []
    
    with torch.no_grad():
        for batch in test_dataloader:
            # Forward pass
            pred_poses = model(batch['image'], batch['imu'], batch['pwm'])
            gt_poses = batch['pose']
            
            # Extract positions and quaternions
            pred_pos = pred_poses[:, :3]  # [B, 3]
            pred_quat = pred_poses[:, 3:] # [B, 4]
            gt_pos = gt_poses[:, :3]
            gt_quat = gt_poses[:, 3:]
            
            # Position error (Euclidean distance)
            pos_error = torch.norm(pred_pos - gt_pos, dim=1)
            position_errors.extend(pos_error.cpu().numpy())
            
            # Rotation error (quaternion distance)
            # Normalize quaternions
            pred_quat = F.normalize(pred_quat, dim=1)
            gt_quat = F.normalize(gt_quat, dim=1)
            
            # Quaternion distance
            dot_product = torch.abs(torch.sum(pred_quat * gt_quat, dim=1))
            rot_error = 2 * torch.acos(torch.clamp(dot_product, 0, 1))
            rotation_errors.extend(rot_error.cpu().numpy())
    
    # Statistics
    pos_errors = np.array(position_errors)
    rot_errors = np.array(rotation_errors) * 180 / np.pi  # Convert to degrees
    
    print("=" * 50)
    print("VITO MODEL EVALUATION")
    print("=" * 50)
    print(f"Position Error (m):")
    print(f"  Mean: {pos_errors.mean():.3f}")
    print(f"  Std:  {pos_errors.std():.3f}")
    print(f"  Median: {np.median(pos_errors):.3f}")
    print(f"  95th percentile: {np.percentile(pos_errors, 95):.3f}")
    
    print(f"Rotation Error (degrees):")
    print(f"  Mean: {rot_errors.mean():.3f}")
    print(f"  Std:  {rot_errors.std():.3f}")
    print(f"  Median: {np.median(rot_errors):.3f}")
    print(f"  95th percentile: {np.percentile(rot_errors, 95):.3f}")
    
    return pos_errors, rot_errors

# Example usage after training
test_dataset = VITODataset('extracted_dataset/full_vito_dataset', split='validation')
test_dataloader = DataLoader(test_dataset, batch_size=8, shuffle=False)

pos_errors, rot_errors = evaluate_vito_model(trained_model, test_dataloader)
```

---

## 📁 Complete Training Script

Save this as `train_vito.py`:

```python
#!/usr/bin/env python3
"""
Complete VITO training script
Usage: python train_vito.py --dataset_path extracted_dataset/full_vito_dataset
"""

import argparse
import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from torch.utils.tensorboard import SummaryWriter
import numpy as np
from pathlib import Path

# Import classes from above
from vito_dataset import VITODataset  # Save dataset class separately
from vito_model import VITONet       # Save model class separately

def train_vito(args):
    """Main training function"""
    
    # Setup
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"Using device: {device}")
    
    # Datasets
    train_dataset = VITODataset(args.dataset_path, split='train')
    val_dataset = VITODataset(args.dataset_path, split='validation')
    
    train_loader = DataLoader(train_dataset, batch_size=args.batch_size, shuffle=True, num_workers=4)
    val_loader = DataLoader(val_dataset, batch_size=args.batch_size, shuffle=False, num_workers=4)
    
    # Model
    model = VITONet().to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=args.learning_rate)
    criterion = nn.MSELoss()
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, patience=10)
    
    # Logging
    writer = SummaryWriter(f'runs/vito_experiment_{args.experiment_name}')
    
    # Training loop
    best_val_loss = float('inf')
    
    for epoch in range(args.epochs):
        # Training
        model.train()
        train_loss = 0
        for batch_idx, batch in enumerate(train_loader):
            # Move to device
            images = batch['image'].to(device)
            imu = batch['imu'].to(device)
            pwm = batch['pwm'].to(device)
            poses = batch['pose'].to(device)
            
            # Forward pass
            optimizer.zero_grad()
            pred_poses = model(images, imu, pwm)
            loss = criterion(pred_poses, poses)
            
            # Backward pass
            loss.backward()
            optimizer.step()
            
            train_loss += loss.item()
            
            if batch_idx % 10 == 0:
                print(f'Epoch {epoch}, Batch {batch_idx}, Loss: {loss.item():.6f}')
        
        # Validation
        model.eval()
        val_loss = 0
        with torch.no_grad():
            for batch in val_loader:
                images = batch['image'].to(device)
                imu = batch['imu'].to(device) 
                pwm = batch['pwm'].to(device)
                poses = batch['pose'].to(device)
                
                pred_poses = model(images, imu, pwm)
                loss = criterion(pred_poses, poses)
                val_loss += loss.item()
        
        # Statistics
        train_loss /= len(train_loader)
        val_loss /= len(val_loader)
        
        print(f'Epoch {epoch}: Train Loss: {train_loss:.6f}, Val Loss: {val_loss:.6f}')
        
        # Logging
        writer.add_scalar('Loss/Train', train_loss, epoch)
        writer.add_scalar('Loss/Validation', val_loss, epoch)
        
        # Scheduler step
        scheduler.step(val_loss)
        
        # Save best model
        if val_loss < best_val_loss:
            best_val_loss = val_loss
            torch.save(model.state_dict(), f'best_vito_model_{args.experiment_name}.pth')
            print(f'New best model saved! Val loss: {val_loss:.6f}')
    
    writer.close()
    print("Training completed!")

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Train VITO model')
    parser.add_argument('--dataset_path', type=str, required=True, help='Path to VITO dataset')
    parser.add_argument('--batch_size', type=int, default=8, help='Batch size')
    parser.add_argument('--epochs', type=int, default=100, help='Number of epochs')
    parser.add_argument('--learning_rate', type=float, default=1e-4, help='Learning rate')
    parser.add_argument('--experiment_name', type=str, default='vito_exp', help='Experiment name')
    
    args = parser.parse_args()
    train_vito(args)
```

---

## 🚀 Getting Started Commands

```bash
# 1. Validate dataset
cd younisOps
python -c "
from ML_TRAINING_DEMO import validate_dataset
validate_dataset()
"

# 2. Quick data exploration
python -c "
from ML_TRAINING_DEMO import analyze_vito_data  
analyze_vito_data()
"

# 3. Test dataset loading
python -c "
from ML_TRAINING_DEMO import VITODataset
from torch.utils.data import DataLoader

dataset = VITODataset('extracted_dataset/full_vito_dataset', split='train')
loader = DataLoader(dataset, batch_size=4, shuffle=True)
batch = next(iter(loader))

print('Dataset loaded successfully!')
print(f'Batch shapes:')
print(f'  Images: {batch[\"image\"].shape}')
print(f'  IMU: {batch[\"imu\"].shape}')  
print(f'  PWM: {batch[\"pwm\"].shape}')
print(f'  Poses: {batch[\"pose\"].shape}')
"

# 4. Start training (after saving separate files)
python train_vito.py --dataset_path extracted_dataset/full_vito_dataset --experiment_name underwater_vito
```

---

## 📊 Key Dataset Features

| Feature | Details | ML Usage |
|---------|---------|----------|
| **Real Images** | 720×540 underwater grayscale | CNN feature extraction, visual odometry |
| **PWM Thrusters** | 8-channel microsecond commands | Control input, action prediction |  
| **IMU Data** | 6-DOF at 200Hz (10 readings/frame) | Inertial odometry, motion prediction |
| **Ground Truth** | Sub-mm precision poses (camera frame) | Supervised learning targets |
| **Synchronization** | All sensors timestamped to camera | Multi-modal fusion training |
| **Train/Val Split** | 240/60 frames (80/20) | Standard ML evaluation |

---

This dataset is ready for training Visual-Inertial-Thruster Odometry models with real underwater robotics data! 🌊🤖
