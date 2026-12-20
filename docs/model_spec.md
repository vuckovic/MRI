# Model specification: MRI coil as a circular loop antenna (MRI-2, cases 1 to 3)

Status: model scripted (MRI-2), not yet run. Setup confirmed by Dule on 2026-12-20; it
replaces the MRI-1 setup (square loop, MRI in a pit inside the room), which was based on a
misreading of the study. MRI-1 code and results stay in git history and `results/m1_23p6MHz/`.
Basis: Simulation Project Kickoff Brief (2026-12-18), @Jaekel review (2026-07-18), Dule's case
definitions (2026-12-20). Jira: MRI-2.

## 1. Coordinates and conventions

- Ground surface at z = 0, ground for z < 0. Room centred on x = y = 0, long side along x.
- Loop: circle of diameter `d_loop` = 0.7 m (a typical body-coil bore), vertical, in the plane
  x = 0, so its axis (the scanner bore) runs along x, the room's long side.
- Loop centre is `h_loop` = 1 m above the room's inner floor.
- The circle is built from `n_loop` = 72 straight segments. The chord deviates from the circle
  by 0.3 mm and the field differs from the true circle by about 0.01 dB; the analytic reference
  uses the same polygon, so the validation is exact.
- Distance on the receiver lines = horizontal distance from the loop centre (x = y = 0).
- x line: y = 0, x = 3 ... 40 m, along the **loop axis**. y line: x = 0, y = 1.8 ... 40 m, in the
  **loop plane**. Heights 1 m and 2 m above ground. Step 0.25 m. Note: in MRI-1 the roles were the
  other way round (x line in the loop plane).

## 2. Cases

| | Case 1 | Case 2 | Case 3 |
|---|---|---|---|
| Room (inner) | 6 x 3.6 x 2.4 m | same | same |
| Position | on ground level | whole room on level -1 | same as case 2 |
| Inner floor | z = 0 (floor slab in the ground) | z = -2.65 m | z = -2.65 m |
| Ceiling slab | z = 2.4 ... 2.65 m | z = -0.25 ... 0 m (flush with ground, nothing above) | same |
| Loop centre | z = +1.0 m | z = -1.65 m | z = -1.65 m |
| Shell | concrete walls, floor and ceiling slab, 0.25 m | same, surrounded by soil | same + rebar grid in all six faces |

Reading of "2.4 m below ground": the room is 2.4 m high and its ceiling slab is flush with the
ground, so the inner floor is at -(0.25 + 2.4) = -2.65 m. If the inner floor should be at exactly
-2.4 m instead, set `d_cover = -0.25[m]` (the slab then sticks out 0.25 m above the ground) or
change `room_z`; everything else follows from `z_fin = -(d_cover + t_wall + room_z)`.

## 3. Materials (from Natalija's runs)

| Material | er | sigma (S/m) | mur |
|---|---|---|---|
| Air | 1 | 0 | 1 |
| Ground | 10 | 0.01 | 1 |
| Concrete | 7 | 0.05 | 1 |
| Rebar | PEC wires (see 3.1) | | |

Wall, floor slab and ceiling slab thickness 0.25 m (confirmed 2026-12-18 and 2026-12-20).

### 3.1 Rebar representation (case 3)

The bars are modelled as thin flat strips with a perfect electric conductor (PEC) boundary
condition, at mid-thickness of every face of the room shell (four walls, floor slab, ceiling slab),
joined at every crossing and along the corners (tied cage).
COMSOL 6.4 offers no PEC on bare edges in Electromagnetic Waves, so strips are used. A flat
strip of width w is electrically equivalent to a round wire of radius w/4; `w_rebar = 0.03 m`
represents bars of 7.5 mm radius (15 mm bars). Strip faces are meshed with elements of size w.

Why PEC is adequate: at 23.6 to 123 MHz the skin depth in steel (sigma about 4e6 S/m, mur 50
to 200) is about 5 to 15 um, far below any bar radius, so the bars carry current only at their
surface and behave as good conductors. The steel permeability mainly changes the small
internal impedance (loss), not the shielding. Losses are not represented.

A mesh-convergence check on case 3 is still required before quoting shielding values.

## 4. Domain, symmetry and boundary conditions

- Half model y >= 0: the loop current is odd under y -> -y, so y = 0 is an exact PEC symmetry
  plane. The y = 0 boundary takes the default PEC condition of the Electromagnetic Waves
  interface. The loop ends meet that plane at right angles. On the x line (y = 0) only Ey, Hx
  and Hz are non-zero.
