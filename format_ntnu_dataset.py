#!/usr/bin/env python3
"""
NTNU Dataset Formatter

This script converts raw NTNU underwater dataset sequences into a standardized format
compatible with visual odometry tools like DPVO and evaluation tools like evo.

The script transforms the NTNU dataset structure into a TUM-like format with:
- Organized image directory
- Standardized camera calibration file
- Ground truth poses in TUM format
- Timestamp mapping file

Author: Generated for underwater robotics research
"""

import os
import shutil
import argparse
import pandas as pd
import yaml
from pathlib import Path
import sys


def setup_output_directory(output_path):
    """
    Create the output directory structure and handle existing directories.
    
    Args:
        output_path (str): Path to the output directory
        
    Returns:
        bool: True if setup successful, False otherwise
    """
    output_dir = Path(output_path)
    
    if output_dir.exists():
        print(f"⚠️  Warning: Output directory '{output_path}' already exists!")
        response = input("Do you want to continue? This will overwrite existing files. (y/N): ")
        if response.lower() != 'y':
            print("❌ Operation cancelled.")
            return False
        print("🔄 Proceeding with overwrite...")
    
    # Create main directory and subdirectories
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / "images").mkdir(exist_ok=True)
        print(f"✅ Created output directory structure at: {output_path}")
        return True
    except Exception as e:
        print(f"❌ Error creating output directory: {e}")
        return False


def process_images(input_path, output_path):
    """
    Copy all images from the source cam0/data/ directory to the output images/ directory.
    
    Args:
        input_path (str): Path to the raw NTNU sequence directory
        output_path (str): Path to the output directory
        
    Returns:
        int: Number of images processed
    """
    source_images_dir = Path(input_path) / "cam0" / "data"
    dest_images_dir = Path(output_path) / "images"
    
    if not source_images_dir.exists():
        print(f"❌ Error: Source images directory not found: {source_images_dir}")
        return 0
    
    print(f"🖼️  Processing images from: {source_images_dir}")
    
    image_count = 0
    try:
        for image_file in source_images_dir.glob("*.png"):
            dest_file = dest_images_dir / image_file.name
            shutil.copy2(image_file, dest_file)
            image_count += 1
        
        print(f"✅ Copied {image_count} images to: {dest_images_dir}")
        return image_count
    
    except Exception as e:
        print(f"❌ Error processing images: {e}")
        return 0


def process_timestamps(input_path, output_path):
    """
    Process the cam0/data.csv file and create timestamps.txt in TUM format.
    
    Args:
        input_path (str): Path to the raw NTNU sequence directory
        output_path (str): Path to the output directory
        
    Returns:
        bool: True if processing successful, False otherwise
    """
    csv_file = Path(input_path) / "cam0" / "data.csv"
    timestamps_file = Path(output_path) / "timestamps.txt"
    
    if not csv_file.exists():
        print(f"❌ Error: Timestamp CSV file not found: {csv_file}")
        return False
    
    print(f"⏱️  Processing timestamps from: {csv_file}")
    
    try:
        # Read the CSV file
        df = pd.read_csv(csv_file)
        
        # Check for required columns
        if '%time' not in df.columns or 'filename' not in df.columns:
            print(f"❌ Error: CSV file missing required columns ('%time', 'filename')")
            print(f"Available columns: {list(df.columns)}")
            return False
        
        # Create timestamps.txt file
        with open(timestamps_file, 'w') as f:
            for _, row in df.iterrows():
                # Convert nanoseconds to seconds
                timestamp_seconds = row['%time'] / 1e9
                filename = row['filename']
                f.write(f"{timestamp_seconds:.9f} {filename}\n")
        
        print(f"✅ Created timestamps file with {len(df)} entries: {timestamps_file}")
        return True
        
    except Exception as e:
        print(f"❌ Error processing timestamps: {e}")
        return False


def process_ground_truth(input_path, output_path):
    """
    Process the mocap_data.csv file and create groundtruth.txt in TUM format.
    
    Args:
        input_path (str): Path to the raw NTNU sequence directory
        output_path (str): Path to the output directory
        
    Returns:
        bool: True if processing successful, False otherwise
    """
    mocap_file = Path(input_path) / "mocap_data.csv"
    groundtruth_file = Path(output_path) / "groundtruth.txt"
    
    if not mocap_file.exists():
        print(f"❌ Error: MOCAP data file not found: {mocap_file}")
        return False
    
    print(f"🎯 Processing ground truth from: {mocap_file}")
    
    try:
        # Read the MOCAP CSV file
        df = pd.read_csv(mocap_file)
        
        # Expected columns for pose data
        required_cols = [
            '%time',
            'field.pose.position.x', 'field.pose.position.y', 'field.pose.position.z',
            'field.pose.orientation.x', 'field.pose.orientation.y', 
            'field.pose.orientation.z', 'field.pose.orientation.w'
        ]
        
        # Check for required columns
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            print(f"❌ Error: CSV file missing required columns: {missing_cols}")
            print(f"Available columns: {list(df.columns)}")
            return False
        
        # Create groundtruth.txt file in TUM format
        with open(groundtruth_file, 'w') as f:
            for _, row in df.iterrows():
                # Convert nanoseconds to seconds
                timestamp_seconds = row['%time'] / 1e9
                
                # Extract position and orientation
                tx = row['field.pose.position.x']
                ty = row['field.pose.position.y']
                tz = row['field.pose.position.z']
                qx = row['field.pose.orientation.x']
                qy = row['field.pose.orientation.y']
                qz = row['field.pose.orientation.z']
                qw = row['field.pose.orientation.w']
                
                # Write in TUM format: timestamp tx ty tz qx qy qz qw
                f.write(f"{timestamp_seconds:.9f} {tx} {ty} {tz} {qx} {qy} {qz} {qw}\n")
        
        print(f"✅ Created ground truth file with {len(df)} poses: {groundtruth_file}")
        return True
        
    except Exception as e:
        print(f"❌ Error processing ground truth: {e}")
        return False


