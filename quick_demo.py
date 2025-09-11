#!/usr/bin/env python3
"""
Quick VITO Dataset Demo
Run this script to test the dataset and see a simple training example
"""

# Try to import required packages
try:
    import torch
    from torch.utils.data import Dataset, DataLoader
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    print("WARNING: PyTorch not available. ML training demo will be skipped.")

try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False
    print("WARNING: OpenCV not available. Image loading will be limited.")

try:
    import matplotlib.pyplot as plt
    MPL_AVAILABLE = True
except ImportError:
    MPL_AVAILABLE = False
    print("WARNING: Matplotlib not available. Visualization will be skipped.")

import pandas as pd
import numpy as np
from pathlib import Path
import json

class VITODataset:
    """VITO Dataset for Visual-Inertial-Thruster Odometry"""
    
    def __init__(self, dataset_path, split='train', transform=None):
        self.dataset_path = Path(dataset_path)
        self.transform = transform
        
        # Load CSV for fast access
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
        
        if CV2_AVAILABLE:
            image = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
            if image is None:
                print(f"Warning: Could not load image {image_path}")
                image = np.zeros((540, 720), dtype=np.uint8)
        else:
            image = np.zeros((540, 720), dtype=np.uint8)
        
        if TORCH_AVAILABLE:
            if self.transform:
                image = self.transform(image)
            else:
                image = torch.from_numpy(image).float().unsqueeze(0) / 255.0
            
            # IMU data (6-DOF)
            imu = torch.tensor([
                row['imu_acc_x'], row['imu_acc_y'], row['imu_acc_z'],
                row['imu_gyro_x'], row['imu_gyro_y'], row['imu_gyro_z']
            ], dtype=torch.float32)
            
            # PWM thruster commands (8 channels)
            pwm = torch.tensor([
                row['pwm_channel_0'], row['pwm_channel_1'], row['pwm_channel_2'], row['pwm_channel_3'],
                row['pwm_channel_4'], row['pwm_channel_5'], row['pwm_channel_6'], row['pwm_channel_7']
            ], dtype=torch.float32)
            
            # Ground truth pose
            gt_pose = torch.tensor([
                row['gt_pos_x'], row['gt_pos_y'], row['gt_pos_z'],
                row['gt_quat_x'], row['gt_quat_y'], row['gt_quat_z'], row['gt_quat_w']
            ], dtype=torch.float32)
        else:
            # Return numpy arrays if torch not available
            image = image.astype(np.float32) / 255.0
            
            imu = np.array([
                row['imu_acc_x'], row['imu_acc_y'], row['imu_acc_z'],
                row['imu_gyro_x'], row['imu_gyro_y'], row['imu_gyro_z']
            ], dtype=np.float32)
            
            pwm = np.array([
                row['pwm_channel_0'], row['pwm_channel_1'], row['pwm_channel_2'], row['pwm_channel_3'],
                row['pwm_channel_4'], row['pwm_channel_5'], row['pwm_channel_6'], row['pwm_channel_7']
            ], dtype=np.float32)
            
            gt_pose = np.array([
                row['gt_pos_x'], row['gt_pos_y'], row['gt_pos_z'],
                row['gt_quat_x'], row['gt_quat_y'], row['gt_quat_z'], row['gt_quat_w']
            ], dtype=np.float32)
        
        return {
            'image': image,
            'imu': imu,
            'pwm': pwm,
            'pose': gt_pose,
            'timestamp': row['timestamp'],
            'frame_id': row['frame_id']
        }

