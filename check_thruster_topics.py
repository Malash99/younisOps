#!/usr/bin/env python3
"""
Check what thruster-related topics are available in the ROS bags
"""

import bagpy
from bagpy import bagreader
import pandas as pd
from pathlib import Path

def analyze_thruster_topics():
    """Analyze what thruster data is actually available"""
    print("Analyzing thruster-related topics in ROS bags...")
    
    dataset_path = Path("Dataset/Raw_Dataset/Dumbbell path")
    bag_files = list(dataset_path.glob("*.bag"))
    
    if not bag_files:
        print("No bag files found!")
        return
    
    # Test with first bag file
    test_bag = bag_files[0]
    print(f"Analyzing: {test_bag.name}")
    
    try:
        bag = bagreader(str(test_bag))
        topic_table = bag.topic_table
        
        print(f"\nAll topics in bag:")
        for _, row in topic_table.iterrows():
            topic_name = row['Topics']
            msg_count = row['Message Count'] if 'Message Count' in row else 'unknown'
            msg_type = row['Types'] if 'Types' in row else 'unknown'
            frequency = row['Frequency'] if 'Frequency' in row else 'unknown'
            
            print(f"  {topic_name}")
            print(f"    Messages: {msg_count}, Type: {msg_type}, Freq: {frequency} Hz")
        
        print(f"\n" + "="*50)
        print("THRUSTER-RELATED TOPICS:")
        print("="*50)
        
        # Look for thruster/actuator related topics
        thruster_topics = []
        actuator_topics = []
        setpoint_topics = []
        mavros_topics = []
        
        for _, row in topic_table.iterrows():
            topic_name = row['Topics']
            
            if 'thrust' in topic_name.lower():
                thruster_topics.append(topic_name)
            elif 'actuator' in topic_name.lower() or 'rc' in topic_name.lower():
                actuator_topics.append(topic_name)
            elif 'setpoint' in topic_name.lower():
                setpoint_topics.append(topic_name)
            elif 'mavros' in topic_name.lower():
                mavros_topics.append(topic_name)
        
        print(f"Thruster topics: {thruster_topics}")
        print(f"Actuator topics: {actuator_topics}")
        print(f"Setpoint topics: {setpoint_topics}")
        print(f"MAVLink topics: {mavros_topics}")
        
        # Analyze the most promising topics
        promising_topics = []
        if setpoint_topics:
            promising_topics.extend(setpoint_topics)
        if actuator_topics:
            promising_topics.extend(actuator_topics)
        if thruster_topics:
            promising_topics.extend(thruster_topics)
        
        if promising_topics:
            print(f"\nAnalyzing promising topics...")
            
            for topic in promising_topics[:3]:  # Analyze first 3
                print(f"\n--- {topic} ---")
                try:
                    topic_data = bag.message_by_topic(topic)
                    
                    if isinstance(topic_data, str):
                        df = pd.read_csv(topic_data)
                    else:
                        df = topic_data
                    
                    print(f"Data shape: {df.shape}")
                    print(f"Columns: {df.columns.tolist()}")
                    
                    if len(df) > 0:
                        print(f"First row:")
                        print(df.iloc[0])
                
                except Exception as e:
                    print(f"Error analyzing {topic}: {e}")
        
        else:
            print("\nNo obvious thruster topics found.")
            print("The dataset may use:")
            print("- PWM commands to individual thrusters")
            print("- High-level navigation setpoints") 
            print("- Internal flight controller commands")
        
    except Exception as e:
        print(f"Error analyzing bag: {e}")
        import traceback
        traceback.print_exc()

def main():
    print("="*60)
    print("THRUSTER TOPIC ANALYSIS")
    print("="*60)
    analyze_thruster_topics()

if __name__ == "__main__":
    main()