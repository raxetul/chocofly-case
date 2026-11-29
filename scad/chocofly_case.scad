// Chocofly v3.0 — tilted bottom case (PLA, 2 prints: left + right)
// Parametric source of truth. Geometry data comes from chocofly_pcb_data.scad,
// generated from the real KiCad board by tools/extract_pcb.py.
//
// Frames
//   PCB frame : x right, y to the back, z up from the PCB bottom face (the board's own plane)
//   Desk frame: same x, plan y on the desk, z up from the desk. The PCB frame is the desk
//               frame rotated by `tilt` about the x axis through the front edge.
// Print each part as exported: flat bottom on the bed, no supports.

include <chocofly_pcb_data.scad>

/* [Output] */
part = "assembly"; // [assembly, left, right, full, pcb_ghost, keycaps_ghost, battery_ghost, clip_test, trial_cut]
trial_x = [-142, -22]; // trial_cut: plan x range of the left half (all 4 ribs, front wall -> back wall)

/* [Tilt and stack-up] */
tilt = 8;             // [5:0.5:15] typing angle (back raised), degrees
pcb_t = 1.6;          // PCB thickness
floor_t = 2.0;        // case floor thickness (10 layers @ 0.2 mm)
front_clear = 4.0;    // floor top -> PCB bottom at the front edge (tallest parts ~2.3 mm; +1 mm for battery room)
wall_t = 2.0;         // wall thickness (5 lines @ 0.4 mm); clip beams are recessed to clip_beam_t
wall_gap = 0.3;       // PCB edge -> wall clearance
wall_top_extra = 0;   // wall top above the PCB top face (0 = flush)
top_round_r = 1.0;    // round on the outer top edge of all walls (0 = sharp)

/* [PCB-side bumpers on the support ribs] */
pcb_bumper_d = 7.0;       // bumper diameter (one Ø7 bumper cut in half per pad)
pcb_bumper_h = 2.0;       // uncompressed bumper height
pcb_bumper_half = true;   // half-disc bumper: straight edge along the rib, round side to +x
pcb_bumper_preload = 0.2; // squeeze so the PCB never rattles
pad_rim = 0.4;            // pad radius beyond the bumper
rib_w = 1.6;              // rib thickness
rib_air = 0.5;            // vertical air where a rib passes under a part
rib_drop = 3.0;           // rib top this much lower than the pad tops (pads keep their height)
center_posts = true;      // extra bumper posts in the thumb/centre area

/* [Snap clips] */
clip_len = 14;        // flex beam length along the wall
clip_lip_w = 5;       // lip width
lip_overlap = 0.6;    // lip reach over the PCB top face
lip_t = 1.2;          // lip thickness
lip_clear = 0.1;      // PCB top face -> lip underside
slit_w = 0.6;         // relief slits around the beam
clip_beam_t = 1.4;    // flex beam thickness (inner recess; PLA strain 1.5 * t * 0.9 / 11.5^2 = 1.43 %)
clip_recess_ceil = 55; // recess ceiling slope from horizontal, deg (> 45: no support, clear of the overhang rule)
clip_flat = 3;        // clip head: flat top length (centred on the lip)
clip_ramp_l = 5;      // clip head: S-curve from the head top down to the wall top, each side
clip_ramp_n = 12;     // slices per S-curve
clip_tip_ext = 4.1;   // beam extension past the lip on the tip side = clip_flat/2 + clip_ramp_l - clip_lip_w/2 + 0.1
                      // (the tip slit sits just past the head, where the wall top is plain again)
lip_round = 0.5;      // round between the lip top and its snap slope (over the PCB)
slit_round_r = 0.3;   // round on the tip slit's top and outer vertical edges
shield_r = 1.5;       // dust shield behind each tip slit: inner radius of the half ring
shield_t = 0.8;       // shield thickness (2 perimeters)
shield_gap = 0.5;     // shield ends -> wall inner face, and shield -> rib legs (> 1 line width: the shield stays free)
shield_top_gap = 1.85; // shield top below the PCB bottom = rib_gap + 0.05: level with the support pad tops (0.05 lower: no coincident faces with a neighbouring pad), no bumper

