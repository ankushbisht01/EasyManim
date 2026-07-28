import os
import subprocess
import pytest
from pathlib import Path

def test_video_rendering(tmp_path):
    # Test that `easy render` successfully renders a video
    import shutil
    # Copy the scene file to tmp_path
    scene_file = tmp_path / "simple_scene.py"
    shutil.copy("tests/test_video/simple_scene.py", scene_file)
    
    scene_name = "SimpleScene"
    
    command = [
        "easy", "render",
        str(scene_file),
        scene_name,
        "--quality", "low"
    ]
    
    result = subprocess.run(command, capture_output=True, text=True, cwd=tmp_path)
    
    # Verify command succeeded
    assert result.returncode == 0, f"Render failed:\nSTDOUT: {result.stdout}\nSTDERR: {result.stderr}"
    
    # Verify the video was created
    expected_video_path = tmp_path / "media" / "videos" / "simple_scene" / "480p15" / f"{scene_name}.mp4"
    assert expected_video_path.exists(), f"Expected video not found at {expected_video_path}"
