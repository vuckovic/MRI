/*
 * MriLoopModel.java
 *
 * Parametric COMSOL Multiphysics (RF Module) model of an MRI RF coil represented as a
 * 1 x 1 m square loop antenna (@Jaekel, 2026-07-18 review) inside a concrete room, radiating
 * over lossy ground into the surrounding (urban) environment.
 *
 *   Case 1  ground level: room on the ground, MRI on the room floor (z = 0),
 *           loop centre h_loop = 1 m above the floor.
 *   Case 2  MRI stands in a concrete-lined pit in the middle of the room, pit floor
 *           d_pit = 1 m below ground level, loop centre h_loop above the pit floor.
 *   Case 3  as case 2, but the pit lining is reinforced concrete: a crossed steel rebar
 *           grid (spacing s_rebar) at mid-thickness of the lining.
 *
 * Coordinates: ground surface z = 0, room centred on x = y = 0, loop plane parallel to XZ
 * (loop normal = y). Receivers: line along x (y = 0) from x = 3 m and line along y
 * (x = 0) from y = 1.8 m, at 1 m and 2 m above ground, up to r_max = 40 m.
 *
 * Symmetry: the loop current is odd under x -> -x, so x = 0 is a perfect electric
 * conductor (PEC) plane. Only x >= 0 is modelled (half model). This is exact for the
 * symmetric geometry and halves the problem size.
 *
 * Build / run (COMSOL 6.x with RF Module):
 *   comsolcompile MriLoopModel.java
 *   MRI_CASE=1 MRI_FREQS=23.6 comsolbatch -inputfile MriLoopModel.class
 * Environment variables:
 *   MRI_ROOT        repository root (default: found automatically, see root())
 *   MRI_CASE        1, 2 or 3 (default 1)
 *   MRI_FREQS       comma separated list in MHz (default 23.6)
 *   MRI_VALIDATION  1 = replace ground and concrete by air (free-space check against
 *                   analysis/mri_fields/loop_freespace.py)
 *   MRI_SOLVE       0 = build and save the model without solving (default 1)
 *   MRI_OVERRIDES   parameter overrides applied last, "name=expr;name=expr"
 *                   (e.g. "h_air=lambda0/7;t_pml=9[m]"), used by the convergence checks
 *   MRI_TAG         suffix added to the output names (e.g. "_meshfine")
 *
 * Outputs (results/): <tag>.mph and <tag>_{x|y}line_h{1|2}m.csv with |E|, |H| and
 * component magnitudes per receiver point. <tag> = caseN_<f>MHz[_val].
 */

import com.comsol.model.*;
import com.comsol.model.util.*;
import java.io.File;
import java.util.ArrayList;
import java.util.List;

public class MriLoopModel {

  /**
   * Repository root = the folder that contains comsol/parameters.txt. Tried in order:
   * MRI_ROOT, the current directory, its parent, and the folder above the .class file.
   * No absolute path is hard-coded, so the repository can live anywhere.
   */
  static String root() {
    List<String> candidates = new ArrayList<>();
    String env = env("MRI_ROOT");
    if (env != null && !env.isEmpty()) candidates.add(env);
    String cwd;
    try {
      cwd = System.getProperty("user.dir");
    } catch (SecurityException e) {
      throw new RuntimeException("Cannot read the current folder. " + SECURITY_HINT, e);
    }
    candidates.add(cwd);
    if (new File(cwd).getParent() != null) candidates.add(new File(cwd).getParent());
    try {
      File cls = new File(MriLoopModel.class.getProtectionDomain().getCodeSource().getLocation().toURI());
      File dir = cls.isDirectory() ? cls : cls.getParentFile();
      if (dir != null && dir.getParentFile() != null) candidates.add(dir.getParentFile().getPath());
    } catch (Exception ignored) {
      // class location not available in this COMSOL context
    }
    for (String c : candidates) {
      if (new File(c, "comsol" + File.separator + "parameters.txt").isFile()) return c;
    }
    throw new RuntimeException("Cannot find comsol/parameters.txt. Set MRI_ROOT to the repository folder. Tried: " + candidates);
  }

