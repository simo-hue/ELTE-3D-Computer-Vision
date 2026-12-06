# A practical route through the two ELTE 3D Computer Vision assignments

Unzip the entire folder, open **[00_start_here.ipynb](00_start_here.ipynb)** in Jupyter or VS Code, select **Python (pcd-seg)** on your Mac, and choose **Run All**. For a first pass, stop at each prediction and use Shift+Enter to check it. Every subsequent notebook starts from the included inputs. You can reopen a lesson with a fresh kernel. The saved figures and numbers show a completed example run.

Your course kernel already has the numerical packages. On another machine with Jupyter, notebook 00 can install missing Python packages into a writable environment once. For a new environment without Jupyter, install from `requirements.txt` and start `python -m jupyterlab` in the extracted folder. The notebooks load their images from disk. Keep the notebooks, Python files and data folder together.

## Practice sequence

| Lesson | Practice question | Evidence to inspect |
|---|---|---|
| [00 · Start here](00_start_here.ipynb) | How do row, column and RGB identify one pixel? | A ring at the selected coordinate |
| [01 · Read a depth frame](01_read_a_depth_frame.ipynb) | Where do the three measured coordinates come from? | PCD header, first record, 3D scatter |
| [02 · Models and distances](02_models_and_distances.ipynb) | How far is a point from a plane or a sphere? | Known answers and a degenerate sample |
| [03 · RANSAC and removal](03_ransac_and_removal.ipynb) | How can noisy data contain more than one surface? | Two recovered shelves and a real sphere mask |
| [04 · Segment and export](04_segment_and_export.ipynb) | How does the two-argument program produce a colored PLY? | Three executions, header checks and a yellow sphere |
| [05 · Pinhole and rays](05_pinhole_and_rays.ipynb) | Why can different depths give one pixel? | Known projections and identical back-projected rays |
| [06 · Zhang calibration](06_zhang_calibration.ipynb) | What do tilted chessboards tell us about the camera? | Corner overlays, K, distortion, held-out reprojection |
| [07 · Feature matches](07_feature_matches.ipynb) | Which repeated image detail should I trust? | Keypoints, descriptor distances, ratio sweep |
| [08 · Fundamental matrix](08_fundamental_matrix.ipynb) | Where can a corresponding pixel lie? | Epilines, inlier counts and a broken match |
| [09 · Pose and midpoint](09_pose_and_midpoint.ipynb) | Which pose puts the triangulated points in front? | Four candidate counts and reprojection on a photo |
| [10 · Registration and tracks](10_registration_and_tracks.ipynb) | How can two pairwise clouds share a coordinate system? | Recovered scale, shared IDs and held-out alignment |
| [11 · Reconstruction capstone](11_reconstruction_capstone.ipynb) | Can I trace a colored PLY vertex back to its source? | Three seven-view reconstructions and a calibrated five-view rehearsal |
| [12 · Optional refinement](12_bonus_reprojection.ipynb) | What changes if five views constrain each landmark? | Per-view pixel RMS before and after joint optimization |

**If you are working on the second assignment this week**, take 00 → 05 → 06 → 07 → 08 → 09 → 10 → 11. Add 12 for the optional optimization. For the first assignment take 00 → 01 → 02 → 03 → 04.

## Inputs and outputs

- **Depth frames.** Three real course PCD frames (`Frame4994`, `Frame7183`, `Frame9592`) are thinned by keeping every twelfth raw record. All original fields are preserved and the header describes the smaller sample. The lab rejects missing measurements and uses only XYZ for segmentation. Coordinates are in millimeters.
- **Calibration.** Four PNGs are quarter-dimension decodes of your `IMG_9568` through `IMG_9571` chessboard photographs. Their common stored orientation and working grid are preserved. Corner order uses 8 columns and 6 rows in square-side units.
- **Real multiview scenes.** The 21 supplied PNG photographs show Aloe, Cloth1 and Monopoly from seven physical camera positions each. They are the original third-size Middlebury images. Each scene includes its disparity crop offset. The lab uses the published focal length at this resolution and an approximate central principal point. No benchmark disparity map supplies the reconstructed points.
- **Same-camera rehearsal.** Five rendered JPEGs contain three textured surfaces at different depths. The textures come from the three benchmark scenes. The renderer used the measured chessboard camera matrix, matching pixel dimensions and a distortion warp. This controlled scene is the bridge between the calibration exercise and the multiview application. Small errors here demonstrate internal consistency with the simulated lens.
- **Outputs.** Lessons 04 and 11 regenerate seven ASCII PLY files under `outputs/`. Vertex rows contain XYZ and 8-bit RGB. The depth-frame outputs retain millimeters. The reconstructed outputs use the first pair's baseline as one unit. Registration scales later pairs into that frame. The final clouds are sparse and may show registration drift.

## Run the same applications from a terminal

Run these from the extracted directory using the same Python environment as Jupyter.

```bash
python segment_cloud.py data/clouds/Frame4994.pcd outputs/Frame4994.ply
python reconstruct_scene.py data/scenes/Monopoly outputs/Monopoly.ply
python reconstruct_scene.py data/virtual_camera outputs/same_camera_rehearsal.ply --chessboards data/boards
```

The segmentation CLI uses NumPy and the standard library. The reconstruction CLI adds OpenCV. Matplotlib is for the notebooks. SciPy is used only for the optional optimization. The numbered notebooks expose the key code directly. The shared functions under `practice/` let the applications run the same operations on another input.

## Course methods and practice choices

The lesson order follows `FIRST_ASSIGNMENT/request.md`, `SECOND_ASSIGNMENT/Request.md` and the worked notebooks under `SECOND_ASSIGNMENT/Teacher_material/`.

| Lecturer material | Where it is used |
|---|---|
| `3DCV_LineFitting_en`, `3DCV_RANSAC_en`, `3DCV_MultiRANSAC_en` | Orthogonal plane fits, score/refit consensus, then sequential removal. Adapted from 2D lines to 3D primitives. |
| `3DCV_PerspCamera_en`, `3DCV_Homography_en`, `3DCV_Calibration_en` | Projection and rays, planar constraints, chessboard refinement, joint calibration, and pixel error. |
| `3DCV_Stereo_Triangulation_en` | SIFT, ratio filtering, robust F, epilines, four essential-matrix poses, midpoint triangulation, reprojection and sampled colors. |
| `3DCV_PointRegistration_en` §3 | Optimal least-squares similarity with known correspondences. The shared-image feature IDs provide those correspondences. |

Local sphere sampling, noise multipliers, match uniqueness, pair order, calibrated refitting, overlap trimming and parallax cutoffs are practice implementation choices. Inspect their effects before adopting them for an assignment. The real benchmark sets come pre-rectified. The phone calibration is applied only to the same-camera rehearsal. For the assessed second assignment, the brief calls for calibration and scene images from the same camera and tests on three scenes. The practice data lets you learn the complete sequence immediately. Your final hand-in follows the actual brief, including its source, output and presentation requirements.

## Image credits

Middlebury College. 2006 stereo datasets, created by Brad Hiebert-Treuer, Sarri Al Nashashibi and Daniel Scharstein. The authors grant permission to use and publish the imagery and request citation of the associated research. Daniel Scharstein and Chris Pal, *Learning Conditional Random Fields for Stereo*, CVPR 2007.

[Dataset description and camera parameters](https://vision.middlebury.edu/stereo/data/scenes2006/) · [Dataset permissions and papers](https://vision.middlebury.edu/stereo/data/) · [Seven-view third-size archives](https://vision.middlebury.edu/stereo/data/scenes2006/ThirdSize/zip-7views/)
