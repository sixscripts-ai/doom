#!/usr/bin/env python3
"""
Script Name: file_organizer.py
Description: Organizes files in a directory by file type
Author: OKReaper Repository
Version: 1.0
Date: 2025-10-02
Dependencies: Python 3.6+
Usage: python file_organizer.py [directory_path]
"""

import os
import sys
import shutil
from pathlib import Path

def organize_files(directory):
    """
    Organize files in the given directory by file type.
    
    Args:
        directory (str): Path to the directory to organize
    """
    if not os.path.exists(directory):
        print(f"Error: Directory '{directory}' does not exist.")
        return False
    
    # File type mappings
    file_types = {
        'images': ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.svg', '.webp'],
        'documents': ['.pdf', '.doc', '.docx', '.txt', '.rtf', '.odt'],
        'spreadsheets': ['.xls', '.xlsx', '.csv', '.ods'],
        'presentations': ['.ppt', '.pptx', '.odp'],
        'archives': ['.zip', '.rar', '.7z', '.tar', '.gz', '.bz2'],
        'videos': ['.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv'],
        'audio': ['.mp3', '.wav', '.flac', '.aac', '.ogg', '.wma'],
        'code': ['.py', '.js', '.html', '.css', '.php', '.cpp', '.java', '.c']
    }
    
    directory_path = Path(directory)
    organized_count = 0
    
    print(f"Organizing files in: {directory}")
    
    for file_path in directory_path.iterdir():
        if file_path.is_file():
            file_extension = file_path.suffix.lower()
            
            # Find the appropriate category
            category = None
            for cat, extensions in file_types.items():
                if file_extension in extensions:
                    category = cat
                    break
            
            if category:
                # Create category directory if it doesn't exist
                category_dir = directory_path / category
                category_dir.mkdir(exist_ok=True)
                
                # Move file to category directory
                new_path = category_dir / file_path.name
                try:
                    shutil.move(str(file_path), str(new_path))
                    print(f"Moved: {file_path.name} -> {category}/")
                    organized_count += 1
                except Exception as e:
                    print(f"Error moving {file_path.name}: {e}")
    
    print(f"\nOrganization complete! Moved {organized_count} files.")
    return True

def main():
    if len(sys.argv) != 2:
        print("Usage: python file_organizer.py [directory_path]")
        print("Example: python file_organizer.py /home/user/Downloads")
        sys.exit(1)
    
    directory = sys.argv[1]
    organize_files(directory)

if __name__ == "__main__":
    main()