  static final String SECURITY_HINT =
      "COMSOL security settings block this. In the COMSOL Desktop open File > Preferences > Security"
      + " and set: 'Allow access to system properties' = on, 'Allow changes to the runtime system' = on,"
      + " 'File system access' = All files. Then run the batch command again.";

  /** System.getenv with a clear message when COMSOL's method security blocks it. */
  static String env(String name) {
    try {
      return System.getenv(name);
    } catch (SecurityException e) {
      throw new RuntimeException("Cannot read environment variable " + name + ". " + SECURITY_HINT, e);
    }
  }

  static int envInt(String name, int def) {
    String v = env(name);
    return (v == null || v.isEmpty()) ? def : Integer.parseInt(v.trim());
  }

  public static void main(String[] args) {
    run();
  }

  /**
   * Entry point for comsolbatch and for File > Open > Compiled Model File (*.class) in the
   * COMSOL Desktop. Settings come from the environment variables listed above, so the
   * Desktop must be started from a terminal where they are set.
   */
  public static Model run() {
    int caseNo = envInt("MRI_CASE", 1);
    boolean validation = envInt("MRI_VALIDATION", 0) == 1;
    boolean solve = envInt("MRI_SOLVE", 1) == 1;
    String freqs = env("MRI_FREQS");
    if (freqs == null || freqs.isEmpty()) freqs = "23.6";
    Model last = null;
    for (String f : freqs.split(",")) {
      last = run(caseNo, f.trim(), validation, solve);
    }
    return last;
  }

  /**
   * Wraps the model build so that checked exceptions from the COMSOL API (IOException on
   * loadFile/save, and any others a version declares) do not stop compilation.
   */
  public static Model run(int caseNo, String fMHz, boolean validation, boolean solve) {
    try {
      return build(caseNo, fMHz, validation, solve);
    } catch (RuntimeException e) {
      throw e;
    } catch (Exception e) {
      throw new RuntimeException("MRI model " + caseNo + " / " + fMHz + " MHz failed: " + e, e);
    }
  }

