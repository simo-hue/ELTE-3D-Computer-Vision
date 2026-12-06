"""Reconstruct a bundled Middlebury scene using its rectified camera model."""
import argparse
from pathlib import Path
import cv2
from practice.io_utils import write_ply
from practice.stereo import benchmark_camera, reconstruct_views


def load_scene(folder):
    folder = Path(folder)
    images = [cv2.imread(str(folder / f"view{index}.png")) for index in range(7)]
    if any(image is None for image in images):
        raise ValueError("Expected view0.png through view6.png in the scene folder.")
    offset = float((folder / "dmin.txt").read_text())
    cameras = [benchmark_camera(image, index, offset) for index, image in enumerate(images)]
    return images, cameras


def load_same_camera(folder, board_folder):
    from practice.camera import board_measurements, fit_camera
    boards, observations = board_measurements(sorted(Path(board_folder).glob("*.png")))
    _, calibration, distortion, _, _ = fit_camera(boards, observations)
    paths = sorted(Path(folder).glob("*.jpg"))
    if len(paths) < 5:
        raise ValueError("This practice path expects at least five ordered JPG images.")
    images = [cv2.imread(str(path)) for path in paths]
    if any(image.shape != boards[0].shape for image in images):
        raise ValueError("Use the same image dimensions for calibration and reconstruction.")
    # Keep the calibrated grid when removing distortion, so the same matrix applies.
    corrected = [cv2.undistort(image, calibration, distortion, None, calibration) for image in images]
    return corrected, [calibration] * len(corrected)


def run_scene(folder, destination, board_folder=None):
    # Wider steps improve parallax while overlapping pairs still share an entire view.
    if board_folder is None:
        images, cameras = load_scene(folder)
        order = [0, 2, 4, 6, 3, 1, 5]
    else:
        images, cameras = load_same_camera(folder, board_folder)
        order = list(range(len(images)))
    points, colors, report = reconstruct_views(images, cameras, order)
    write_ply(destination, points, colors)
    return points, colors, report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Reconstruct one seven-view practice scene.")
    parser.add_argument("scene_folder")
    parser.add_argument("output_ply")
    parser.add_argument("--chessboards", help="Board PNG folder for same-camera JPG views")
    arguments = parser.parse_args()
    cloud, colors, report = run_scene(arguments.scene_folder, arguments.output_ply, arguments.chessboards)
    print(f"{len(cloud):,} colored vertices from {len(report)} registered pairs.")