/* [Battery bay (top centre)] */
battery = [30, 35, 5];  // x width, y length, thickness — default: 503035 LiPo
battery_clear = 0.6;
battery_pocket = 1.0;  // floor pocket under the battery (5 layers; 1.0 mm floor stays)
battery_rim_h = 2.4;   // 12 layers at 0.2 mm
battery_rim_t = 1.2;
battery_back_gap = 2.0; // battery back -> notch wall (battery model position)

/* [Wrist-rest locks (front wall)] */
wrist_lock = [6, 9, 3];   // dovetail channel: mouth width, back width, depth (mm); rest's rail = these - 0.4
wrist_boss_w = 12;        // inner housing core width along the front edge (full height)
wrist_top_r = 0.5;        // round on the housing top edges
wrist_ramp_max = 5;       // max ramp length at each housing end (a taller housing gets an elliptic curve)
wrist_back = 1.4;         // housing wall behind the channel
wrist_rail_gap = 2;       // channel top below the PCB bottom (min 1 mm)
wrist_roof = 1;           // housing roof above the channel top
wrist_lip_r = 0.5;        // round on the two mouth lips
wrist_lead_in = 0.4;      // entry chamfer at the channel bottom (2 layers at 0.2 mm)
wrist_bump_r = 0.6;       // click bump: half-round ridge on each slanted channel face, radius
wrist_bump_h = 0.3;       // bump height out of the face (rail clearance 0.2 -> 0.1 mm interference per side)
wrist_bump_z = 1.0;       // bump centre above the channel entrance (case bottom)

/* [Desk feet] */
desk_bumper_d = 10;
desk_bumper_recess = 0.6;  // 0 = no recess

/* [Split and joint] */
tab_clear = 0.15;
tab_neck = 5;
tab_head = 7.0;
tab_depth = 5.5;
seam_strip_w = 20;
seam_strip_h = 1.0;

/* [Openings] */
usb_relief_w = 14;
usb_relief_depth = 2.0;
switch_relief_depth = 1.0;

/* [Hidden] */
$fn = 40;
eps = 0.01;
ct = cos(tilt);
st = sin(tilt);
tt = tan(tilt);
yf = PCB_FRONT_Y;
z0 = floor_t + front_clear;                         // desk height of the PCB bottom at the front edge
rib_gap = pcb_bumper_h - pcb_bumper_preload;        // pad/rib top below the PCB bottom
pad_d = pcb_bumper_d + 2 * pad_rim;
assert(abs(shield_top_gap - rib_gap - 0.05) < 1e-6, "shield_top_gap must be rib_gap + 0.05 (level with the support pads)");
H_MAX = z0 + (PCB_BACK_Y - yf) * st + pcb_t + 10;

// ---------------------------------------------------------------- frame helpers
function yd(y, zp = 0) = yf + (y - yf) * ct - zp * st;       // plan y of a PCB-frame point
function zd(y, zp = 0) = z0 + (y - yf) * st + zp * ct;       // desk z of a PCB-frame point
function z_plane(y_plan, zp) = z0 + (y_plan - yf) * tt + zp / ct;  // PCB-frame plane zp above a plan y
function unit(v) = v / norm(v);

module pcb_frame() translate([0, yf, z0]) rotate([tilt, 0, 0]) translate([0, -yf, 0]) children();
module plan_at(zp) translate([0, yf - zp * st]) scale([1, ct]) translate([0, -yf]) children();
module above_plane(zp) pcb_frame() translate([-400, -400, zp]) cube([800, 800, 400]);

// plan footprint of the tilted PCB (both faces + the sweep between them)
module pcb_plan() minkowski() {
    plan_at(0) polygon(PCB_POCKET);
    translate([-eps / 2, -pcb_t * st]) square([eps, pcb_t * st + eps]);
}
module inner_2d() offset(r = wall_gap) pcb_plan();
module outer_2d() offset(r = wall_gap + wall_t) pcb_plan();

