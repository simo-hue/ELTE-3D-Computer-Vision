"""Small functions used verbatim in the stereo lessons."""
from pathlib import Path
import cv2
import numpy as np


def benchmark_camera(image, view_number, full_size_disparity_offset):
    # Middlebury publishes 3740 pixels at full size. These photographs are one third size.
    focal_pixels = 3740 / 3
    # Treat the central crop as centered. The exact absolute principal point is unpublished.
    height, width = image.shape[:2]
    # The published disparity offset spans four camera steps (views 1 and 5).
    shift_per_step = full_size_disparity_offset / (3 * 4)
    # A progressively more rightward principal point reduces measured left-minus-right disparity.
    horizontal_center = (width - 1) / 2 + (view_number - 3) * shift_per_step
    return np.array([[focal_pixels, 0, horizontal_center],
                     [0, focal_pixels, (height - 1) / 2], [0, 0, 1.0]])


def detect_features(image):
    # SIFT measures the variation of nearby intensities to describe each distinctive patch.
    grayscale = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    detector = cv2.SIFT_create(nfeatures=2400, contrastThreshold=0.02)
    return detector.detectAndCompute(grayscale, None)


def match_features(first_features, second_features, ratio_limit=0.75):
    # Request the two nearest descriptors so the runner-up measures ambiguity.
    candidates = cv2.BFMatcher(cv2.NORM_L2).knnMatch(first_features[1], second_features[1], k=2)
    # Keep a match only when its nearest descriptor is clearly better than the runner-up.
    distinctive = [pair[0] for pair in candidates if len(pair) == 2 and pair[0].distance < ratio_limit * pair[1].distance]
    # Give each target keypoint one identity, retaining its closest source descriptor.
    by_target = {}
    for match in sorted(distinctive, key=lambda match: match.distance):
        by_target.setdefault(match.trainIdx, match)
    return list(by_target.values())


def fundamental_inliers(first_pixels, second_pixels):
    # Test small samples and score how closely the remaining matches obey epipolar geometry.
    fundamental, accepted = cv2.findFundamentalMat(first_pixels, second_pixels, cv2.USAC_MAGSAC, 0.7, 0.999)
    if fundamental is None or accepted is None or accepted.sum() < 8:
        raise ValueError("Too few consistent matches to estimate the fundamental matrix.")
    return fundamental, accepted.ravel().astype(bool)


def viewing_rays(pixels, calibration):
    # Appending 1 makes a homogeneous pixel [u, v, 1].
    homogeneous = np.column_stack((pixels, np.ones(len(pixels))))
    # Undo the intrinsics to express each direction in camera coordinates.
    directions = np.linalg.solve(calibration, homogeneous.T).T
    return directions / np.linalg.norm(directions, axis=1, keepdims=True)


def midpoint(first_rays, second_rays, rotation, translation):
    # Express both the second camera center and its rays in camera one's frame.
    second_center = -rotation.T @ translation
    rotated_rays = second_rays @ rotation
    # For each match, solve a*d1 - b*d2 = C2 in least squares.
    systems = np.stack((first_rays, -rotated_rays), axis=2)
    distances = np.linalg.pinv(systems) @ second_center
    # Locate the two closest points on the viewing lines.
    first_ends = distances[:, :1] * first_rays
    second_ends = second_center + distances[:, 1:] * rotated_rays
    # Under pixel noise the lines miss each other. Split the gap evenly.
    return (first_ends + second_ends) / 2


def calibrated_refit(first_pixels, second_pixels, first_camera, second_camera):
    # Refit on robust F inliers with the additional constraints of a calibrated camera pair.
    first_rays = viewing_rays(first_pixels, first_camera)
    second_rays = viewing_rays(second_pixels, second_camera)
    first_normalized = first_rays[:, :2] / first_rays[:, 2:]
    second_normalized = second_rays[:, :2] / second_rays[:, 2:]
    # Express the pixel tolerance in normalized camera coordinates.
    essential, accepted = cv2.findEssentialMat(first_normalized, second_normalized, np.eye(3),
            method=cv2.RANSAC, prob=0.999, threshold=0.3 / first_camera[0, 0])
    if essential is None or essential.shape != (3, 3) or accepted.sum() < 8:
        raise ValueError("Too few consistent calibrated rays.")
    # Express the refined constraint in pixel coordinates for the common pose routine.
    fundamental = np.linalg.inv(second_camera).T @ essential @ np.linalg.inv(first_camera)
    return fundamental, accepted.ravel().astype(bool)


def select_pose(fundamental, first_calibration, second_calibration, first_pixels, second_pixels):
    # Move the epipolar constraint from pixel coordinates to calibrated directions.
    essential = second_calibration.T @ fundamental @ first_calibration
    first_rotation, second_rotation, direction = cv2.decomposeEssentialMat(essential)
    # Convert the measured pixels to unit rays once for all four candidates.
    first_rays = viewing_rays(first_pixels, first_calibration)
    second_rays = viewing_rays(second_pixels, second_calibration)
    candidates = []
    for rotation in (first_rotation, second_rotation):
        for sign in (1, -1):
            # Translation length is chosen as one baseline for this pair.
            translation = sign * direction.ravel()
            points = midpoint(first_rays, second_rays, rotation, translation)
            # A visible feature must have positive forward depth in BOTH cameras.
            second_points = points @ rotation.T + translation
            in_front = (points[:, 2] > 0) & (second_points[:, 2] > 0)
            candidates.append((int(in_front.sum()), rotation, translation, points, in_front))
    return max(candidates, key=lambda candidate: candidate[0]), [item[0] for item in candidates]