  static Model build(int caseNo, String fMHz, boolean validation, boolean solve) throws Exception {
    String base = root();
    String suffix = env("MRI_TAG");
    String tag = "case" + caseNo + "_" + fMHz + "MHz" + (validation ? "_val" : "")
        + (suffix == null ? "" : suffix.trim());
    new File(base + "/results").mkdirs();

    Model model = ModelUtil.create("MriLoop_" + tag.replace('.', 'p'));
    model.label("MRI loop antenna - " + tag);

    // ------------------------------------------------------------------ parameters
    model.param().loadFile(base + "/comsol/parameters.txt");
    model.param().set("f0", fMHz + "[MHz]");
    model.param().set("pit_on", caseNo >= 2 ? "1" : "0");
    model.param().set("rebar_on", caseNo == 3 ? "1" : "0");
    if (validation) {
      model.param().set("eps_g", "1");
      model.param().set("sig_g", "0[S/m]");
      model.param().set("eps_c", "1");
      model.param().set("sig_c", "0[S/m]");
    }
    // derived quantities (mesh sizes follow the local wavelength)
    model.param().set("lambda0", "c_const/f0", "Free-space wavelength");
    model.param().set("n_g", "sqrt(abs(eps_g-1i*sig_g/(2*pi*f0*epsilon0_const)))", "|refractive index| ground");
    model.param().set("n_c", "sqrt(abs(eps_c-1i*sig_c/(2*pi*f0*epsilon0_const)))", "|refractive index| concrete");
    model.param().set("h_air", "lambda0/6", "Max element size, air");
    model.param().set("h_gtop", "lambda0/n_g/5", "Max element size, top ground layer");
    model.param().set("h_gdeep", "lambda0/n_g/3", "Max element size, deep ground (field attenuated)");
    model.param().set("h_conc", "min(lambda0/n_c/6, min(t_wall,t_pit)/2)", "Max element size, concrete");
    model.param().set("h_edge", "a_loop/40", "Max element size on loop edges");
    model.param().set("z_base", "-pit_on*d_pit", "Floor on which the MRI stands");
    model.param().set("z_loop", "z_base+h_loop", "Loop centre height");
    model.param().set("Lp", "L_dom+t_pml", "Outer half-extent incl. PML");
    String overrides = env("MRI_OVERRIDES");
    if (overrides != null && !overrides.trim().isEmpty()) {
      for (String kv : overrides.split(";")) {
        int eq = kv.indexOf('=');
        if (eq <= 0) continue;
        String name = kv.substring(0, eq).trim();
        String value = kv.substring(eq + 1).trim();
        model.param().set(name, value);
        System.out.println("Override: " + name + " = " + value);
      }
    }

    model.component().create("comp1", true);
    GeomSequence g = model.component("comp1").geom().create("geom1", 3);
    g.lengthUnit("m");

    g.selection().create("cselConc", "CumulativeSelection");
    g.selection().create("cselAirIn", "CumulativeSelection");
    g.selection().create("cselPml", "CumulativeSelection");

    // ------------------------------------------------------------ outer domain + PML
    block(g, "blkOuter", "0", "-Lp", "-(D_g+t_pml)", "Lp", "2*Lp", "D_g+H_air+2*t_pml", null);
    block(g, "blkInner", "0", "-L_dom", "-D_g", "L_dom", "2*L_dom", "D_g+H_air", null);
    // PML: five slabs around the physical box (no layer on the x = 0 symmetry plane)
    block(g, "pmlXp", "L_dom", "-Lp", "-(D_g+t_pml)", "t_pml", "2*Lp", "D_g+H_air+2*t_pml", "cselPml");
    block(g, "pmlYp", "0", "L_dom", "-(D_g+t_pml)", "Lp", "t_pml", "D_g+H_air+2*t_pml", "cselPml");
    block(g, "pmlYm", "0", "-Lp", "-(D_g+t_pml)", "Lp", "t_pml", "D_g+H_air+2*t_pml", "cselPml");
    block(g, "pmlZp", "0", "-Lp", "H_air", "Lp", "2*Lp", "t_pml", "cselPml");
    block(g, "pmlZm", "0", "-Lp", "-(D_g+t_pml)", "Lp", "2*Lp", "t_pml", "cselPml");
    block(g, "blkGround", "0", "-Lp", "-(D_g+t_pml)", "Lp", "2*Lp", "D_g+t_pml", null);
    block(g, "blkGtop", "0", "-Lp", "-D_gtop", "Lp", "2*Lp", "D_gtop", null);

    // ------------------------------------------------------------------ room
    block(g, "blkRoomOut", "0", "-(room_y/2+t_wall)", "-t_wall",
        "room_x/2+t_wall", "room_y+2*t_wall", "room_z+2*t_wall", "cselConc");
    block(g, "blkRoomIn", "0", "-room_y/2", "0", "room_x/2", "room_y", "room_z", "cselAirIn");

    // ------------------------------------------------------------------ pit (cases 2, 3)
    if (caseNo >= 2) {
      block(g, "blkPitOut", "0", "-(pit_y/2+t_pit)", "-(d_pit+t_pit)",
          "pit_x/2+t_pit", "pit_y+2*t_pit", "d_pit+t_pit", "cselConc");
      block(g, "blkPitIn", "0", "-pit_y/2", "-d_pit", "pit_x/2", "pit_y", "d_pit", "cselAirIn");
    }

    // ------------------------------------------------------------------ loop (half)
    GeomFeature loop = g.create("polLoop", "Polygon");
    loop.set("type", "open");
    loop.set("source", "table");
    loop.set("table", new String[][]{
        {"0", "0", "z_loop-a_loop/2"},
        {"a_loop/2", "0", "z_loop-a_loop/2"},
        {"a_loop/2", "0", "z_loop+a_loop/2"},
        {"0", "0", "z_loop+a_loop/2"}});
    loop.set("selresult", true);

    // ------------------------------------------------------------------ rebar (case 3)
    if (caseNo == 3) {
      addRebarGrid(model, g);
    }

    g.run("fin");

    // ------------------------------------------------------------------ selections
    model.component("comp1").coordSystem().create("pml1", "PML");
    model.component("comp1").coordSystem("pml1").selection().named("geom1_cselPml_dom");
    model.component("comp1").coordSystem("pml1").label("PML (5 slabs around the domain)");

    // Diagnostics in the log: number of entities in each key selection
    int nPml = count(model, g, "cselPml", 3);
    count(model, g, "cselConc", 3);
    count(model, g, "cselAirIn", 3);
    if (nPml == 0) {
      throw new RuntimeException("PML selection is empty: the model would be a closed cavity.");
    }

    // ------------------------------------------------------------------ materials
    // Later materials override earlier ones on shared domains.
    material(model, "matAir", "Air", null, "eps_air", "0[S/m]");
    material(model, "matGround", "Ground", "geom1_blkGround_dom", "eps_g", "sig_g");
    material(model, "matConc", "Concrete", "geom1_cselConc_dom", "eps_c", "sig_c");
    material(model, "matAirIn", "Air (room and pit interior)", "geom1_cselAirIn_dom", "eps_air", "0[S/m]");

    // ------------------------------------------------------------------ physics
    // Physics nodes are addressed by tag (no typed locals: the type names differ between versions)
    model.component("comp1").physics().create("emw", "ElectromagneticWaves", "geom1");
    // Default exterior condition is PEC: it backs the PML and is the x = 0 symmetry plane.
    model.component("comp1").physics("emw").create("ec1", "EdgeCurrent", 1);
    model.component("comp1").physics("emw").feature("ec1").selection().named("geom1_polLoop_edg");
    // The property name of the edge current differs between versions: try the known ones.
    String[] iNames = {"I0", "Ie", "Ie0", "I0e", "Iedge", "I"};
    boolean iSet = false;
    for (String n : iNames) {
      try {
        model.component("comp1").physics("emw").feature("ec1").set(n, "I_loop");
        System.out.println("Edge current property name: " + n);
        iSet = true;
        break;
      } catch (Exception e) {
        // unknown parameter, try the next name
      }
    }
    if (!iSet) {
      throw new RuntimeException("Edge current: none of " + java.util.Arrays.toString(iNames)
          + " accepted. Its properties are: "
          + listProperties(model.component("comp1").physics("emw").feature("ec1")));
    }
    model.component("comp1").physics("emw").feature("ec1").label("MRI coil, 1 A loop current");
    if (caseNo == 3) {
      // Rebar as thin perfectly conducting strips (w = 4 x bar radius, see addRebarGrid).
      // At 23.6-123 MHz the skin depth in steel (sigma 4e6 S/m, mur ~100) is ~5-10 um << bar
      // radius, so the bars behave as good conductors; mur only changes the small internal
      // impedance.
      rebarSelection(model);
      model.component("comp1").physics("emw").create("pecRebar", "PerfectElectricConductor", 2);
      model.component("comp1").physics("emw").feature("pecRebar").selection().named("selRebar");
      model.component("comp1").physics("emw").feature("pecRebar").label("Rebar grid (PEC strips)");
    }

    // ------------------------------------------------------------------ mesh
    MeshSequence mesh = model.component("comp1").mesh().create("mesh1");
    mesh.feature("size").set("custom", "on");
    mesh.feature("size").set("hmax", "h_air");
    mesh.feature("size").set("hmin", "h_edge/4");
    mesh.feature("size").set("hgrad", "1.4");
    MeshFeature ftet = mesh.create("ftet1", "FreeTet");
    sizeOn(ftet, "szGdeep", 3, "geom1_blkGround_dom", "h_gdeep");
    sizeOn(ftet, "szGtop", 3, "geom1_blkGtop_dom", "h_gtop");
    sizeOn(ftet, "szConc", 3, "geom1_cselConc_dom", "h_conc");
    sizeOn(ftet, "szLoop", 1, "geom1_polLoop_edg", "h_edge");
    if (caseNo == 3) sizeOn(ftet, "szRebar", 2, "selRebar", "w_rebar");

    // ------------------------------------------------------------------ study
    model.study().create("std1");
    model.study("std1").create("freq", "Frequency");
    model.study("std1").feature("freq").set("plist", "f0");

    // ------------------------------------------------------------------ receivers
    double h1 = model.param().evaluate("h_rx1");
    double h2 = model.param().evaluate("h_rx2");
    double x0 = model.param().evaluate("x_rx0");
    double y0 = model.param().evaluate("y_rx0");
    double rmax = model.param().evaluate("r_max");
    double dr = model.param().evaluate("dx_rx");
    String[] expr = {"emw.normE", "emw.normH",
        "abs(emw.Ex)", "abs(emw.Ey)", "abs(emw.Ez)",
        "abs(emw.Hx)", "abs(emw.Hy)", "abs(emw.Hz)"};

    String prefix = base + "/results/" + tag;
    if (!solve) {
      mesh.run();
      model.save(prefix + ".mph");
      return model;
    }

    model.study("std1").createAutoSequences("all");
    model.sol("sol1").runAll();

    double[] hs = {h1, h2};
    for (double h : hs) {
      String hTag = "h" + (int) Math.round(h) + "m";
      cutPoints(model, "cpx_" + hTag, line(x0, rmax, dr), "0", h);
      exportData(model, "expx_" + hTag, "cpx_" + hTag, expr, prefix + "_xline_" + hTag + ".csv");
      cutPointsY(model, "cpy_" + hTag, line(y0, rmax, dr), h);
      exportData(model, "expy_" + hTag, "cpy_" + hTag, expr, prefix + "_yline_" + hTag + ".csv");
    }

    // |E| on the ground-surface-parallel plane at h_rx1 for a quick visual check (optional)
    try {
      addSlicePlot(model, h1);
    } catch (Exception e) {
      System.out.println("Note: slice plot not created (" + e.getMessage() + ")");
    }

    model.save(prefix + ".mph");
    return model;
  }