// ---------------------------------------------------------------- shell
// The wall top is the PCB-top plane plus a smooth bump at each clip (the clip head). The stepped outer
// round is cut relative to that same surface, so the heads merge into the wall with no seam or step.
module walls() difference() {
    intersection() { linear_extrude(H_MAX) difference() { outer_2d(); inner_2d(); } wall_top_body(0); }
    top_round_cut();
}
// everything below the wall top surface, lowered by d
module wall_top_body(d) union() {
    pcb_frame() translate([-400, -400, pcb_t + wall_top_extra - d - 400]) cube([800, 800, 400]);
    for (c = CLIPS) clip_bump(c, d);
}
// clip head height along the edge (u = 0 at the lip centre); ends 0.05 under the plane (no coplanar faces)
function head_h(u) = let(a = clip_flat / 2, x = abs(u), H = lip_clear + lip_t)
    x <= a ? H : (H + 0.05) * (1 + cos(180 * min(1, (x - a) / clip_ramp_l))) / 2 - 0.05;
head_us = let(a = clip_flat / 2, L = clip_ramp_l, n = clip_ramp_n)
    concat([for (i = [0 : n]) -a - L + L * i / n], [for (i = [0 : n]) a + L * i / n]);
module clip_bump(c, d) for (i = [0 : len(head_us) - 2]) hull() for (u = [head_us[i], head_us[i + 1]])
    in_clip_pcb(c) translate([u - 0.0005, -4, pcb_t - 3]) cube([0.001, 8, 3 + head_h(u) - d]);
// stepped quarter round (0.2 mm steps) on the outer top edge of all walls (and clip heads)
top_round_n = max(1, round(top_round_r / 0.2));
module top_round_cut() if (top_round_r > 0)
    for (j = [0 : top_round_n - 1])
        let(r = top_round_r, h1 = r * (j + 1) / top_round_n, hm = r * (j + 0.5) / top_round_n,
            ins = r - sqrt(r * r - (r - hm) * (r - hm)))
            difference() {
                translate([0, 0, -1]) linear_extrude(H_MAX + 2)
                    difference() { offset(delta = 1) outer_2d(); offset(delta = -ins) outer_2d(); }
                wall_top_body(h1);
            }
module floor_plate() linear_extrude(floor_t) outer_2d();

// ---------------------------------------------------------------- ribs (one polyhedron each)
// profile: [[s0, s1, part_height], ...] notch intervals in PCB mm from the front end
function rib_depth(h) = max(rib_gap + rib_drop, h > 0 ? h + rib_air : 0);
function rib_breaks(prof, L) = [for (b = concat([0], [for (p = prof) each [p[0], p[1]]], [L])) b];
function piece_h(prof, a, b) = max(concat([0], [for (p = prof) if (p[0] <= a + 1e-6 && p[1] >= b - 1e-6) p[2]]));

module rib(r, prof) {
    P0 = [r[0], yd(r[1], -rib_gap)];
    P1 = [r[2], yd(r[3], -rib_gap)];
    Lp = norm(P1 - P0);
    Lk = norm([r[2] - r[0], r[3] - r[1]]);
    k = Lp / Lk;                                   // PCB length -> plan length
    br = rib_breaks(prof, Lk);
    function zt(s, h) = max(floor_t + 0.2, z_plane(P0[1] + (P1[1] - P0[1]) * (s / Lk), -rib_depth(h)));
    top = [for (i = [len(br) - 2 : -1 : 0])
              let(a = br[i], b = br[i + 1], h = piece_h(prof, a, b))
              if (b - a > 1e-6) each [[b * k, zt(b, h)], [a * k, zt(a, h)]]];
    translate([P0[0], P0[1], 0])
        rotate([0, 0, atan2(P1[1] - P0[1], P1[0] - P0[0])])
            rotate([90, 0, 0])
                linear_extrude(rib_w, center = true) polygon(concat([[0, 0], [Lp, 0]], top));
}

// bumper footprint: round, or a half disc (straight edge through p, round side towards p[2] deg),
// grown by pad_rim so the printed pad carries the whole bumper and overlaps the rib
module pad_2d(p) {
    if (pcb_bumper_half && len(p) > 2)
        offset(r = pad_rim) rotate(p[2]) intersection() {
            circle(d = pcb_bumper_d);
            translate([0, -pcb_bumper_d / 2]) square([pcb_bumper_d / 2, pcb_bumper_d]);
        }
    else circle(d = pad_d);
}
// bumper pad / post: vertical prism with a top parallel to the PCB
// p[3] = drop: the bumper rests on a part that hangs p[3] mm below the PCB, so the pad is that much lower
module pad(p) let(g = rib_gap + (len(p) > 3 ? p[3] : 0)) hull() {
    translate([p[0], yd(p[1], -g), 0]) linear_extrude(eps) pad_2d(p);
    pcb_frame() translate([p[0], p[1], -g - eps]) linear_extrude(eps) pad_2d(p);
}

