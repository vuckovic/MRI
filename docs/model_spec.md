# Model specification: MRI coil as a loop antenna (cases 1 to 3)

Status: model scripted, not yet solved (no COMSOL licence in the build environment).
Assumptions on case 2 reading, pit size, wall thickness and rebar grid confirmed by Dule
on 2026-12-18. Basis: Simulation Project Kickoff Brief (2026-12-18), @Jaekel review (2026-07-18), Dule's case
definitions (2026-12-18). Values marked *assumption* are not given by @Jaekel or Dule and should
be confirmed.

## 1. Coordinates and conventions

- Ground surface at z = 0, ground for z < 0. Room centred on x = y = 0.
- Loop: 1 x 1 m square, plane parallel to XZ (normal along y), centred on x = y = 0.
- Loop centre is `h_loop` = 1 m above the floor the MRI stands on (answers @Jaekel's question
  "centre or lower wire": we use the centre).
- Distance on the receiver lines = horizontal distance from the loop axis (x = y = 0).
- x line: y = 0, x = 3 ... 40 m. y line: x = 0, y = 1.8 ... 40 m. Heights 1 m and 2 m above
  ground. Step 0.25 m (149 / 153 points, well above the 30 points the brief asks for).
- x is the equatorial direction of the loop's magnetic moment, y is its axial direction.

## 2. Cases

| | Case 1 | Case 2 | Case 3 |
|---|---|---|---|
| Room (inner) | 6 x 3.6 x 2.4 m on the ground | same | same |
| MRI floor | room floor, z = 0 | pit floor, z = -1 m | pit floor, z = -1 m |
| Loop centre | z = +1.0 m | z = 0.0 m | z = 0.0 m |
| Pit | none | 3 x 2 m inner (confirmed 2026-12-18), 1 m deep, 0.25 m concrete lining | same |
| Pit lining | | plain concrete | concrete + crossed rebar grid, 0.2 m spacing (confirmed 2026-12-18) |

Reading of case 2: "MRI in a hole 1 m below ground" is taken as the pit floor at 1 m depth
with the MRI standing on it, so the loop keeps @Jaekel's 1 m height above its floor. If the loop
centre itself must be 1 m below ground, set `h_loop` and `d_pit` accordingly (for example
`d_pit = 2[m]`, `h_loop = 1[m]`) in `comsol/parameters.txt`.

## 3. Materials (from Natalija's runs)

| Material | er | sigma (S/m) | mur |
|---|---|---|---|
| Air | 1 | 0 | 1 |
| Ground | 10 | 0.01 | 1 |
| Concrete | 7 | 0.05 | 1 |
| Rebar | PEC wires (see 3.1) | | |

Wall, floor and roof thickness 0.25 m (confirmed 2026-12-18).

### 3.1 Rebar representation (case 3)

The bars are modelled as perfectly conducting edges (thin wires) at mid-thickness of the
pit lining, connected at every crossing (tied/welded mesh). Justification: at 23.6 to 123 MHz
the skin depth in steel (sigma about 4e6 S/m, mur 50 to 200) is about 5 to 15 um, far below
any bar radius, so the bars carry current only at their surface and behave as good
conductors. The steel permeability then mainly changes the small internal impedance (loss),
not the shielding. This resolves brief issue 4 for the shielding question, but the losses
are not represented.

Limitation: an edge PEC has no explicit radius; its effective radius is set by the local mesh
(about 0.1 to 0.2 of the element size, here 0.05 m elements so about 5 to 10 mm, similar to
real bars). A mesh-convergence check on case 3 is required before quoting shielding values.
If it is not stable, the next step is thin cylinders (r = 6 to 8 mm) with an impedance boundary
condition, or a homogenised wire-grid sheet impedance.

## 4. Domain, symmetry and boundary conditions

- Half model x >= 0: the loop current is odd under x -> -x, so x = 0 is an exact PEC symmetry
  plane. The x = 0 boundary takes the default PEC condition of the Electromagnetic Waves
  interface. On the y line (x = 0) only Ex and the normal component of H are non-zero.
- Physical domain: x 0...45 m, y -45...45 m, z -8...12 m (5 m beyond the last receiver).
- PML 6 m (about lambda0/2 at 23.6 MHz) on all outer faces except x = 0, backed by PEC.
- Ground depth 8 m: skin depth in the ground is about 1.8 m at 23.6 MHz, so the field at the
  PML is about 40 dB down.
- Source: Edge Current, I0 = 1 A, on the half loop. Fields are linear in the current.

## 5. Mesh and resources

Second-order elements (default). Maximum element size follows the local wavelength:

| Region | hmax | At 23.6 MHz |
|---|---|---|
| Air | lambda0/6 | 2.1 m |
| Ground, top 2 m | lambda_g/5 | 0.72 m |
| Ground, deeper | lambda_g/3 | 1.2 m |
| Concrete | min(lambda_c/6, t/2) | 0.125 m |
| Loop edges | a/40 | 0.025 m |
| Rebar edges (case 3) | s/4 | 0.05 m |

Estimate at 23.6 MHz: about 0.3 to 0.5 million tetrahedra, 2 to 4 million DOF, 15 to 30 GB
RAM with the default iterative solver. Element count scales with f^3, so 63.6 MHz (x20) and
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

- @Jaekel: confirm loop centre (not lower wire) at 1 m and the distance origin (loop axis).
- Rebar diameter (only relevant if the PEC-edge mesh check is not stable).
- Should the room itself have an RF shield (see docs/emc_regulatory.md, point 6)?