  static void addSlicePlot(Model model, double h1) throws Exception {
    model.result().create("pgE", "PlotGroup3D");
    model.result("pgE").label("|E| log10, receiver height 1");
    model.result("pgE").create("slc1", "Slice");
    model.result("pgE").feature("slc1").set("expr", "log10(emw.normE)");
    model.result("pgE").feature("slc1").set("quickplane", "xy");
    model.result("pgE").feature("slc1").set("quickzmethod", "coord");
    model.result("pgE").feature("slc1").set("quickz", String.valueOf(h1));
  }

  /**
   * Print how many entities a geometry cumulative selection holds (for the log). Returns -1
   * when this COMSOL version offers no way to ask.
   */
  static int count(Model model, GeomSequence g, String csel, int dim) {
    try {
      Object sel = g.getClass().getMethod("selection", String.class).invoke(g, csel);
      for (java.lang.reflect.Method m : sel.getClass().getMethods()) {
        if (m.getName().equals("entities") && m.getParameterCount() == 1) {
          m.setAccessible(true);
          int[] ent = (int[]) m.invoke(sel, dim);
          System.out.println("Diagnostics: selection " + csel + " has " + ent.length + " entities (dim " + dim + ")");
          return ent.length;
        }
      }
    } catch (Exception e) {
      System.out.println("Diagnostics: could not count " + csel + " (" + e + ")");
    }
    return -1;
  }

