import cv2
import os
from tkinter import Tk
from tkinter.filedialog import askopenfilename

# Hide the main tkinter window
Tk().withdraw()

# Let the user pick a video file
video_path = askopenfilename(title="Select a video file", filetypes=[("Video files", "*.mp4 *.avi *.mov")])

if not video_path:
    print("No video selected. Exiting...")
    exit()

# Create folder for frames
output_folder = "frames"
if not os.path.exists(output_folder):
    os.makedirs(output_folder)

# Open video
cap = cv2.VideoCapture(video_path)
frame_count = 0

while True:
    ret, frame = cap.read()
    if not ret:
        break
    # Save each frame as PNG
    frame_filename = os.path.join(output_folder, f"frame_{frame_count:04d}.png")
    cv2.imwrite(frame_filename, frame)
    frame_count += 1

cap.release()
print(f"Done! {frame_count} frames saved in '{output_folder}' folder.")
