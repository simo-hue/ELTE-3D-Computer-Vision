"""Display helpers only. Geometry and segmentation live in the lesson functions."""
import cv2
import numpy as np
import matplotlib.pyplot as plt


def show_images(images, titles):
    figure, axes = plt.subplots(1, len(images), figsize=(5 * len(images), 4), squeeze=False)
    for axis, image, title in zip(axes[0], images, titles):
        axis.imshow(cv2.cvtColor(image, cv2.COLOR_BGR2RGB) if image.ndim == 3 else image, cmap="gray")
        axis.set_title(title)
        axis.axis("off")
    figure.tight_layout()
    plt.show()


def show_cloud(points, colors=None, title="Measured points"):
    step = max(1, len(points) // 5000)
    sample = points[::step]
    figure = plt.figure(figsize=(7, 4))
    axes = figure.add_subplot(projection="3d")
    axes.scatter(*sample.T, c=sample[:, 2] if colors is None else colors[::step] / 255, s=2)
    axes.set(xlabel="X", ylabel="Y", zlabel="Z", title=title)
    axes.set_box_aspect(np.maximum(np.ptp(sample, axis=0), 1e-6))
    plt.show()