  /** Names of a feature's properties, via reflection (for error messages only). */
  static String listProperties(Object feature) {
    try {
      for (java.lang.reflect.Method m : feature.getClass().getMethods()) {
        if (m.getName().equals("properties") && m.getParameterCount() == 0) {
          m.setAccessible(true);
          return java.util.Arrays.toString((String[]) m.invoke(feature));
        }
      }
    } catch (Exception e) {
      return "(could not list: " + e + ")";
    }
    return "(could not list)";
  }

  // ---------------------------------------------------------------- helpers

  static void block(GeomSequence g, String tag, String x, String y, String z,
                    String sx, String sy, String sz, String contributeTo) throws Exception {
    GeomFeature b = g.create(tag, "Block");
    b.set("base", "corner");
    b.set("pos", new String[]{x, y, z});
    b.set("size", new String[]{sx, sy, sz});
    b.set("selresult", true);
    if (contributeTo != null) b.set("contributeto", contributeTo);
  }

  static void material(Model model, String tag, String label, String sel, String epsr, String sigma) throws Exception {
    Material m = model.component("comp1").material().create(tag, "Common");
    m.label(label);
    if (sel == null) m.selection().all(); else m.selection().named(sel);
    m.propertyGroup("def").set("relpermittivity", new String[]{epsr});
    m.propertyGroup("def").set("relpermeability", new String[]{"1"});
    m.propertyGroup("def").set("electricconductivity", new String[]{sigma});
  }