def demo_dataset_loading():
    """Demonstrate basic dataset loading and visualization"""
    print("=" * 60)
    print("VITO DATASET LOADING DEMO")
    print("=" * 60)
    
    # Check if dataset exists
    dataset_path = 'extracted_dataset/full_vito_dataset'
    if not Path(dataset_path).exists():
        dataset_path = 'extracted_dataset/real_vito_dataset'
        if not Path(dataset_path).exists():
            print("ERROR: No dataset found! Please run the extractor first.")
            return False
    
    print(f"📁 Using dataset: {dataset_path}")
    
    # Load dataset
    try:
        dataset = VITODataset(dataset_path, split='train')
        
        if TORCH_AVAILABLE:
            dataloader = DataLoader(dataset, batch_size=4, shuffle=True)
            # Get a batch
            batch = next(iter(dataloader))
        else:
            # Manual batch creation
            batch = {
                'image': [dataset[i]['image'] for i in range(4)],
                'imu': [dataset[i]['imu'] for i in range(4)],
                'pwm': [dataset[i]['pwm'] for i in range(4)],
                'pose': [dataset[i]['pose'] for i in range(4)]
            }
        
        
        print("SUCCESS: Dataset loaded successfully!")
        
        if TORCH_AVAILABLE:
            print(f"Data Batch shapes:")
            print(f"   Images: {batch['image'].shape}")    # [4, 1, 540, 720]
            print(f"   IMU:    {batch['imu'].shape}")       # [4, 6]
            print(f"   PWM:    {batch['pwm'].shape}")       # [4, 8] 
            print(f"   Poses:  {batch['pose'].shape}")      # [4, 7]
            
            # Show sample data
            print(f"\nSample data from first item:")
            print(f"   Image stats: min={batch['image'][0].min():.3f}, max={batch['image'][0].max():.3f}")
            print(f"   IMU (acc): {batch['imu'][0][:3].numpy()}")
            print(f"   PWM channels: {batch['pwm'][0].numpy().astype(int)}")
            print(f"   GT position: {batch['pose'][0][:3].numpy()}")
        else:
            print(f"Data shapes (without PyTorch):")
            print(f"   Images: {len(batch['image'])} samples of shape {batch['image'][0].shape}")
            print(f"   IMU:    {len(batch['imu'])} samples of shape {batch['imu'][0].shape}")
            print(f"   PWM:    {len(batch['pwm'])} samples of shape {batch['pwm'][0].shape}")
            print(f"   Poses:  {len(batch['pose'])} samples of shape {batch['pose'][0].shape}")
            
            # Show sample data
            print(f"\nSample data from first item:")
            print(f"   Image stats: min={batch['image'][0].min():.3f}, max={batch['image'][0].max():.3f}")
            print(f"   IMU (acc): {batch['imu'][0][:3]}")
            print(f"   PWM channels: {batch['pwm'][0].astype(int)}")
            print(f"   GT position: {batch['pose'][0][:3]}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error loading dataset: {e}")
        return False

def demo_data_analysis():
    """Analyze the VITO dataset"""
    print("\n" + "=" * 60)
    print("VITO DATASET ANALYSIS")
    print("=" * 60)
    
    # Find dataset
    dataset_path = 'extracted_dataset/full_vito_dataset'
    if not Path(dataset_path).exists():
        dataset_path = 'extracted_dataset/real_vito_dataset'
    
    try:
        # Load CSV for fast analysis
        df = pd.read_csv(Path(dataset_path) / 'dataset_metadata.csv')
        
        print(f"📊 Dataset Statistics:")
        print(f"   Total frames: {len(df)}")
        print(f"   Duration: {(df['timestamp'].max() - df['timestamp'].min()):.1f} seconds")
        print(f"   Frequency: {len(df)/(df['timestamp'].max() - df['timestamp'].min()):.1f} Hz")
        
        print(f"\n🌊 Position Range (Camera Frame):")
        print(f"   X: [{df['gt_pos_x'].min():.2f}, {df['gt_pos_x'].max():.2f}] m")
        print(f"   Y: [{df['gt_pos_y'].min():.2f}, {df['gt_pos_y'].max():.2f}] m") 
        print(f"   Z: [{df['gt_pos_z'].min():.2f}, {df['gt_pos_z'].max():.2f}] m")
        
        print(f"\n🚢 PWM Thruster Range:")
        pwm_cols = [f'pwm_channel_{i}' for i in range(8)]
        pwm_min = df[pwm_cols].values.min()
        pwm_max = df[pwm_cols].values.max()
        print(f"   PWM: [{pwm_min}, {pwm_max}] microseconds")
        
        print(f"\n📱 IMU Statistics:")
        print(f"   Acc X: {df['imu_acc_x'].mean():.3f} ± {df['imu_acc_x'].std():.3f} m/s²")
        print(f"   Acc Y: {df['imu_acc_y'].mean():.3f} ± {df['imu_acc_y'].std():.3f} m/s²")
        print(f"   Acc Z: {df['imu_acc_z'].mean():.3f} ± {df['imu_acc_z'].std():.3f} m/s²")
        
        print(f"\n🔧 Sync Quality:")
        avg_sync = df['pwm_sync_quality'].mean()
        print(f"   Average PWM sync: {avg_sync:.3f} ± {df['pwm_sync_quality'].std():.3f} seconds")
        
        return True
        
    except Exception as e:
        print(f"❌ Error analyzing dataset: {e}")
        return False