def project(points, calibration):
    # Apply the intrinsics and divide by the third coordinate (camera depth).
    homogeneous = points @ calibration.T
    return homogeneous[:, :2] / homogeneous[:, 2:]


def reconstruct_pair(first_features, second_features, first_camera, second_camera):
    matches = match_features(first_features, second_features)
    # Keep the feature IDs so the neighboring pair can identify the same physical points.
    first_ids = np.array([match.queryIdx for match in matches])
    second_ids = np.array([match.trainIdx for match in matches])
    first_pixels = np.float64([first_features[0][index].pt for index in first_ids])
    second_pixels = np.float64([second_features[0][index].pt for index in second_ids])
    fundamental, mask = fundamental_inliers(first_pixels, second_pixels)
    first_pixels, second_pixels = first_pixels[mask], second_pixels[mask]
    first_ids, second_ids = first_ids[mask], second_ids[mask]
    fundamental, accepted = calibrated_refit(first_pixels, second_pixels, first_camera, second_camera)
    first_pixels, second_pixels = first_pixels[accepted], second_pixels[accepted]
    first_ids, second_ids = first_ids[accepted], second_ids[accepted]
    pose, votes = select_pose(fundamental, first_camera, second_camera, first_pixels, second_pixels)
    _, rotation, translation, points, in_front = pose
    # Measure each midpoint's error in both photographs.
    first_error = np.linalg.norm(project(points, first_camera) - first_pixels, axis=1)
    second_error = np.linalg.norm(project(points @ rotation.T + translation, second_camera) - second_pixels, axis=1)
    # Small intersection angles amplify pixel errors into large depth errors.
    first_rays = viewing_rays(first_pixels, first_camera)
    second_rays = viewing_rays(second_pixels, second_camera) @ rotation
    cosines = np.sum(first_rays * second_rays, axis=1)
    angles = np.rad2deg(np.arccos(np.clip(cosines, -1, 1)))
    error = np.maximum(first_error, second_error)
    good = in_front & (angles > 0.35) & (error < 2)
    if good.sum() < 8:
        raise ValueError("Too few points have positive depth, parallax and small pixel error.")
    return points[good], first_ids[good], second_ids[good], first_pixels[good], error[good]


def fit_similarity(source, target):
    # Remove centroids before fitting a rotation and a single uniform scale.
    source_mean, target_mean = source.mean(axis=0), target.mean(axis=0)
    centered_source, centered_target = source - source_mean, target - target_mean
    if len(source) < 3 or np.linalg.matrix_rank(centered_source) < 2:
        raise ValueError("Registration needs three non-collinear corresponding 3D points.")
    # SVD gives the rotation maximizing agreement of the centered coordinates.
    left_axes, strengths, right_axes = np.linalg.svd(centered_target.T @ centered_source)
    # Correct reflections so the fitted rotation has determinant +1.
    signs = np.array([1., 1., np.linalg.det(left_axes @ right_axes)])
    rotation = (left_axes * signs) @ right_axes
    scale = (strengths @ signs) / np.sum(centered_source ** 2)
    # Map the source centroid exactly onto the target centroid.
    shift = target_mean - scale * rotation @ source_mean
    return scale, rotation, shift


def align_using_tracks(source, target):
    # Start with all shared tracks. Trim unusually large residuals before the final least-squares fit.
    keep = np.ones(len(source), bool)
    for iteration in range(3):
        scale, rotation, shift = fit_similarity(source[keep], target[keep])
        errors = np.linalg.norm(scale * source @ rotation.T + shift - target, axis=1)
        median = np.median(errors[keep])
        deviation = np.median(np.abs(errors[keep] - median))
        keep = errors <= median + max(3 * 1.4826 * deviation, 1e-8)
    return fit_similarity(source[keep], target[keep]), int(keep.sum())


def reconstruct_views(images, cameras, order):
    # Detect once per image so the same keypoint index can link two neighboring pairs.
    features = [detect_features(image) for image in images]
    world_points, rgb_colors, report = [], [], []
    previous_ids = {}
    for first, second in zip(order, order[1:]):
        points, first_ids, second_ids, pixels, errors = reconstruct_pair(features[first], features[second], cameras[first], cameras[second])
        # Each common feature ID names a local point and an already reconstructed world point.
        shared = [row for row, identity in enumerate(first_ids) if identity in previous_ids]
        retained = 0
        if world_points:
            targets = np.array([world_points[previous_ids[first_ids[row]]] for row in shared])
            transform, retained = align_using_tracks(points[shared], targets)
            scale, rotation, shift = transform
            points = scale * points @ rotation.T + shift
        # Transfer RGB from the undistorted first view at the measured feature location.
        columns, rows = np.rint(pixels).astype(int).T
        colors = images[first][rows, columns, ::-1]
        next_ids = {}
        for point, color, first_id, second_id in zip(points, colors, first_ids, second_ids):
            vertex = previous_ids.get(first_id)
            if vertex is None:
                vertex = len(world_points)
                world_points.append(point)
                rgb_colors.append(color)
            next_ids[second_id] = vertex
        previous_ids = next_ids
        report.append((first, second, len(points), retained, float(np.median(errors))))
    return np.array(world_points), np.array(rgb_colors), report