  static void sizeOn(MeshFeature ftet, String tag, int dim, String sel, String hmax) throws Exception {
    MeshFeature s = ftet.create(tag, "Size");
    s.selection().geom("geom1", dim);
    s.selection().named(sel);
    s.set("custom", "on");
    s.set("hmaxactive", true);
    s.set("hmax", hmax);
  }

  static double[] line(double start, double stop, double step) {
    int n = (int) Math.floor((stop - start) / step + 1e-9) + 1;
    double[] v = new double[n];
    for (int i = 0; i < n; i++) v[i] = start + i * step;
    return v;
  }

  static String join(double[] v) {
    StringBuilder sb = new StringBuilder();
    for (int i = 0; i < v.length; i++) {
      if (i > 0) sb.append(' ');
      sb.append(v[i]);
    }
    return sb.toString();
  }

  static String repeat(String s, int n) {
    StringBuilder sb = new StringBuilder();
    for (int i = 0; i < n; i++) {
      if (i > 0) sb.append(' ');
      sb.append(s);
    }
    return sb.toString();
  }

  /** Receivers along x at y = y, z = h. */
  static void cutPoints(Model model, String tag, double[] xs, String y, double h) throws Exception {
    model.result().dataset().create(tag, "CutPoint3D");
    model.result().dataset(tag).set("data", "dset1");
    model.result().dataset(tag).set("pointx", join(xs));
    model.result().dataset(tag).set("pointy", repeat(y, xs.length));
    model.result().dataset(tag).set("pointz", repeat(String.valueOf(h), xs.length));
  }

  /** Receivers along y at x = 0 (symmetry plane), z = h. */
  static void cutPointsY(Model model, String tag, double[] ys, double h) throws Exception {
    model.result().dataset().create(tag, "CutPoint3D");
    model.result().dataset(tag).set("data", "dset1");
    model.result().dataset(tag).set("pointx", repeat("0", ys.length));
    model.result().dataset(tag).set("pointy", join(ys));
    model.result().dataset(tag).set("pointz", repeat(String.valueOf(h), ys.length));
  }

  static void exportData(Model model, String tag, String data, String[] expr, String file) throws Exception {
    model.result().export().create(tag, "Data");
    model.result().export(tag).set("data", data);
    model.result().export(tag).set("expr", expr);
    model.result().export(tag).set("filename", file);
    model.result().export(tag).run();
  }