// ---------------------------------------------------------------- battery bay
bat_in = [battery[0] + 2 * battery_clear, battery[1] + 2 * battery_clear];
bat_back = yd(NOTCH_BOTTOM_Y, 0) - wall_gap - battery_back_gap;   // plan y, bay inner back edge
bat_front = bat_back - bat_in[1];
// bay rim through the 2 front full posts and the 4 central risers (BATTERY_BAY); the notch wall closes the back
bay_plan = [for (p = BATTERY_BAY) [p[0], yd(p[1], -rib_gap)]];
bay_front = min([for (p = bay_plan) p[1]]);
module battery_rim() translate([0, 0, floor_t - eps]) linear_extrude(battery_rim_h + eps) intersection() {
    inner_2d();
    difference() {
        offset(delta = battery_rim_t / 2) polygon(bay_plan);
        offset(delta = -battery_rim_t / 2) polygon(bay_plan);
    }
}

// ---------------------------------------------------------------- seam strip (stiffens the joint)
module seam_strip() linear_extrude(floor_t + seam_strip_h) intersection() {
    inner_2d();
    translate([-seam_strip_w / 2, yf - 50]) square([seam_strip_w, bay_front - battery_rim_t - 0.5 - (yf - 50)]);
}

// ---------------------------------------------------------------- snap clips
// CLIPS rows: [x, y, tx, ty, nx, ny]  (lip centre on the PCB edge; t = lip->root; n = inward)
function clip_frame(c) = let(
    pd = [c[0], yd(c[1], 0)],
    td = unit([c[2], c[3] * ct]),
    n0 = [c[4], c[5] * ct],
    nd = unit(n0 - (n0 * td) * td),
    v_in = -(wall_gap + pcb_t * st * max(0, c[5])))
    [pd, td, nd, v_in];

module in_clip_plan(c) let(f = clip_frame(c))
    multmatrix([[f[1][0], f[2][0], 0, f[0][0]], [f[1][1], f[2][1], 0, f[0][1]], [0, 0, 1, 0], [0, 0, 0, 1]])
        children();
module in_clip_pcb(c)
    pcb_frame() multmatrix([[c[2], c[4], 0, c[0]], [c[3], c[5], 0, c[1]], [0, 0, 1, 0], [0, 0, 0, 1]]) children();

// Faces of the riser/slits are deliberately kept 0.1 mm off the lip faces: the lip lives in the
// tilted PCB frame, the wall in the desk frame, and near-coplanar faces make CGAL emit slivers.
// lip overhang over the PCB: sliced along the lip, tapered with a round at both ends, top 0.05 mm under the
// head top (inside the wall head), round between the top and the snap slope
function lip_taper(u) = let(x = abs(u), e = clip_lip_w / 2 - 0.8)
    x <= e ? 1 : (1 + cos(180 * min(1, (x - e) / 0.8))) / 2;
function bez(p0, p1, p2, n = 8) = [for (i = [0 : n]) let(t = i / n) (1 - t) * (1 - t) * p0 + 2 * (1 - t) * t * p1 + t * t * p2];
function lip_sec(u) = let(wb = pcb_t + lip_clear, T = pcb_t + head_h(u) - 0.05,
        lo = -0.15 + (lip_overlap + 0.15) * lip_taper(u), av = -wall_gap - 0.6,
        C = [lo, wb + 0.35], D = [-wall_gap + 0.1, T], E = [av, T],
        p1 = D + (C - D) / norm(C - D) * min(lip_round, 0.45 * norm(C - D)), p2 = D + [-0.1, 0])
    concat([[av, wb], [lo, wb], C], bez(p1, D, p2), [E]);
