#!/usr/bin/env python3
"""
Verify exact topics and specifications in bag files
"""

import os
import struct
from pathlib import Path

def search_for_exact_topics(bag_path, target_topics):
    """Search for exact topic names in bag file"""
    found_topics = {}
    
    try:
        with open(bag_path, 'rb') as f:
            # Read larger chunk for thorough search
            data = f.read(100 * 1024 * 1024)  # 100MB
            text = data.decode('utf-8', errors='ignore')
            
            print(f"Searching {os.path.basename(bag_path)}...")
            
            # Search for each target topic
            for topic in target_topics:
                if topic in text:
                    found_topics[topic] = True
                    print(f"  ✓ FOUND: {topic}")
                    
                    # Try to find message type for this topic
                    topic_pos = text.find(topic)
                    if topic_pos != -1:
                        # Search around the topic for type information
                        start = max(0, topic_pos - 500)
                        end = min(len(text), topic_pos + 500)
                        context = text[start:end]
                        
                        # Look for message type patterns
                        if 'sensor_msgs/Image' in context:
                            found_topics[topic] = 'sensor_msgs/Image'
                        elif 'sensor_msgs/Imu' in context:
                            found_topics[topic] = 'sensor_msgs/Imu'
                        elif 'sensor_msgs/FluidPressure' in context:
                            found_topics[topic] = 'sensor_msgs/FluidPressure'
                        elif 'mavros_msgs' in context:
                            found_topics[topic] = 'mavros_msgs/*'
                        else:
                            found_topics[topic] = 'DETECTED'
                else:
                    print(f"  ✗ NOT FOUND: {topic}")
                    
        return found_topics
        
    except Exception as e:
        print(f"Error searching {bag_path}: {e}")
        return {}

def main():
    dataset_path = "Dataset/Raw_Dataset/Dumbbell path"
    
    # Target topics to search for
    target_topics = [
        # Alphasense cameras
        "/alphasense_driver_ros/cam0",
        "/alphasense_driver_ros/cam1", 
        "/alphasense_driver_ros/cam2",
        "/alphasense_driver_ros/cam3",
        "/alphasense_driver_ros/cam4",
        
        # IMU topics
        "/alphasense_driver_ros/imu",
        "/mavros/imu/data",
        
        # Additional sensors
        "/mavros/imu/static_pressure",
        "/mavros/rc/out",
        
        # Other possible topics
        "/rosout",
        "/tf",
        "/tf_static"
    ]
    
    print("="*60)
    print("VERIFYING EXACT TOPICS IN BAG FILES")
    print("="*60)
    
    bag_files = list(Path(dataset_path).glob("*.bag"))
    print(f"Analyzing {len(bag_files)} bag files...\n")
    
    all_found_topics = {}
    
    # Check first 3 bag files thoroughly
    for i, bag_file in enumerate(bag_files[:3]):
        print(f"--- BAG FILE {i+1}: {bag_file.name} ---")
        found_topics = search_for_exact_topics(str(bag_file), target_topics)
        
        # Merge results
        for topic, msg_type in found_topics.items():
            if topic not in all_found_topics:
                all_found_topics[topic] = msg_type
            
        print()
    
    # Summary of findings
    print("="*60)
    print("VERIFICATION RESULTS SUMMARY")
    print("="*60)
    
    # Cameras
    print("CAMERA TOPICS:")
    camera_topics = [t for t in target_topics if 'cam' in t]
    cameras_found = 0
    for topic in camera_topics:
        if topic in all_found_topics:
            print(f"  ✓ {topic}: {all_found_topics[topic]}")
            cameras_found += 1
        else:
            print(f"  ✗ {topic}: NOT DETECTED")
    
    print(f"CAMERA SUMMARY: {cameras_found}/5 camera topics found")
    
    # IMUs
    print("\\nIMU TOPICS:")
    imu_topics = [t for t in target_topics if 'imu' in t]
    imus_found = 0
    for topic in imu_topics:
        if topic in all_found_topics:
            print(f"  ✓ {topic}: {all_found_topics[topic]}")
            imus_found += 1
        else:
            print(f"  ✗ {topic}: NOT DETECTED")
    
    print(f"IMU SUMMARY: {imus_found}/{len(imu_topics)} IMU topics found")
    
    # Other sensors
    print("\\nOTHER SENSORS:")
    other_topics = [t for t in target_topics if 'pressure' in t or 'rc' in t]
    others_found = 0
    for topic in other_topics:
        if topic in all_found_topics:
            print(f"  ✓ {topic}: {all_found_topics[topic]}")
            others_found += 1
        else:
            print(f"  ✗ {topic}: NOT DETECTED")
    
    # Additional topics found
    print("\\nADDITIONAL TOPICS:")
    additional_topics = [t for t in all_found_topics.keys() if t not in target_topics[:9]]
    if additional_topics:
        for topic in additional_topics:
            print(f"  + {topic}: {all_found_topics[topic]}")
    else:
        print("  None detected")
    
    # Final assessment
    print("\\n" + "="*60)
    print("SPECIFICATION VERIFICATION")
    print("="*60)
    
    total_expected = 9  # 5 cameras + 2 IMUs + 2 other sensors
    total_found = len([t for t in all_found_topics if t in target_topics[:9]])
    
    print(f"Expected topics: {total_expected}")
    print(f"Found topics: {total_found}")
    print(f"Detection rate: {100*total_found/total_expected:.1f}%")
    
    if cameras_found >= 2:
        print("✓ Multi-camera system CONFIRMED")
    else:
        print("✗ Multi-camera system NOT CONFIRMED")
        
    if imus_found >= 1:
        print("✓ IMU system CONFIRMED") 
    else:
        print("✗ IMU system NOT CONFIRMED")
    
    # Save results
    with open("topic_verification_results.txt", "w") as f:
        f.write("TOPIC VERIFICATION RESULTS\\n")
        f.write("="*50 + "\\n\\n")
        for topic, msg_type in all_found_topics.items():
            f.write(f"{topic}: {msg_type}\\n")
    
    print(f"\\nResults saved to: topic_verification_results.txt")

if __name__ == "__main__":
    main()