  /**
   * Crossed rebar grid at mid-thickness of the pit lining (floor and walls of the half model),
   * built as thin flat strips in work planes. The strips get a PEC boundary condition: COMSOL
   * 6.4 has no PEC on edges in Electromagnetic Waves. A flat strip of width w is electrically
   * equivalent to a round wire of radius w/4, so w_rebar = 4 x bar radius. Bars parallel to y
   * are offset by s/2 from x = 0 so that none lies in the PEC symmetry plane.
   */
  static void addRebarGrid(Model model, GeomSequence g) throws Exception {
    double s = model.param().evaluate("s_rebar");
    double w = model.param().evaluate("w_rebar");
    double px = model.param().evaluate("pit_x") / 2 + model.param().evaluate("t_pit") / 2;
    double py = model.param().evaluate("pit_y") / 2 + model.param().evaluate("t_pit") / 2;
    double zf = -(model.param().evaluate("d_pit") + model.param().evaluate("t_pit") / 2);
    double zt = -0.05; // keep bar ends just below the floor-level boundary

    List<Double> xs = new ArrayList<>();   // x positions of bars parallel to y / z
    for (double x = s / 2; x < px - 1e-6; x += s) xs.add(x);
    xs.add(px);
    List<Double> ys = new ArrayList<>();   // y positions of bars parallel to x / z
    for (double y = 0; y < py - 1e-6; y += s) { ys.add(y); if (y > 0) ys.add(-y); }
    ys.add(py); ys.add(-py);
    List<Double> zs = new ArrayList<>();   // z positions of horizontal wall bars
    for (double z = zf + s; z < zt - 1e-6; z += s) zs.add(z);
    zs.add(zt);

    // floor, plane xy at z = zf (local u = x, v = y)
    List<double[]> floor = new ArrayList<>();
    for (double y : ys) floor.add(new double[]{0, y - w / 2, px, w});
    for (double x : xs) floor.add(new double[]{x - w / 2, -py, w, 2 * py});
    workPlaneStrips(g, "wpRebarFloor", "xy", "quickz", zf, floor);

    // end wall, plane yz at x = px (local u = y, v = z)
    List<double[]> end = new ArrayList<>();
    for (double y : ys) end.add(new double[]{y - w / 2, zf, w, zt - zf});
    for (double z : zs) end.add(new double[]{-py, z - w / 2, 2 * py, w});
    workPlaneStrips(g, "wpRebarEnd", "yz", "quickx", px, end);

    // side walls, plane zx at y = +-py (local u = z, v = x)
    List<double[]> side = new ArrayList<>();
    for (double x : xs) if (x < px - 1e-6) side.add(new double[]{zf, x - w / 2, zt - zf, w});
    for (double z : zs) side.add(new double[]{z - w / 2, 0, w, px});
    workPlaneStrips(g, "wpRebarSideP", "zx", "quicky", py, side);
    workPlaneStrips(g, "wpRebarSideM", "zx", "quicky", -py, side);
  }

  /** Rectangles {u0, v0, du, dv} in a work plane, embedded as faces in 3D. */
  static void workPlaneStrips(GeomSequence g, String tag, String plane, String offsetProp,
                              double offset, List<double[]> rects) throws Exception {
    g.create(tag, "WorkPlane");
    g.feature(tag).set("quickplane", plane);
    g.feature(tag).set(offsetProp, String.valueOf(offset));
    g.feature(tag).set("unite", true);
    int i = 0;
    for (double[] r : rects) {
      String rt = "r" + (i++);
      g.feature(tag).geom().create(rt, "Rectangle");
      g.feature(tag).geom().feature(rt).set("pos", new String[]{String.valueOf(r[0]), String.valueOf(r[1])});
      g.feature(tag).geom().feature(rt).set("size", new String[]{String.valueOf(r[2]), String.valueOf(r[3])});
    }
  }

  /** Boundary selection of the rebar strips: thin boxes around the four grid planes. */
  static void rebarSelection(Model model) throws Exception {
    double px = model.param().evaluate("pit_x") / 2 + model.param().evaluate("t_pit") / 2;
    double py = model.param().evaluate("pit_y") / 2 + model.param().evaluate("t_pit") / 2;
    double zf = -(model.param().evaluate("d_pit") + model.param().evaluate("t_pit") / 2);
    double e = 1e-4, big = 100;
    double[][] boxes = {
        {-big, big, -big, big, zf - e, zf + e},     // floor
        {px - e, px + e, -big, big, -big, big},     // end wall
        {-big, big, py - e, py + e, -big, big},     // side wall +y
        {-big, big, -py - e, -py + e, -big, big}};  // side wall -y
    String[] names = new String[boxes.length];
    String[] keys = {"xmin", "xmax", "ymin", "ymax", "zmin", "zmax"};
    for (int b = 0; b < boxes.length; b++) {
      names[b] = "boxRebar" + b;
      model.component("comp1").selection().create(names[b], "Box");
      model.component("comp1").selection(names[b]).set("entitydim", 2);
      for (int k = 0; k < 6; k++) {
        model.component("comp1").selection(names[b]).set(keys[k], String.valueOf(boxes[b][k]));
      }
      model.component("comp1").selection(names[b]).set("condition", "inside");
    }
    model.component("comp1").selection().create("selRebar", "Union");
    model.component("comp1").selection("selRebar").set("entitydim", 2);
    model.component("comp1").selection("selRebar").set("input", names);
    model.component("comp1").selection("selRebar").label("Rebar strips");
  }

}