def demo_image_visualization():
    """Show sample images from the dataset"""
    print("\n" + "=" * 60)
    print("VITO IMAGE VISUALIZATION")
    print("=" * 60)
    
    if not MPL_AVAILABLE:
        print("❌ Matplotlib not available. Skipping visualization.")
        print("   Install matplotlib with: pip install matplotlib")
        return False
    
    if not CV2_AVAILABLE:
        print("⚠️  OpenCV not available. Using dummy images.")
        print("   Install OpenCV with: pip install opencv-python")
    
    # Find dataset
    dataset_path = 'extracted_dataset/full_vito_dataset'
    if not Path(dataset_path).exists():
        dataset_path = 'extracted_dataset/real_vito_dataset'
    
    try:
        dataset = VITODataset(dataset_path, split='train')
        
        # Create visualization
        fig, axes = plt.subplots(2, 3, figsize=(12, 8))
        fig.suptitle('VITO Dataset - Real Underwater Images', fontsize=16)
        
        # Show 6 random samples
        indices = np.random.choice(len(dataset), 6, replace=False)
        
        for i, idx in enumerate(indices):
            sample = dataset[idx]
            image = sample['image'].squeeze().numpy()  # Remove channel dimension
            
            row = i // 3
            col = i % 3
            
            axes[row, col].imshow(image, cmap='gray')
            axes[row, col].set_title(f'Frame {sample["frame_id"]} - PWM0: {int(sample["pwm"][0])}μs')
            axes[row, col].axis('off')
        
        plt.tight_layout()
        plt.savefig('vito_sample_images.png', dpi=150, bbox_inches='tight')
        print("✅ Sample images saved as 'vito_sample_images.png'")
        
        # Show trajectory plot
        df = pd.read_csv(Path(dataset_path) / 'dataset_metadata.csv')
        
        fig, axes = plt.subplots(1, 3, figsize=(15, 4))
        
        # XY trajectory
        axes[0].plot(df['gt_pos_x'], df['gt_pos_y'])
        axes[0].set_title('XY Trajectory (Camera Frame)')
        axes[0].set_xlabel('X (m)')
        axes[0].set_ylabel('Y (m)')
        axes[0].grid(True)
        
        # Depth profile
        time_rel = df['timestamp'] - df['timestamp'].iloc[0]
        axes[1].plot(time_rel, df['gt_pos_z'])
        axes[1].set_title('Depth Profile')
        axes[1].set_xlabel('Time (s)')
        axes[1].set_ylabel('Z (m)')
        axes[1].grid(True)
        
        # PWM commands
        for i in range(4):  # First 4 channels
            axes[2].plot(time_rel, df[f'pwm_channel_{i}'], label=f'Channel {i}')
        axes[2].set_title('PWM Thruster Commands')
        axes[2].set_xlabel('Time (s)')
        axes[2].set_ylabel('PWM (μs)')
        axes[2].legend()
        axes[2].grid(True)
        
        plt.tight_layout()
        plt.savefig('vito_trajectory_analysis.png', dpi=150, bbox_inches='tight')
        print("✅ Trajectory analysis saved as 'vito_trajectory_analysis.png'")
        
        return True
        
    except Exception as e:
        print(f"❌ Error creating visualization: {e}")
        return False