def process_calibration(input_path, output_path):
    """
    Process the cam0/sensor.yaml file and create calibration.txt with camera intrinsics.
    
    Args:
        input_path (str): Path to the raw NTNU sequence directory
        output_path (str): Path to the output directory
        
    Returns:
        bool: True if processing successful, False otherwise
    """
    yaml_file = Path(input_path) / "cam0" / "sensor.yaml"
    calibration_file = Path(output_path) / "calibration.txt"
    
    if not yaml_file.exists():
        print(f"❌ Error: Camera calibration file not found: {yaml_file}")
        return False
    
    print(f"📷 Processing camera calibration from: {yaml_file}")
    
    try:
        # Read the YAML file
        with open(yaml_file, 'r') as f:
            calibration_data = yaml.safe_load(f)
        
        # Extract intrinsics - they should be under 'intrinsics' key
        if 'intrinsics' not in calibration_data:
            print(f"❌ Error: 'intrinsics' key not found in YAML file")
            print(f"Available keys: {list(calibration_data.keys())}")
            return False
        
        intrinsics = calibration_data['intrinsics']
        
        # Intrinsics should be a list of 4 values: [fx, fy, cx, cy]
        if not isinstance(intrinsics, list) or len(intrinsics) != 4:
            print(f"❌ Error: Intrinsics should be a list of 4 values, got: {intrinsics}")
            return False
        
        fx, fy, cx, cy = intrinsics
        
        # Create calibration.txt file
        with open(calibration_file, 'w') as f:
            f.write(f"{fx} {fy} {cx} {cy}\n")
        
        print(f"✅ Created calibration file: {calibration_file}")
        print(f"   Camera intrinsics: fx={fx}, fy={fy}, cx={cx}, cy={cy}")
        return True
        
    except Exception as e:
        print(f"❌ Error processing calibration: {e}")
        return False


def main():
    """
    Main function that orchestrates the dataset formatting process.
    """
    parser = argparse.ArgumentParser(
        description="Convert raw NTNU dataset to standardized format for visual odometry tools",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python format_ntnu_dataset.py --input_path /path/to/raw_ntnu_seq --output_path /path/to/processed_seq
  python format_ntnu_dataset.py -i ./raw_data/sequence01 -o ./processed_data/sequence01
        """
    )
    
    parser.add_argument(
        "--input_path", "-i",
        required=True,
        help="Path to the raw NTNU sequence directory"
    )
    
    parser.add_argument(
        "--output_path", "-o",
        required=True,
        help="Path to the new directory where processed data will be saved"
    )
    
    args = parser.parse_args()
    
    input_path = Path(args.input_path)
    output_path = args.output_path
    
    # Validate input directory
    if not input_path.exists():
        print(f"❌ Error: Input directory does not exist: {input_path}")
        sys.exit(1)
    
    print("🚀 Starting NTNU Dataset Formatting Process")
    print(f"📂 Input:  {input_path}")
    print(f"📂 Output: {output_path}")
    print("=" * 60)
    
    # Step 1: Setup output directory
    if not setup_output_directory(output_path):
        sys.exit(1)
    
    # Step 2: Process images
    image_count = process_images(input_path, output_path)
    if image_count == 0:
        print("⚠️  Warning: No images were processed")
    
    # Step 3: Process timestamps
    if not process_timestamps(input_path, output_path):
        print("⚠️  Warning: Failed to process timestamps")
    
    # Step 4: Process ground truth
    if not process_ground_truth(input_path, output_path):
        print("⚠️  Warning: Failed to process ground truth data")
    
    # Step 5: Process calibration
    if not process_calibration(input_path, output_path):
        print("⚠️  Warning: Failed to process camera calibration")
    
    print("=" * 60)
    print("🎉 Dataset formatting completed!")
    print(f"📊 Processed dataset available at: {output_path}")
    print("\nOutput structure:")
    print(f"  {output_path}/")
    print(f"  ├── images/           # {image_count} image files")
    print(f"  ├── calibration.txt   # Camera intrinsics")
    print(f"  ├── groundtruth.txt   # Ground truth poses in TUM format")
    print(f"  └── timestamps.txt    # Image timestamps in TUM format")
    print("\n✅ Ready for use with visual odometry tools!")


if __name__ == "__main__":
    main()