module clip_add(c) let(n = 2 * clip_ramp_n) for (i = [0 : n - 1]) hull()
    for (u = [-clip_lip_w / 2 + clip_lip_w * i / n, -clip_lip_w / 2 + clip_lip_w * (i + 1) / n])
        in_clip_pcb(c) translate([u, 0, 0]) rotate([90, 0, 90]) linear_extrude(0.001, center = true) polygon(lip_sec(u));

clip_u0 = -clip_lip_w / 2 - 0.1 - clip_tip_ext - slit_w;     // tip slit start (u, from the lip centre)
clip_root = clip_len - clip_lip_w / 2;                        // beam root (unchanged by clip_tip_ext)
assert(abs(clip_tip_ext - (clip_flat / 2 + clip_ramp_l - clip_lip_w / 2 + 0.1)) < 1e-6, "clip_tip_ext");

module clip_cut(c) {
    f = clip_frame(c);
    u0 = clip_u0;
    r = slit_round_r;
    vo = f[3] - wall_t;                            // outer wall face
    in_clip_plan(c) {
        // tip slit: frees the beam's free end from the rest of the wall
        translate([u0, f[3] - wall_t - 1, -1]) cube([slit_w, wall_t + 1 + slit_w + 0.3, H_MAX + 2]);
        // floor slit: frees the beam (and the floor strip under it) from the floor, at the recessed beam face
        translate([u0, f[3] - (wall_t - clip_beam_t) - 0.05, -1]) cube([clip_root - u0, slit_w + 0.05, floor_t + 2]);
    }
    // round on the slit's outer vertical edges; it stops 0.05 mm under the top round (no tangent contact)
    intersection() {
        in_clip_plan(c) difference() {
            translate([u0 - r, vo - 1, -1]) cube([slit_w + 2 * r, 1 + r, H_MAX + 2]);
            for (x = [u0 - r, u0 + slit_w + r]) translate([x, vo + r + 0.02, -2]) cylinder(r = r, h = H_MAX + 4, $fn = 24);
        }
        pcb_frame() translate([-400, -400, pcb_t - r - 0.05 - 400]) cube([800, 800, 400]);
    }
    // beam recess: the inner side of the beam is cut back to clip_beam_t, from the floor top up to the PCB
    // top; its ceiling slopes at clip_recess_ceil (prints without support), its root end a 45 deg taper in plan
    let(rd = wall_t - clip_beam_t, td = f[1], nd = f[2], kx = tt * td[1], ky = tt * nd[1],
        z0p = z_plane(f[0][1], pcb_t))
    intersection() {
        in_clip_plan(c) multmatrix([[1, 0, 0, 0], [0, 1, 0, 0], [kx, ky, 1, z0p], [0, 0, 0, 1]])
            intersection() {
                translate([u0 + slit_w / 2, 0, 0]) rotate([90, 0, 90]) linear_extrude(clip_root - u0 - slit_w / 2)
                    polygon([[f[3] - rd, -60], [f[3] + 0.3, -60], [f[3] + 0.3, 0.05], [f[3], 0.05],
                             [f[3] - rd, 0.05 - rd * tan(clip_recess_ceil)]]);
                translate([0, 0, -70]) linear_extrude(80) polygon([[u0, f[3] - rd - 0.01], [clip_root - rd, f[3] - rd - 0.01],
                    [clip_root, f[3] + 0.4], [u0, f[3] + 0.4]]);
            }
        translate([-400, -400, floor_t]) cube([800, 800, 100]);     // floor top: the floor stays
    }
    // round on the slit's top edges
    in_clip_pcb(c) difference() {
        translate([u0 - r, -5, pcb_t - r]) cube([slit_w + 2 * r, 10, 10]);
        for (x = [u0 - r, u0 + slit_w + r]) translate([x, 0, pcb_t - r - 0.02]) rotate([90, 0, 0])
            cylinder(r = r, h = 12, center = true, $fn = 24);
    }
}