def demo_simple_training():
    """Demonstrate simple ML training setup"""
    print("\n" + "=" * 60)
    print("SIMPLE ML TRAINING DEMO")
    print("=" * 60)
    
    if not TORCH_AVAILABLE:
        print("❌ PyTorch not available. Skipping training demo.")
        print("   Install PyTorch with: pip install torch torchvision")
        return False
    
    try:
        import torch.nn as nn
        import torch.optim as optim
        
        # Simple CNN model
        class SimpleVITO(nn.Module):
            def __init__(self):
                super(SimpleVITO, self).__init__()
                
                # Simple visual features
                self.cnn = nn.Sequential(
                    nn.Conv2d(1, 16, 15, stride=8),  # 720x540 -> 89x66
                    nn.ReLU(),
                    nn.Conv2d(16, 32, 7, stride=4),  # 89x66 -> 21x15
                    nn.ReLU(),
                    nn.AdaptiveAvgPool2d((4, 4)),    # -> 4x4
                    nn.Flatten(),                    # -> 512
                    nn.Linear(512, 64)
                )
                
                # Sensor fusion
                self.fusion = nn.Sequential(
                    nn.Linear(64 + 6 + 8, 32),  # visual + imu + pwm
                    nn.ReLU(),
                    nn.Linear(32, 7)            # -> pose [x,y,z,qx,qy,qz,qw]
                )
            
            def forward(self, image, imu, pwm):
                visual_feat = self.cnn(image)
                fused = torch.cat([visual_feat, imu, pwm], dim=1)
                pose = self.fusion(fused)
                return pose
        
        # Find dataset
        dataset_path = 'extracted_dataset/full_vito_dataset'
        if not Path(dataset_path).exists():
            dataset_path = 'extracted_dataset/real_vito_dataset'
        
        # Load datasets
        train_dataset = VITODataset(dataset_path, split='train')
        val_dataset = VITODataset(dataset_path, split='validation')
        
        train_loader = DataLoader(train_dataset, batch_size=4, shuffle=True)
        val_loader = DataLoader(val_dataset, batch_size=4, shuffle=False)
        
        # Model setup
        model = SimpleVITO()
        optimizer = optim.Adam(model.parameters(), lr=0.001)
        criterion = nn.MSELoss()
        
        print(f"🤖 Model created with {sum(p.numel() for p in model.parameters())} parameters")
        print(f"📚 Training on {len(train_dataset)} samples")
        print(f"🧪 Validation on {len(val_dataset)} samples")
        
        # Quick training demo (just a few batches)
        print("\n🚀 Running quick training demo (5 batches)...")
        
        model.train()
        for batch_idx, batch in enumerate(train_loader):
            if batch_idx >= 5:  # Just demo with 5 batches
                break
                
            optimizer.zero_grad()
            
            # Forward pass
            pred_pose = model(batch['image'], batch['imu'], batch['pwm'])
            loss = criterion(pred_pose, batch['pose'])
            
            # Backward pass
            loss.backward()
            optimizer.step()
            
            print(f"   Batch {batch_idx + 1}: Loss = {loss.item():.6f}")
        
        # Quick validation
        print("\n🧪 Running validation...")
        model.eval()
        val_losses = []
        
        with torch.no_grad():
            for batch_idx, batch in enumerate(val_loader):
                if batch_idx >= 3:  # Just a few validation batches
                    break
                    
                pred_pose = model(batch['image'], batch['imu'], batch['pwm'])
                loss = criterion(pred_pose, batch['pose'])
                val_losses.append(loss.item())
        
        avg_val_loss = np.mean(val_losses)
        print(f"✅ Average validation loss: {avg_val_loss:.6f}")
        
        print("\n🎯 Demo training completed!")
        print("   This was just a demonstration. For real training:")
        print("   - Increase epochs (100+)")
        print("   - Use larger batch sizes (16-32)")  
        print("   - Add data augmentation")
        print("   - Implement proper evaluation metrics")
        print("   - See ML_TRAINING_DEMO.md for complete examples")
        
        return True
        
    except Exception as e:
        print(f"❌ Error in training demo: {e}")
        return False

def main():
    """Main demo function"""
    print("🌊 VITO Dataset Demo - Visual-Inertial-Thruster Odometry")
    print("Real underwater robotics data for machine learning!")
    
    # Run all demos
    success = True
    success &= demo_dataset_loading()
    success &= demo_data_analysis()
    
    try:
        success &= demo_image_visualization()
    except ImportError:
        print("⚠️  Matplotlib not available, skipping visualization demo")
    
    success &= demo_simple_training()
    
    if success:
        print("\n" + "=" * 60)
        print("🎉 ALL DEMOS COMPLETED SUCCESSFULLY!")
        print("=" * 60)
        print("📚 Next steps:")
        print("   1. Check out ML_TRAINING_DEMO.md for detailed examples")
        print("   2. Examine the generated plots: vito_*.png")
        print("   3. Modify the training code for your specific needs")
        print("   4. Scale up training with more epochs and data")
        print("\n🚀 Happy training with real underwater data!")
    else:
        print("\n❌ Some demos failed. Please check the error messages above.")

if __name__ == "__main__":
    main()