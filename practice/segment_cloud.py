"""Usage: python segment_cloud.py input.pcd output.ply"""
import argparse
from practice.io_utils import read_pcd, write_ply
from practice.segmentation import label_colors, segment

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Segment one sphere and supported planes.")
    parser.add_argument("input_pcd")
    parser.add_argument("output_ply")
    arguments = parser.parse_args()
    points = read_pcd(arguments.input_pcd)
    labels, sphere, noise = segment(points)
    write_ply(arguments.output_ply, points, label_colors(labels))
    print(f"{len(points):,} vertices | {sum(labels == -1)} sphere points | "
          f"{labels.max()} planes | radius {sphere[1]:.1f} mm | noise {noise:.2f} mm")