// dust shield: a free-standing half ring on the floor behind the tip slit, open side toward the slit.
// Its ends stop shield_gap short of the wall; it is trimmed shield_gap short of any rib leg.
module slit_shield(c) let(f = clip_frame(c), uc = clip_u0 + slit_w / 2, vc = f[3] + shield_gap)
    difference() {
        in_clip_plan(c) translate([uc, vc, 0]) linear_extrude(H_MAX) intersection() {
            difference() { circle(r = shield_r + shield_t); circle(r = shield_r); }
            translate([-shield_r - shield_t - 1, 0]) square([2 * (shield_r + shield_t + 1), shield_r + shield_t + 1]);
        }
        above_plane(-shield_top_gap);
        for (l = concat(RIB_LEGS, SPINES)) translate([0, 0, -1]) linear_extrude(H_MAX + 2)
            hull() for (p = [[l[0], l[1]], [l[2], l[3]]]) translate([p[0], yd(p[1], -rib_gap)])
                circle(r = rib_w / 2 + shield_gap, $fn = 24);
    }

// ---------------------------------------------------------------- cutters
module desk_recesses() if (desk_bumper_recess > 0)
    for (p = DESK_BUMPERS) translate([p[0], yd(p[1], 0), -1]) cylinder(d = desk_bumper_d + 0.5, h = 1 + desk_bumper_recess);

module usb_relief() pcb_frame()
    translate([-usb_relief_w / 2, NOTCH_BOTTOM_Y - 1, pcb_t - usb_relief_depth])
        cube([usb_relief_w, wall_gap + wall_t + 4, 30]);

// wrist-rest locks (positions: WRIST_LOCKS, data/rib_layout.json): an inner housing behind the front wall
// carries a vertical dovetail channel. The mouth is in the outer wall face, the channel is open through the
// floor and closed at the top (wrist_rail_gap below the PCB). The rest's rail goes in from below: locked in x/y.
// Lock frame: x along the edge, y outward from the PCB edge.
wl_out = wall_gap + wall_t;                           // outer wall face, from the PCB edge
wl_back = wl_out - wrist_lock[2];                     // channel back face (under the PCB)
module in_lock_plan(w) let(e = unit([w[2], w[3] * ct]), n = unit([w[4], w[5] * ct]))
    multmatrix([[e[0], n[0], 0, w[0]], [e[1], n[1], 0, yd(w[1], 0)], [0, 0, 1, 0], [0, 0, 0, 1]]) children();
// housing: full-height core (wrist_boss_w), both ends run down to the floor as a concave curve (radius = height, at most wrist_ramp_max long),
// top edges rounded. Its top follows the PCB plane along the edge, 1 mm (wrist_rail_gap - wrist_roof) below it.
function wl_arc(cx, cz, r, a0, a1, n = 12, rz = -1) =
    [for (i = [0 : n]) let(a = a0 + (a1 - a0) * i / n) [cx + r * cos(a), cz + (rz < 0 ? r : rz) * sin(a)]];
module wrist_housing(w) let(e = unit([w[2], w[3] * ct]), n = unit([w[4], w[5] * ct]),
        yb = wl_back - wrist_back, yw = wl_out - 0.6, c = wrist_boss_w / 2,
        kx = tt * e[1],                                                     // top slope along the edge
        t0 = min(z_plane(yd(w[1], 0) + n[1] * yb, -(wrist_rail_gap - wrist_roof)),
                 z_plane(yd(w[1], 0) + n[1] * wl_out, -(wrist_rail_gap - wrist_roof))),
        tl = t0 - kx * c, tr = t0 + kx * c, hl = tl - floor_t, hr = tr - floor_t,
        rl = min(hl, wrist_ramp_max), rr = min(hr, wrist_ramp_max), q = wrist_top_r)
    in_lock_plan(w) intersection() {
        translate([0, yw, 0]) rotate([90, 0, 0]) linear_extrude(yw - yb)      // side view (x, z)
            offset(r = q) offset(delta = -q) polygon(concat(
                [[-c - rl, 0]], wl_arc(-c - rl, floor_t + hl, rl, -90, 0, rz = hl),
                [[-c, tl], [c, tr]],                                          // top, sloped along the edge
                wl_arc(c + rr, floor_t + hr, rr, 180, 270, rz = hr), [[c + rr, 0]]));
        multmatrix([[1, 0, 0, 0], [0, 1, 0, 0], [kx, 0, 1, 0], [0, 0, 0, 1]])  // section (y, z), sloped along x
            rotate([90, 0, 90]) linear_extrude(2 * (c + max(rl, rr)) + 2, center = true)
                polygon(concat([[yb, -1]], wl_arc(yb + q, t0 - q, q, 180, 90), [[yw + 1, t0], [yw + 1, -1]]));
    }
