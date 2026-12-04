# How do iPhone photos become a colored 3D point cloud?

A question-and-answer companion to [Assignment.ipynb](Assignment.ipynb). Imagine photographing a cereal box with a small red star printed near a corner. We will follow that star from a pixel in the first photo to a colored dot in the final file.

**Jump to a topic**

[Assignment and basic concepts](#1-what-are-we-trying-to-recover) · [Camera calibration](#2-how-do-we-learn-what-a-pixel-means-for-this-iphone) · [Finding the same detail](#3-how-does-the-notebook-recognize-the-same-detail-in-different-photos) · [Camera motion](#4-how-do-two-sets-of-matching-pixels-reveal-camera-motion) · [Triangulating a point](#5-how-does-a-match-become-one-3d-point) · [Merging the clouds](#6-how-do-four-pairwise-clouds-become-one-cloud) · [Outputs and troubleshooting](#7-what-do-the-outputs-tell-us)

## 1. What are we trying to recover?

### Why five pictures?

**The assignment brief specifies at least five input images. This notebook applies that minimum to each scene and tests three different scenes.** The geometry itself can recover a point from two suitable views. Five ordered photos, A through E, give this notebook four reconstructions (AB, BC, CD and DE). AB establishes the first cloud. We then align and merge BC, CD and DE into it. That lets us estimate depth and practice joining reconstructions.

The three counts serve different purposes.

| Count | What is being counted? | Why does it matter? |
|---|---|---|
| At least 5 | Photos of **each scene** | The notebook’s interpretation of the brief. More views are allowed. |
| 3 consecutive views | Photos sharing some of the **same features** | These features connect one pair’s cloud to the next. Other features can appear in just two photos and still contribute points. |
| 4 in the current dataset | Separate **chessboard** photos | These estimate the camera model once. They serve a different purpose from photos of the three scenes. |

### What is a pixel, and what is missing from it?

A digital photo is a rectangular grid of color samples called pixels. The star might be at column 800, row 450. Those two numbers tell us where to look in the photo. The star could be small and close or large and far away. A single pixel locates a direction from the camera. We still need the distance along that direction.

### How does moving the camera give us depth?

Hold up a finger in front of a distant wall and look through one eye, then the other. The finger appears to shift against the wall. This change with viewpoint is **parallax**. Moving one phone between exposures gives us two viewpoints in the same way. The distance between their camera centers is the **baseline**. A sideways step makes nearby and distant details shift by different amounts. Turning the phone in place changes where things appear but leaves the rays starting at the same center.

### What is a point cloud? Why will my cereal box have gaps?

A point cloud is a list of positions in space, each given by three numbers, usually called X, Y and Z. We also store a color for each position. The notebook reconstructs recognizable details such as corners of letters and printed artwork. A plain white side offers few distinctive details, so the resulting **sparse** cloud can show the lettering and edges with gaps between them. The file contains individual points. A solid surface would also need a way to connect or fill them.

### Which decisions came from the assignment, the lecturer and this notebook?

| Origin | Decisions |
|---|---|
| Assignment brief | Calibrate the camera, reconstruct and visualize the stages, test three scenes, export colored PLYs and submit the source and clouds together. All-image reprojection optimization is a bonus. |
| Lecturer’s calibration practical, §§8–9 | Planar chessboard, automatic inner corners, subpixel refinement, joint calibration, reprojection checks and undistortion. |
| Lecturer’s stereo practical, §§3–9 | SIFT features, descriptor ratio test, robust fundamental matrix, epipolar lines, essential-matrix decomposition, positive-depth pose selection, midpoint triangulation and color from the image. |
| Lecturer’s registration practical, §3 | Least-squares similarity alignment when corresponding 3D points are known. |
| **Adaptations in this notebook** | Read the iPhone JPEGs in stored orientation at quarter dimensions, process adjacent pairs, reuse keypoint IDs across a shared image, choose one match per target ID, filter unstable points and append newly observed tracks. The 5,000-feature setting, 1° ray-angle filter and 3-pixel reprojection cutoff are implementation choices. |

The main addition beyond the supplied two-view example is how the notebook **finds the corresponding 3D points** needed by the supplied registration method. The numerical settings and their effects are explained below. The local references are [the brief](Request.md), [camera calibration](Teacher_material/3DCV_Calibration_en.ipynb), [stereo triangulation](Teacher_material/3DCV_Stereo_Triangulation_en.ipynb) and [point set registration](Teacher_material/3DCV_PointRegistration_en.ipynb).

## 2. How do we learn what a pixel means for this iPhone?

### What is a camera model, starting from the simplest one?

Imagine light passing through a tiny hole. In this **pinhole model**, a 3D point with camera coordinates $(X,Y,Z)$ projects to the pixel $(u,v)$ according to

$$
u=f_x X/Z+c_x,\qquad v=f_y Y/Z+c_y.
$$

Here $Z$ is forward distance, $X$ points right and $Y$ points down. The pair $(c_x,c_y)$ is the **principal point**, where the camera’s forward axis meets the image. The focal lengths $f_x,f_y$ set the pixel scale. For example, with $f_x=1000$ pixels, a point 0.1 m to the right and 2 m ahead appears 50 pixels to the right of $c_x$. Move it to 4 m ahead and that offset becomes 25 pixels.

### What are intrinsics, extrinsics and the matrix K?

A **matrix** is a rectangular array of numbers used here to express a coordinate transformation. **Intrinsics** describe the camera’s internal projection. The notebook stores four of them in $K$.

$$
K=\begin{bmatrix} f_x&0&c_x \\ 0&f_y&c_y \\ 0&0&1 \end{bmatrix}.
$$

**Extrinsics** describe how the scene is situated relative to the camera. A rotation $R$ changes the directions of the axes. A translation $t$ shifts the origin. Together they give $X_{camera}=R X_{world}+t$. During calibration, the board supplies the world coordinates. Each photo has its own pose and shares the same camera intrinsics. The board poses apply only to the board photos. We estimate the relative poses of the scene photos later.

### Why use a chessboard with 8 × 6 corners? Do I need the square size?

The supplied pattern has 9 × 7 squares. Between them are 8 × 6 intersections where four squares meet, giving **48 inner corners**. Each has a known position relative to its neighbors. The notebook labels them $(0,0,0)$, $(1,0,0)$ and so on in units of one square. The last coordinate stays zero because the board is flat. Knowing the physical square size would let us express the board translations in centimeters. Square units are sufficient for estimating $K$ in pixels.

### Why use all four calibration photos? Could one sharp photo suffice?

Each view of a flat board gives a mapping from its plane to the photo, called a **homography**. Several camera models can explain the same single mapping. Tilting the board changes how its perpendicular rows and columns project, providing different constraints on a shared $K$. This is the idea behind Zhang’s calibration method. The notebook asks for at least three detected grids in different orientations. More varied views, including corners near the image edges, help constrain distortion.

In this set, IMG_9568 gives a large, nearly front-facing grid that is easy to inspect. IMG_9569 gives another front view at a different size. IMG_9570 and IMG_9571 supply the stronger tilts. All four contain the full grid. The best photo for illustrating the corners and the best set for fitting a camera answer different questions.

### How does the code detect a corner more precisely than one pixel?

First, `findChessboardCorners` looks for the full alternating pattern in a grayscale image. Then `cornerSubPix` uses intensity changes around each candidate to estimate the intersection between pixel centers. An answer such as $(320.4,195.7)$ is meaningful because several nearby pixels record the same edge. The window extends 7 pixels on either side, giving a 15 × 15 neighborhood. Here refinement stops after 50 iterations or when the update falls below 0.001 pixel. These settings control when refinement stops. Actual measurement accuracy depends on the image. A partial grid is skipped so the rows of board coordinates and measurements stay paired.

### What does calibrateCamera actually fit, and what is lens distortion?

The lens and image processing can shift a point away from its ideal pinhole pixel. The OpenCV model uses three **radial** coefficients for changes with distance from the optical center and two **tangential** coefficients for asymmetric shifts. Their stored order is $(k_1,k_2,p_1,p_2,k_3)$. Starting with the known grids and measured pixels, `calibrateCamera` estimates $K$, the coefficients, and each board pose. It refines them together to reduce the sum of squared distances between predicted and observed corners. This is the lecturer’s practical OpenCV route.

### Why 1×, the same JPEG settings, quarter size and stored orientation?

We want one camera model for the entire project. Switching lens, digital crop or image dimensions changes how directions map onto pixels. Use the same main lens, zoom and framing settings for the chessboard and scenes. The four originals store **5712 × 4284** pixels. Three also carry a portrait display tag. Ignoring that tag keeps the same stored axes in every image, even if a preview looks sideways.

Decoding at one quarter of each dimension gives **1428 × 1071**, or one sixteenth as many pixels to process. We calibrate and reconstruct at that size, so there is no separate conversion of $K$. The 1- and 3-pixel thresholds later in the notebook refer to this working image. The smaller chessboard previews are for display only. Matching dimensions are a useful check, although two photos can share dimensions and still come from different lenses or crops.

### What do the current calibration numbers tell me?

The fitted $f_x$ and $f_y$ are about **1049 pixels**, with a principal point near **(718, 534)**. The horizontal and vertical focal lengths have similar values, and the principal point lies close to the middle of the working image. The code projects all 192 measured corners back into their photos. For each corner it squares the horizontal and vertical errors and adds them. It averages those squared distances over the corners and takes the square root. This gives the **root mean square (RMS) reprojection error**, here **0.393 working pixels**.

That number measures agreement on the four photos used for the fit. To check prediction on a fresh board photo, keep $K$ and the distortion fixed, estimate only that board’s pose, and measure its corner errors. The lecturer demonstrates held-out testing in calibration §9.6. The current notebook reports the fitted-view errors.

### Why undistort before looking for the star?

The geometry below assumes straight sight rays and straight epipolar lines in an ideal image. `cv.undistort` resamples the photographed colors into that ideal image using the fitted distortion coefficients. We request the same $K$ for the output and detect features there. The star’s pixel position, its ray and the pixel from which we later take its color then belong to the same image.

## 3. How does the notebook recognize the same detail in different photos?

### How should I take and organize the scene photos?

Keep the object and its surroundings still. Walk in a shallow arc, taking a small sideways step between photos. Aim for enough movement to see depth and enough overlap to recognize the same details in three consecutive views. A textured box seen across two faces gives the notebook recognizable marks at different depths. Reflections can move across a shiny object as you walk. Repeated patterns can make one feature look like several others. A moving background can also supply matches inconsistent with the object’s motion.

Each scene gets a folder such as `imgs/object/cereal_box/`. The notebook reads JPEGs in filename order, so `01.JPG` through `05.JPG` work. It processes neighbors because nearby views usually overlap and a five-view run then needs four pairwise fits. Pairing every view with every other one would require ten fits, some across viewpoints with little overlap.

### What are SIFT, a keypoint and a descriptor?

A **keypoint** is a distinctive image location, such as the tip of the star. A **descriptor** is a numerical summary of the brightness changes in the patch around it. SIFT finds candidate patches at different sizes and describes their local structure relative to a characteristic direction. This lets a slightly larger or rotated star still look similar numerically. SIFT uses grayscale for these comparisons. The color image remains available for the final points.

The lecturer uses a contrast threshold of **0.02** to pick up more features. Our notebook also requests the strongest **5,000** to control matching time. The number of useful matches depends on how much recognizable texture both photos share.

### Why ask for the two closest descriptors when we need one match?

`BFMatcher` compares descriptor vectors by their Euclidean distance. Smaller means more similar. Lowe’s ratio test accepts the best candidate when its distance is less than **0.75 times** the second-best distance, as in the practical. If two possible stars have distances 20 and 22, the best is ambiguous and fails. Distances 20 and 40 pass. This compares distinctiveness within a pair of alternatives.

The notebook then deals with two left features claiming the same right feature. It visits matches in order of increasing distance and keeps the first claim for each right-hand ID. This implementation choice gives the next pair a single track to follow. Appearance filtering still leaves some incorrect matches, so we check geometry next.

### Why keep feature IDs as well as coordinates?

The coordinates say **where** to draw a feature or start a ray. An ID says **which entry** it occupies in one photo’s feature list. Keypoint 17 in photo B keeps that identity when B serves first as the right view of AB and then as the left view of BC. We compute B’s features once and reuse them. Keypoint 17 in photo C has its own identity. The match between B and C is what links their entries.

## 4. How do two sets of matching pixels reveal camera motion?

### What is an epipolar line, and what does the fundamental matrix F do?

Imagine sliding a point forward along the ray through the star in photo A. Every position still projects onto the same pixel in A. Seen from camera B, those possible positions project along one line. That is the **epipolar line** for A’s pixel. B’s matching star should lie near it.

Write a pixel as $p=(u,v,1)^T$. The extra 1 lets us express the geometry with matrix multiplication. The fundamental matrix $F$ maps $p$ to a line with coefficients $(a,b,c)$ in B. A pixel $(x,y)$ lies on that line when $ax+by+c=0$. For a corresponding pixel $q$, the compact form is $q^T Fp=0$. In the overlay, the circle is the observed feature and the line is the prediction. Two different marks can lie on the same line, so we also check pose and depth.

### Why estimate F robustly? What do 8, 1.0 and 0.999 mean?

A wrong star match can distort a matrix fitted to every match at once. The lecturer uses OpenCV’s **USAC_MAGSAC** option to estimate a model from subsets and evaluate its support across the matches. The returned **inlier mask** identifies the matches accepted for further geometry.

| Setting | Meaning in this notebook |
|---|---|
| 8 matches | A practical minimum for entering and accepting the fundamental-matrix stage. The familiar eight-point formulation uses eight correspondences. Other solvers can use different sample sizes. |
| 1.0 pixel | The pixel threshold supplied to the robust fundamental-matrix estimator at working resolution. |
| 0.999 | The estimator’s requested confidence setting. An individual accepted match can still be wrong. |

### What is the essential matrix E, and why do we need both F and E?

$F$ relates **pixels** in two images. Knowing $K$ lets us describe the same relation between **camera directions**. With the same calibrated camera in both views, the conversion is $E=K^T F K$. The **essential matrix** encodes relative rotation and the direction of translation. This is why the notebook first measures pixel matches and then brings in calibration to recover camera motion. The superscript $T$ means transpose, which exchanges a matrix’s rows and columns.

### Why are there four possible poses? How do we choose one?

Decomposing $E$ gives two possible rotations and two signs for the translation direction. The four combinations agree with the algebraic image constraint. The physical scene resolves this ambiguity because a photographed star must be in front of both cameras. For each candidate, the notebook estimates 3D points and counts how many lie forward along both viewing rays after the angle check. It keeps the candidate with the most positive-depth votes. A clear winner supports the choice. Few votes or similar vote counts make the pose less convincing.

### Why is the camera separation set to one? Can I measure the real box from the PLY?

If we doubled every scene distance **and** doubled the camera motion, the same points would project to the same pixels. The photos therefore reveal ratios of distances while leaving an overall size unknown. The notebook chooses a unit-length translation for each pair. The first pair’s baseline becomes the final cloud’s unit. To express that cloud in centimeters, we would need a known length tied to the reconstruction, such as the measured separation of the first two camera centers or a known length visible on the object.

## 5. How does a match become one 3D point?

### What does it mean to back-project a pixel?

Projection maps a 3D point to a pixel. **Back-projection** starts from a pixel and recovers its possible viewing directions. The function `unit_rays` appends 1 to $(u,v)$, applies $K^{-1}$ and divides the result by its length. A distance along that unit direction now specifies a candidate 3D position. The notebook stores one point per **row** in NumPy. That is why the code applies several matrices with a transpose compared with the column-vector equations in the lecture.

### Why bring both rays into the first camera’s coordinate system?

A direction such as “forward” depends on which way the camera is facing. To compare the two rays, we describe both from camera A’s point of view. A sits at the origin. If $X_B=R X_A+t$, B’s center is the point that gives $X_B=0$, so $C_B=-R^Tt$. We also rotate B’s ray back into A’s axes. The two rays now have origins and directions expressed in one frame.

### Why use midpoint triangulation? What does the linear solve find?

**Triangulation** estimates 3D position from multiple viewing directions. Perfect rays through the same star would meet. Real measurements give two lines that usually pass slightly apart. Find the closest position on each line and take their midpoint. For instance, if their closest positions in a shared frame are $(1,2,8.0)$ and $(1,2,8.2)$, the estimate is $(1,2,8.1)$.

In the code, the cross product of the directions gives a vector perpendicular to both. The shortest segment between the lines is parallel to that vector. A small system of three equations finds how far to go along each ray and how much perpendicular separation remains. `np.linalg.solve` solves one such system per match. A negative distance along a ray places its closest point behind that camera. This is the midpoint algorithm requested in the brief and developed in stereo §8.

### Why filter at 1° and 3 pixels? What can pass one test and fail the other?

Nearly parallel rays can move their intersection a long way in depth after a tiny change in one pixel. The notebook checks the cross-product length of the unit rays against $\sin(1°)$ and drops nearly parallel or opposite directions. A very distant wall can have excellent pixel agreement yet uncertain depth. This motivates the angle check.

Next we **reproject** the midpoint into both images and compare its predicted pixels with the observed ones. We keep it when the larger pixel error is at most **3**. Errors of 0.5 and 4 pixels fail because the second view disagrees. This is a separate test from the earlier 1-pixel setting used while estimating $F$. Both the 1° cutoff and 3-pixel cutoff are choices for this notebook. Stricter cutoffs can remove unreliable points and can also leave too few shared tracks for registration.

## 6. How do four pairwise clouds become one cloud?

### Why can’t we simply concatenate AB and BC?

AB measures its points from camera A, using the distance from A to B as one unit. BC measures from B, using the distance from B to C as one unit. Suppose AB was a 10 cm step and BC a 20 cm step. A 40 cm edge would be four units long in AB and two units long in BC. We need to double the BC coordinates’ scale and also account for the different camera origin and orientation. Concatenating the raw lists would put the same edge in two places.

### How exactly does the notebook link the two clouds?

Suppose the star matches feature 9 in A to feature 17 in B. AB triangulates it and stores it in row 42 of the accumulated cloud. The notebook records that **B’s feature 17 refers to row 42**. Now BC matches feature 17 in B to feature 6 in C and triangulates it again. We have two 3D estimates of one star, with an explicit correspondence. Several such links supply the inputs to registration. This feature-ID bookkeeping is the main extension to the lecturer’s two-image example.

### What does “optimal point cloud registration” mean here?

Registration places two clouds in a common coordinate system. We fit a **similarity transformation** with one positive uniform scale $s$, a rotation $R$, and a translation $t$. For each shared feature $i$, let $P_i$ be its new 3D estimate and $Q_i$ its stored one. “Optimal” means choosing $s,R,t$ to minimize the sum of squared distances $\sum_i\|sRP_i+t-Q_i\|^2$ for these correspondences.

The lecturer’s solution aligns the centers of the point sets, finds the rotation using a matrix decomposition called SVD, and fits a uniform scale. Our code calls that solution through `cv.estimateAffine3D(source, target, force_rotation=True)`. This overload returns the scale separately and enforces a proper rotation, so a mirrored object is excluded. We apply the resulting transformation to **every** new point. The fit depends on the accuracy of the shared tracks.

### Why at least three non-collinear shared points? Why skip ICP?

One shared star gives a position but leaves orientation ambiguous. Two stars define a line about which the object could still rotate. A third star away from that line fixes this remaining ambiguity. The code’s centered **rank** check asks whether the matched positions span at least two directions. Three is the geometric minimum. More well-spread tracks give a more convincing fit.

ICP, also covered in the registration practical, repeatedly guesses point correspondences from spatial proximity and updates the alignment. Our middle photo already supplies point identities. This lets us use the lecturer’s direct solution for known correspondences.

### What happens to duplicate stars? Where can the final cloud go wrong?

A shared feature keeps its original vertex and color. Features newly observed in the current pair are appended. The notebook carries forward the current right image’s IDs, so each image becomes the next pair’s left image. If a feature disappears and returns several photos later, the local tracking can create a second vertex. Successive registration errors can also accumulate along the sequence. That gradual misalignment is called **drift**.

The optional bonus would jointly refine camera poses and 3D points using their reprojection errors across all observing images, usually called **bundle adjustment**. The baseline uses pairwise midpoint estimates and successive registrations. Its reported 3D registration RMS is in **first-baseline units**. Its calibration and stereo reprojection errors are in **pixels**. Compare errors only after checking their units.

## 7. What do the outputs tell us?

### How does the star get its color, and why do x and y switch places in the code?

The accepted star has a measured location $(x,y)$ in the left undistorted photo. We round it to the nearest pixel and read `image[y, x]` because the first array index selects a row and the second a column. OpenCV stores color channels as blue, green, red. Reversing them gives the red, green, blue order expected by the PLY. Sampling the observed pixel gives a simple color without combining different exposures. A slight color difference between neighboring points can come from the photographs themselves.

### Which visualizations should I be able to explain during the presentation?

| View in the notebook | What to look for |
|---|---|
| Chessboard grid and original/undistorted pair | The colored grid should pass through the internal intersections in a consistent order. Compare straight edges before and after the correction. |
| SIFT inlier matches | Follow several drawn matches across the photos. They should join the same physical details. Up to 35 are drawn for legibility. |
| Epipolar lines | Each marked point in the second photo should be near its matching line. Up to eight lines are shown. |
| Midpoint reprojections | Green rings show observations and magenta centers show predicted pixels. Up to 100 are drawn. Inspect these alongside the four pose votes and printed errors. |
| Front and top views after each merge | Look for a single coherent shape. Two offset copies of a face suggest a registration problem. The preview uses the 1st and 99th percentiles to choose its framing, so isolated points can lie outside the preview. |

OpenCV draws the geometry and Matplotlib displays those images inside the notebook. The drawing limits control clutter. The computations use all correspondences that survive the appropriate filters.

### What is a PLY, and why change the signs of Y and Z on export?

A PLY is a file describing geometric data. Our text file begins with the number of vertices and their properties, followed by one line per point containing X, Y, Z, red, green and blue. The export maps $(X,Y,Z)$ to $(X,-Y,-Z)$ to match the viewer convention used in the stereo practical. Up becomes positive Y and the first camera looks along negative Z. Flipping both axes changes the viewing convention while preserving the shape and distances. Open the PLY and rotate it to inspect surfaces hidden in the notebook’s two fixed views.

### What should I check first if the reconstruction fails?

| Symptom | Likely explanation and first check |
|---|---|
| Too few detected calibration grids | Check that the **8 × 6 inner** intersections are sharp and entirely visible in at least three differently oriented photos. |
| Few SIFT matches or fundamental-matrix inliers | Look at the pair named in the output. Check filename order, common texture, blur and moving content. |
| Many matches, few stable midpoints | Check whether the phone moved sideways. Nearly identical positions can yield recognizable matches but weak depth. Also check the lens, zoom and crop against calibration. |
| Pairs reconstruct but the merge fails | Inspect the three relevant photos together. The middle image must share some of the **same distinct details** with both neighbors. |
| The PLY opens but the shape looks doubled or stretched | Find the first bad merge in the front/top previews. Inspect shared-track counts, registration RMS and features on repeated or reflective surfaces. Passing the pixel tests alone cannot establish 3D accuracy. |

### Which results have actually been demonstrated, and what do I submit?

The supplied chessboard photos produced the calibration numbers above. A separate generated five-view sequence exercised the code through colored PLY export. The required empirical test is the run on **three real scenes**. For each one, inspect the matches, the reprojections and the cloud from several directions. A file that opens successfully can still contain a poor reconstruction.

Run the notebook with at least five ordered JPEGs in each scene folder. Each successful scene writes `outputs/<scene>.ply`. Once three scenes succeed, **save the notebook with its visualizations**, then run the last cell. It packages the saved `Assignment.ipynb` and the successful PLYs into `submission.zip`. For the presentation, follow one feature from its measured pixels to its two rays, its midpoint, its shared feature ID and finally its RGB vertex. That example connects the theory to the actual code.