- (The loop is also even under x -> -x, which would allow a PMC plane and a quarter model, but
  the loop lies in that plane; this is avoided for robustness.)
- Physical domain: x -45...45 m, y 0...45 m, z -10...12 m (5 m beyond the last receiver).
- PML 6 m (about lambda0/2 at 23.6 MHz) on all outer faces except y = 0, backed by PEC.
- Ground depth 10 m (was 8 m): the source sits 1.65 m below ground in cases 2 and 3; the skin
  depth in the ground is about 1.8 m at 23.6 MHz.
- Source: Edge Current, I0 = 1 A, on the half circle. Fields are linear in the current.
- Rebar (case 3): five grid planes in the half model (floor, ceiling, both end walls and the side
  wall, each at mid-thickness of the concrete; side-wall plane at y = 1.925 m). Bars parallel to x sit at y = 0.10, 0.30, ...
  1.925 m, so none lies in the symmetry plane; bars parallel to y end on it at right angles.

## 5. Mesh and resources

Memory warning for case 3: the rebar cage now covers the whole room shell (about 53 m² of grid
planes in the half model, against about 10 m² for the MRI-1 pit), and the strips are meshed at
0.03 m. Expect noticeably more elements than MRI-1 case 3 (2.2 M tetrahedra, about 62 GB).
Build case 3 with `MRI_SOLVE=0` first and read the element count before solving. If it does not
fit in 128 GB, options are: a coarser strip mesh (`MRI_OVERRIDES="h_rebar=2*w_rebar"`), a coarser bar
spacing in the slabs, or replacing the grid by an equivalent sheet impedance.

Second-order elements (default). Maximum element size follows the local wavelength:

| Region | hmax | At 23.6 MHz |
|---|---|---|
| Air | lambda0/6 | 2.1 m |
| Ground, top 3.5 m | lambda_g/5 | 0.72 m |
| Ground, deeper | lambda_g/3 | 1.2 m |
| Concrete | min(lambda_c/6, t/2) | 0.125 m |
| Loop edges | pi d/80 | 0.027 m |
| Rebar strips (case 3) | w | 0.03 m |

MRI-1 measured at 23.6 MHz: 1.8 to 2.2 million tetrahedra, 11.7 to 14.1 million DOF, about 62 GB
peak, 4 to 5 min per case on Dule's workstation. Element count scales with f^3, so 63.6 MHz (x20) and
123.2 MHz (x140) do not fit a workstation with this 40 m domain. Options for the later
frequencies: a cluster run, or a hybrid (FEM near zone to about 10 m, then a half-space
Green's function / Sommerfeld propagation to 40 to 100 m). This is a separate milestone.

## 6. Extrapolation from 40 m to 100 m

At 23.6 MHz (lambda0 = 12.7 m) the 20 to 40 m window lies in the radiating zone
(kr = 10 to 20). Over lossy ground the field near the surface is a Norton ground wave. The
numerical distance at 40 m is about 0.74 for vertical and about 117 for horizontal
polarisation (er = 10, sigma = 0.01 S/m), so:

- the horizontally polarised part already follows its asymptotic 1/r^2 law;
- the vertically polarised part is still in transition (p about 1), so its decay steepens
  between 40 m and 100 m (p = 1.8 at 100 m).

The script therefore reports three estimates and the spread between them:

1. power law fitted on 20 to 40 m (best estimate);
2. power law x exp(-alpha r) (captures extra ground-wave attenuation);
3. 1/r from the 40 m value (upper bound; conservative for EMC).

Validation on the analytic free-space field: the power-law extrapolation reproduces the exact
100 m value within 1 % (unit test).

## 7. Checks before results are reported

1. Validation run (`MRI_VALIDATION=1`) vs `results/reference/` within 1 dB.
2. Mesh convergence: rerun with all hmax divided by 1.5, change < 0.5 dB on the lines.
3. PML check: change `t_pml` and `L_dom` by +20 %, change < 0.5 dB up to 40 m.
4. Ripple check (brief section 4): ripple amplitude should not grow toward 40 m.
5. Linearity: 2 A gives exactly +6.02 dB (trivial, but @Jaekel asked).

## 8. Open questions

- Inner floor at -2.65 m (ceiling flush) or at -2.4 m? See section 2.

- @Jaekel: confirm the loop centre at 1 m above the floor and the distance origin (loop centre).
- Rebar diameter (only relevant if the strip mesh check is not stable).
- Should the room itself have an RF shield (see docs/emc_regulatory.md, point 6)?