module wrist_bosses(side) for (w = WRIST_LOCKS) if (on_side(w[0], side)) wrist_housing(w);
module wrist_channel_2d() offset(r = -wrist_lip_r) offset(r = wrist_lip_r) union() {   // closing: round lips
    polygon([[-wrist_lock[1] / 2, wl_back], [wrist_lock[1] / 2, wl_back],
             [wrist_lock[0] / 2, wl_out], [-wrist_lock[0] / 2, wl_out]]);
    translate([-wrist_lock[0] / 2 - 2, wl_out]) square([wrist_lock[0] + 4, 2]);   // mouth slot in the wall face
}
// click bumps: one ridge along the middle of each slanted channel face, near the entrance. Added after the cuts.
module wrist_bumps(side) for (w = WRIST_LOCKS) if (on_side(w[0], side)) in_lock_plan(w)
    for (sx = [-1, 1]) let(p0 = [sx * wrist_lock[1] / 2, wl_back], p1 = [sx * wrist_lock[0] / 2, wl_out],
            L = norm(p1 - p0), d = (p1 - p0) / L, nin = sx * [-d[1], d[0]] * (d[1] > 0 ? 1 : -1),
            m = (p0 + p1) / 2 - nin * (wrist_bump_r - wrist_bump_h), k = L / 2 - wrist_bump_r - 0.5)
        hull() for (q = [m - d * k, m + d * k]) translate([q[0], q[1], wrist_bump_z]) sphere(r = wrist_bump_r, $fn = 24);
module wrist_channels(side) for (w = WRIST_LOCKS) if (on_side(w[0], side)) difference() {
    in_lock_plan(w) union() {
        translate([0, 0, -1]) linear_extrude(H_MAX + 2) wrist_channel_2d();
        for (k = [1 : 4]) let(t = wrist_lead_in * k / 4)           // stepped entry chamfer
            translate([0, 0, -1]) linear_extrude(1 + wrist_lead_in - t) offset(delta = t) wrist_channel_2d();
    }
    above_plane(-wrist_rail_gap);
}

module switch_relief() if (switch_relief_depth > 0) pcb_frame()
    translate([POWER_SWITCH[0], POWER_SWITCH[1], pcb_t - switch_relief_depth]) rotate([0, 0, POWER_SWITCH[2]])
        translate([-6, -6, 0]) cube([12, 12, 30]);

// ---------------------------------------------------------------- split
tab_y_plan = [for (y = TAB_Y) yd(y, 0)];
module left_region_2d(grow = 0) offset(delta = grow) union() {
    translate([-400, -400]) square([400, 800]);
    for (y = tab_y_plan) polygon([[-1, y - tab_neck / 2], [0, y - tab_neck / 2], [tab_depth, y - tab_head / 2],
                                  [tab_depth, y + tab_head / 2], [0, y + tab_neck / 2], [-1, y + tab_neck / 2]]);
}
module left_prism(grow = 0) translate([0, 0, -2]) linear_extrude(H_MAX + 4) left_region_2d(grow);

// ---------------------------------------------------------------- assembly of one side
function on_side(x, side) = side == "L" ? x < 0 : x > 0;
module shared_body() difference() {
    union() { floor_plate(); walls(); seam_strip(); battery_rim(); }
    battery_pocket_cut();
}
// floor pocket inside the battery rim (0.3 mm ledge at the rim); full floor kept under the bay corner posts.
// The battery is centred on the split line, so the pocket also thins the y = 52 dovetail to 1.0 mm.
module battery_pocket_cut() if (battery_pocket > 0)
    translate([0, 0, floor_t - battery_pocket]) linear_extrude(battery_pocket + 0.01) difference() {
        offset(delta = -battery_rim_t / 2 - 0.3) polygon(bay_plan);
        for (p = bay_plan) translate(p) circle(d = pad_d + 1.0);
    }

module side_features(side) {
    for (i = [0 : len(RIBS) - 1]) if (on_side(RIBS[i][0], side)) rib(RIBS[i], RIB_PROFILES[i]);
    for (l = RIB_LEGS) if (on_side(l[0], side)) rib(l, []);   // angled rib end -> wall, past a clip beam
    for (l = SPINES) if (on_side(l[0], side)) rib(l, []);     // horizontal stiffening spines (rib height)
    for (p = RIB_PADS) if (on_side(p[0], side)) pad(p);
    if (center_posts) for (p = CENTER_POSTS) if (on_side(p[0], side)) pad(p);
        else if (abs(p[0]) < 1e-6) {          // post on the centre line: each half prints its part of the pad
            if (side == "L") intersection() { pad(p); left_prism(); }
            else difference() { pad(p); left_prism(tab_clear); }
        }
    for (p = RISERS) if (on_side(p[0], side)) pad(p);
    for (c = CLIPS) if (on_side(c[0], side)) { clip_add(c); slit_shield(c); }
    wrist_bosses(side);
}
module side_cuts(side) {
    for (c = CLIPS) if (on_side(c[0], side)) clip_cut(c);
    desk_recesses();
    usb_relief();
    switch_relief();
    wrist_channels(side);
}

module case_side(side) union() {
    difference() {
        union() {
            if (side == "L") intersection() { shared_body(); left_prism(); }
            else difference() { shared_body(); left_prism(tab_clear); }
            side_features(side);
        }
        side_cuts(side);
    }
    wrist_bumps(side);
}

module case_full() difference() {
    union() { shared_body(); side_features("L"); side_features("R"); }
    side_cuts("L"); side_cuts("R");
}

// ---------------------------------------------------------------- visual references
module pcb_ghost() {
    color("DarkGreen") pcb_frame() linear_extrude(pcb_t) difference() {
        polygon(PCB_OUTLINE);
        for (c = PCB_CUTOUTS) polygon(c);
    }
    color("SteelBlue") pcb_frame() translate([-9, 54.54 - 16.5, pcb_t + 3.5]) cube([18, 33, 1.6]);  // nice!nano on sockets
}
module keycaps_ghost() color("Gainsboro") pcb_frame() for (k = KEYS)
    translate([k[0], k[1], pcb_t + 3.2]) rotate([0, 0, k[2]]) translate([-8.4, -8.4, 0]) cube([16.8, 16.8, 3]);
module battery_ghost() color("Orange")
    translate([-battery[0] / 2, bat_front + battery_clear, floor_t - battery_pocket]) cube(battery);

// ---------------------------------------------------------------- sanity checks (console)
pin_front_y = min([for (p = MCU_PINS) p[1]]) - 1.3;
bat_pin_clear = z_plane(yd(pin_front_y, 0), -ENV_MCU_PINS) - (floor_t - battery_pocket + battery[2]);
enc_clear = min([for (e = ENCODERS) z_plane(yd(e[1], 0), -ENV_ENCODER) - floor_t]);
echo(str("CASE tilt=", tilt, " front height=", z0 + pcb_t * ct, " back height=", zd(PCB_BACK_Y, pcb_t),
         " battery->pins clearance=", bat_pin_clear, " encoder->floor clearance=", enc_clear));
if (bat_pin_clear < 0.5) echo("WARNING: battery collides with MCU pins — thinner battery or more tilt");
if (enc_clear < 0.5) echo("WARNING: encoder roller may touch the floor");

// ---------------------------------------------------------------- output
if (part == "left") case_side("L");
else if (part == "right") case_side("R");
else if (part == "full") case_full();
else if (part == "pcb_ghost") pcb_ghost();
else if (part == "keycaps_ghost") keycaps_ghost();
else if (part == "battery_ghost") battery_ghost();
else if (part == "clip_test") intersection() {
    case_side("L");
    translate([CLIPS[6][0] - 22, yd(CLIPS[6][1], 0) - 22, -1]) cube([44, 44, H_MAX]);
}
else if (part == "trial_cut") intersection() {   // supports + tilt check: full depth strip of the left half
    case_side("L");
    translate([trial_x[0], -400, -1]) cube([trial_x[1] - trial_x[0], 800, H_MAX + 2]);
}
else {
    color("SlateGray") case_side("L");
    color("LightSlateGray") case_side("R");
    %pcb_ghost();
    %keycaps_ghost();
    battery_ghost();
}
