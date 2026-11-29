FeatureScript 1576;
import(path : "onshape/std/geometry.fs", version : "1576.0");

/*
 * SR-72 Lifting-Body FPV UAV  -  parametric airframe feature
 * -----------------------------------------------------------
 * Builds the outer mould line of the twin-pusher blended-wing aircraft described
 * in SR72-UAV.md, then cuts it into the printable modules:
 *
 *   C1 nose / camera, C2 battery bay, C3 avionics bay, C4 tail + motor pods,
 *   R1/L1 outer front, R2/L2 outer rear, elevons x2, hatch front / rear,
 *   sharklet roots x2, sharklet blades x2, motor plates x2
 *
 * plus the carbon tubes (as parts, with channels cut for them), and optional
 * hardware / electronics reference bodies and CG / NP marker pins.
 *
 * Coordinates (mm): x aft from the lens face, y to the right wing, z up.
 *
 * Airfoils are parametric approximations of the sections named in the doc
 * (NACA-style thickness + cubic reflexed camber line), not the published
 * MH78 / S5010 coordinates. Thickness, camber and reflex are parameters.
 * Skins, geodesic lattice, glue flanges, servo pockets and decks are NOT
 * modelled: the parts are solid OML bodies (slice them with 1 perimeter or
 * shell them in Onshape).
 */

// ------------------------------------------------------------------ bounds
const B_NOSE_CUT    = { (millimeter) : [0, 35, 300] } as LengthBoundSpec;
const B_ROOT_TE     = { (millimeter) : [100, 600, 3000] } as LengthBoundSpec;
const B_NOSE_EXP    = { (unitless) : [0.3, 0.85, 2] } as RealBoundSpec;
const B_BLEND_Y     = { (millimeter) : [5, 60, 2000] } as LengthBoundSpec;
const B_JOINT_Y     = { (millimeter) : [10, 120, 2000] } as LengthBoundSpec;
const B_JOINT_LE    = { (millimeter) : [0, 245, 3000] } as LengthBoundSpec;
const B_SEMI        = { (millimeter) : [20, 225, 3000] } as LengthBoundSpec;
const B_TIP_LE      = { (millimeter) : [0, 425, 3000] } as LengthBoundSpec;
const B_TIP_CHORD   = { (millimeter) : [10, 166, 2000] } as LengthBoundSpec;

const B_TC_ROOT     = { (unitless) : [3, 11.5, 25] } as RealBoundSpec;
const B_CAMBER_ROOT = { (unitless) : [0, 1.5, 8] } as RealBoundSpec;
const B_REFLEX_ROOT = { (unitless) : [30, 70, 100] } as RealBoundSpec;
const B_TC_TIP      = { (unitless) : [3, 9.8, 25] } as RealBoundSpec;
const B_CAMBER_TIP  = { (unitless) : [0, 1.2, 8] } as RealBoundSpec;
const B_REFLEX_TIP  = { (unitless) : [30, 75, 100] } as RealBoundSpec;
const B_WASHOUT     = { (degree) : [-10, 3, 10] } as AngleBoundSpec;
const B_TE_THK      = { (millimeter) : [0.2, 0.8, 5] } as LengthBoundSpec;

const B_BEND_R      = { (millimeter) : [2, 24, 300] } as LengthBoundSpec;
const B_CANT        = { (degree) : [10, 80, 90] } as AngleBoundSpec;
const B_BLADE_LEN   = { (millimeter) : [5, 50, 500] } as LengthBoundSpec;
const B_SW_LE0      = { (degree) : [0, 55, 85] } as AngleBoundSpec;
const B_SW_LE1      = { (degree) : [0, 75, 85] } as AngleBoundSpec;
const B_SW_TE       = { (degree) : [-30, 42, 80] } as AngleBoundSpec;

const B_POD_Y       = { (millimeter) : [0, 75, 2000] } as LengthBoundSpec;
const B_POD_START   = { (millimeter) : [0, 400, 3000] } as LengthBoundSpec;
const B_POD_END     = { (millimeter) : [0, 600, 3000] } as LengthBoundSpec;
const B_POD_DIA     = { (millimeter) : [5, 35, 300] } as LengthBoundSpec;
const B_POD_Z       = { (millimeter) : [-200, 0, 200] } as LengthBoundSpec;
const B_LENS_DIA    = { (millimeter) : [0, 14, 80] } as LengthBoundSpec;
const B_LENS_DEPTH  = { (millimeter) : [1, 30, 200] } as LengthBoundSpec;

const B_SPLIT_C1    = { (millimeter) : [1, 70, 3000] } as LengthBoundSpec;
const B_SPLIT_C2    = { (millimeter) : [1, 272, 3000] } as LengthBoundSpec;
const B_SPLIT_C3    = { (millimeter) : [1, 452, 3000] } as LengthBoundSpec;
const B_SPLIT_OUTER = { (millimeter) : [1, 425, 3000] } as LengthBoundSpec;

const B_HATCH_START = { (millimeter) : [1, 72, 3000] } as LengthBoundSpec;
const B_HATCH_END   = { (millimeter) : [1, 360, 3000] } as LengthBoundSpec;
const B_HATCH_W     = { (millimeter) : [5, 54, 500] } as LengthBoundSpec;
const B_HATCH_Z     = { (millimeter) : [-100, 14, 200] } as LengthBoundSpec;

const B_ELEV_Y0     = { (millimeter) : [1, 126, 3000] } as LengthBoundSpec;
const B_ELEV_Y1     = { (millimeter) : [1, 222, 3000] } as LengthBoundSpec;
const B_HINGE_IN    = { (millimeter) : [1, 525, 3000] } as LengthBoundSpec;
const B_HINGE_OUT   = { (millimeter) : [1, 552, 3000] } as LengthBoundSpec;
const B_HINGE_GAP   = { (millimeter) : [0, 0.5, 5] } as LengthBoundSpec;

const B_MAIN_X      = { (millimeter) : [0, 325, 3000] } as LengthBoundSpec;
const B_MAIN_SWEEP  = { (degree) : [0, 34, 80] } as AngleBoundSpec;
const B_MAIN_LEN    = { (millimeter) : [10, 250, 3000] } as LengthBoundSpec;
const B_REAR_X      = { (millimeter) : [0, 425, 3000] } as LengthBoundSpec;
const B_REAR_END_Y  = { (millimeter) : [10, 232, 3000] } as LengthBoundSpec;
const B_REAR_LEN    = { (millimeter) : [10, 261, 3000] } as LengthBoundSpec;
const B_SHARK_TUBE  = { (millimeter) : [5, 80, 500] } as LengthBoundSpec;
const B_CLEARANCE   = { (millimeter) : [0, 0.1, 2] } as LengthBoundSpec;

const B_BATT_X      = { (millimeter) : [0, 146, 3000] } as LengthBoundSpec;
const B_CG_X        = { (millimeter) : [0, 261, 3000] } as LengthBoundSpec;
const B_NP_X        = { (millimeter) : [0, 295, 3000] } as LengthBoundSpec;
const B_EXPLODE     = { (millimeter) : [0, 0, 1000] } as LengthBoundSpec;

const N_PTS = 30;          // points per airfoil surface (cosine spaced)
const MAIN_Y0 = 4;         // inboard end of each main spar (mm off centreline)
const REAR_Y0 = 3;         // inboard end of each rear spar
const SHARK_TUBE_FRAC = 0.55; // sharklet tube runs along this chord fraction

// ----------------------------------------------------------------- feature
annotation { "Feature Type Name" : "SR-72 UAV airframe" }
export const sr72Airframe = defineFeature(function(context is Context, id is Id, definition is map)
    precondition
    {
        // --- planform
        annotation { "Name" : "Virtual nose apex ahead of lens face" }
        isLength(definition.noseCut, B_NOSE_CUT);
        annotation { "Name" : "Root trailing edge x" }
        isLength(definition.rootTE, B_ROOT_TE);
        annotation { "Name" : "Forebody LE shape exponent" }
        isReal(definition.noseExp, B_NOSE_EXP);
        annotation { "Name" : "Airfoil blend start y" }
        isLength(definition.blendY, B_BLEND_Y);
        annotation { "Name" : "Panel joint y (blend end)" }
        isLength(definition.jointY, B_JOINT_Y);
        annotation { "Name" : "Leading edge x at panel joint" }
        isLength(definition.jointLE, B_JOINT_LE);
        annotation { "Name" : "Semi-span (wing tip y)" }
        isLength(definition.semi, B_SEMI);
        annotation { "Name" : "Tip leading edge x" }
        isLength(definition.tipLE, B_TIP_LE);
        annotation { "Name" : "Tip chord" }
        isLength(definition.tipChord, B_TIP_CHORD);

        // --- sections
        annotation { "Name" : "Root thickness (% chord)  [MH78]" }
        isReal(definition.tcRoot, B_TC_ROOT);
        annotation { "Name" : "Root camber (% chord)" }
        isReal(definition.camberRoot, B_CAMBER_ROOT);
        annotation { "Name" : "Root reflex point (% chord)" }
        isReal(definition.reflexRoot, B_REFLEX_ROOT);
        annotation { "Name" : "Outer thickness (% chord)  [S5010]" }
        isReal(definition.tcTip, B_TC_TIP);
        annotation { "Name" : "Outer camber (% chord)" }
        isReal(definition.camberTip, B_CAMBER_TIP);
        annotation { "Name" : "Outer reflex point (% chord)" }
        isReal(definition.reflexTip, B_REFLEX_TIP);
        annotation { "Name" : "Washout outboard of joint" }
        isAngle(definition.washout, B_WASHOUT);
        annotation { "Name" : "Trailing edge thickness" }
        isLength(definition.teThk, B_TE_THK);

        // --- sharklets
        annotation { "Name" : "Sharklets", "Default" : true }
        definition.sharklets is boolean;
        if (definition.sharklets)
        {
            annotation { "Name" : "Sharklet bend radius" }
            isLength(definition.bendR, B_BEND_R);
            annotation { "Name" : "Sharklet cant" }
            isAngle(definition.cant, B_CANT);
            annotation { "Name" : "Sharklet blade length" }
            isLength(definition.bladeLen, B_BLADE_LEN);
            annotation { "Name" : "Blade LE sweep at root" }
            isAngle(definition.swLE0, B_SW_LE0);
            annotation { "Name" : "Blade LE sweep at tip" }
            isAngle(definition.swLE1, B_SW_LE1);
            annotation { "Name" : "Blade TE sweep" }
            isAngle(definition.swTE, B_SW_TE);
        }

        // --- motor pods and nose
        annotation { "Name" : "Motor pod y (each side)" }
        isLength(definition.podY, B_POD_Y);
        annotation { "Name" : "Pod start x" }
        isLength(definition.podStart, B_POD_START);
        annotation { "Name" : "Pod end / firewall x" }
        isLength(definition.podEnd, B_POD_END);
        annotation { "Name" : "Pod diameter" }
        isLength(definition.podDia, B_POD_DIA);
        annotation { "Name" : "Pod axis z" }
        isLength(definition.podZ, B_POD_Z);
        annotation { "Name" : "Camera lens bore diameter (0 = none)" }
        isLength(definition.lensDia, B_LENS_DIA);
        annotation { "Name" : "Camera lens bore depth" }
        isLength(definition.lensDepth, B_LENS_DEPTH);

        // --- modules
        annotation { "Name" : "Split into print modules", "Default" : true }
        definition.splitModules is boolean;
        if (definition.splitModules)
        {
            annotation { "Name" : "C1 / C2 split x" }
            isLength(definition.splitC1, B_SPLIT_C1);
            annotation { "Name" : "C2 / C3 split x (also hatch split)" }
            isLength(definition.splitC2, B_SPLIT_C2);
            annotation { "Name" : "C3 / C4 split x" }
            isLength(definition.splitC3, B_SPLIT_C3);
            annotation { "Name" : "Outer panel front / rear split x" }
            isLength(definition.splitOuter, B_SPLIT_OUTER);
            annotation { "Name" : "Explode distance" }
            isLength(definition.explode, B_EXPLODE);
        }

        annotation { "Name" : "Hatch", "Default" : true }
        definition.hatch is boolean;
        if (definition.hatch)
        {
            annotation { "Name" : "Hatch start x" }
            isLength(definition.hatchStart, B_HATCH_START);
            annotation { "Name" : "Hatch end x" }
            isLength(definition.hatchEnd, B_HATCH_END);
            annotation { "Name" : "Hatch width" }
            isLength(definition.hatchW, B_HATCH_W);
            annotation { "Name" : "Hatch cut height z" }
            isLength(definition.hatchZ, B_HATCH_Z);
        }

        annotation { "Name" : "Elevons", "Default" : true }
        definition.elevons is boolean;
        if (definition.elevons)
        {
            annotation { "Name" : "Elevon inboard y" }
            isLength(definition.elevY0, B_ELEV_Y0);
            annotation { "Name" : "Elevon outboard y" }
            isLength(definition.elevY1, B_ELEV_Y1);
            annotation { "Name" : "Hinge x at inboard end" }
            isLength(definition.hingeIn, B_HINGE_IN);
            annotation { "Name" : "Hinge x at outboard end" }
            isLength(definition.hingeOut, B_HINGE_OUT);
            annotation { "Name" : "Hinge / end gap" }
            isLength(definition.hingeGap, B_HINGE_GAP);
        }

        // --- spars
        annotation { "Name" : "Carbon tubes + channels", "Default" : true }
        definition.spars is boolean;
        if (definition.spars)
        {
            annotation { "Name" : "Main spar (6 mm) inboard x" }
            isLength(definition.mainX, B_MAIN_X);
            annotation { "Name" : "Main spar sweep" }
            isAngle(definition.mainSweep, B_MAIN_SWEEP);
            annotation { "Name" : "Main spar length" }
            isLength(definition.mainLen, B_MAIN_LEN);
            annotation { "Name" : "Rear spar (3 mm) inboard x" }
            isLength(definition.rearX, B_REAR_X);
            annotation { "Name" : "Rear spar outboard end y (sharklet socket)" }
            isLength(definition.rearEndY, B_REAR_END_Y);
            annotation { "Name" : "Rear spar length" }
            isLength(definition.rearLen, B_REAR_LEN);
            annotation { "Name" : "Sharklet tube (3 mm) length" }
            isLength(definition.sharkTube, B_SHARK_TUBE);
            annotation { "Name" : "Hole clearance (ABS/ASA shrink)" }
            isLength(definition.clearance, B_CLEARANCE);
        }

        // --- reference
        annotation { "Name" : "Hardware / electronics reference bodies", "Default" : false }
        definition.hardware is boolean;
        if (definition.hardware)
        {
            annotation { "Name" : "Battery pack centre x" }
            isLength(definition.battX, B_BATT_X);
        }
        annotation { "Name" : "CG / NP marker pins", "Default" : true }
        definition.markers is boolean;
        if (definition.markers)
        {
            annotation { "Name" : "CG target x" }
            isLength(definition.cgX, B_CG_X);
            annotation { "Name" : "Neutral point x" }
            isLength(definition.npX, B_NP_X);
        }
    }
    {
        const p = readParams(definition);
        checkParams(p);

        // 1. Wing / centre body: one loft across the full span
        buildWing(context, id + "wing", p);
        var airframe = bodyAt(context, id, centrePt(p, 300));

        // 2. Blended motor pods
        var pods = [];
        for (var side in [1, -1])
        {
            const podId = id + ("pod" ~ (side > 0 ? "R" : "L"));
            buildPod(context, podId, p, side);
            pods = append(pods, qCreatedBy(podId, EntityType.BODY));
        }
        opBoolean(context, id + "podUnion", {
                    "tools" : qUnion(concatenateArrays([[airframe], pods])),
                    "operationType" : BooleanOperationType.UNION });
        airframe = bodyAt(context, id, centrePt(p, 300));

        // 3. Truncated nose (flat lens face at x = 0) and lens bore
        fCuboid(context, id + "noseBox", {
                    "corner1" : vector(-p.noseCut - 50, -3 * p.semi, -500) * millimeter,
                    "corner2" : vector(0, 3 * p.semi, 500) * millimeter });
        opBoolean(context, id + "noseCutOp", {
                    "targets" : airframe, "tools" : qCreatedBy(id + "noseBox", EntityType.BODY),
                    "operationType" : BooleanOperationType.SUBTRACTION });
        if (p.lensDia > 0.5)
        {
            const zl = midZ(p, 0, 0);
            fCylinder(context, id + "lens", {
                        "bottomCenter" : vector(-1, 0, zl) * millimeter,
                        "topCenter" : vector(p.lensDepth, 0, zl) * millimeter,
                        "radius" : 0.5 * p.lensDia * millimeter });
            opBoolean(context, id + "lensCut", {
                        "targets" : bodyAt(context, id, centrePt(p, 300)),
                        "tools" : qCreatedBy(id + "lens", EntityType.BODY),
                        "operationType" : BooleanOperationType.SUBTRACTION });
        }

        // 4. Sharklets (root/bend + blade, each side, separate bodies)
        if (p.sharklets)
        {
            for (var side in [1, -1])
                buildSharklet(context, id + ("shark" ~ (side > 0 ? "R" : "L")), p, side);
        }

        // 5. Hatch
        if (p.hatch)
        {
            fCuboid(context, id + "hatchBoxA", {
                        "corner1" : vector(p.hatchStart, -0.5 * p.hatchW, p.hatchZ) * millimeter,
                        "corner2" : vector(p.hatchEnd, 0.5 * p.hatchW, 500) * millimeter });
            fCuboid(context, id + "hatchBoxB", {
                        "corner1" : vector(p.hatchStart, -0.5 * p.hatchW, p.hatchZ) * millimeter,
                        "corner2" : vector(p.hatchEnd, 0.5 * p.hatchW, 500) * millimeter });
            carveOut(context, id + "hatchCarve", bodyAt(context, id, centrePt(p, 300)),
                    qCreatedBy(id + "hatchBoxA", EntityType.BODY), qCreatedBy(id + "hatchBoxB", EntityType.BODY));
        }

        // 6. Elevons
        if (p.elevons)
        {
            for (var side in [1, -1])
            {
                const eId = id + ("elev" ~ (side > 0 ? "R" : "L"));
                const xb = p.rootTE + 200;
                const g = p.hingeGap;
                prismXY(context, eId + "keep", [
                            [p.hingeIn, side * p.elevY0], [xb, side * p.elevY0],
                            [xb, side * p.elevY1], [p.hingeOut, side * p.elevY1]]);
                prismXY(context, eId + "cut", [
                            [p.hingeIn - g, side * (p.elevY0 - g)], [xb, side * (p.elevY0 - g)],
                            [xb, side * (p.elevY1 + g)], [p.hingeOut - g, side * (p.elevY1 + g)]]);
                carveOut(context, eId + "carve", bodyAt(context, id, centrePt(p, 300)),
                        qCreatedBy(eId + "keep", EntityType.BODY), qCreatedBy(eId + "cut", EntityType.BODY));
            }
        }

        // 7. Spar channels
        const spars = p.spars ? sparDefs(p) : [];
        if (size(spars) > 0)
        {
            var channels = [];
            for (var i = 0; i < size(spars); i += 1)
            {
                fCylinder(context, id + ("chan" ~ i), {
                            "bottomCenter" : spars[i].a * millimeter,
                            "topCenter" : spars[i].b * millimeter,
                            "radius" : (spars[i].r + p.clearance) * millimeter });
                channels = append(channels, qCreatedBy(id + ("chan" ~ i), EntityType.BODY));
            }
            var targets = [bodyAt(context, id, centrePt(p, 300))];
            if (p.sharklets)
            {
                for (var side in [1, -1])
                {
                    targets = append(targets, bodyAt(context, id, sharkRootPt(p, side)));
                    targets = append(targets, bodyAt(context, id, bladePt(p, 0.3 * p.bladeLen, side, 0.4)));
                }
            }
            opBoolean(context, id + "chanCut", {
                        "targets" : qUnion(targets), "tools" : qUnion(channels),
                        "operationType" : BooleanOperationType.SUBTRACTION });
        }

        // 8. Split into modules
        if (p.splitModules)
        {
            splitPlane(context, id + "sYR", bodyAt(context, id, centrePt(p, 300)), vector(0, p.jointY, 0), vector(0, 1, 0));
            splitPlane(context, id + "sYL", bodyAt(context, id, centrePt(p, 300)), vector(0, -p.jointY, 0), vector(0, 1, 0));
            splitPlane(context, id + "sC3", bodyAt(context, id, centrePt(p, 300)), vector(p.splitC3, 0, 0), vector(1, 0, 0));
            splitPlane(context, id + "sC2", bodyAt(context, id, centrePt(p, 0.5 * (p.splitC1 + p.splitC2))), vector(p.splitC2, 0, 0), vector(1, 0, 0));
            splitPlane(context, id + "sC1", bodyAt(context, id, centrePt(p, 0.5 * p.splitC1)), vector(p.splitC1, 0, 0), vector(1, 0, 0));
            for (var side in [1, -1])
                splitPlane(context, id + ("sO" ~ (side > 0 ? "R" : "L")), bodyAt(context, id, outerFrontPt(p, side)),
                        vector(p.splitOuter, 0, 0), vector(1, 0, 0));
            if (p.hatch && p.hatchStart < p.splitC2 && p.hatchEnd > p.splitC2)
                splitPlane(context, id + "sH", bodyAt(context, id, hatchPt(p, 0.5 * (p.hatchStart + p.hatchEnd))),
                        vector(p.splitC2, 0, 0), vector(1, 0, 0));
        }

        // 9. Name, colour and collect the printed parts
        const cBody = color(0.20, 0.21, 0.24);
        const cOuter = color(0.30, 0.32, 0.36);
        const cElev = color(0.85, 0.45, 0.15);
        const cHatch = color(0.25, 0.55, 0.80);
        const cShark = color(0.55, 0.58, 0.62);
        const cPlate = color(0.80, 0.70, 0.20);
        const cTube = color(0.05, 0.05, 0.05);
        const cBatt = color(0.20, 0.65, 0.30);
        const cFc = color(0.70, 0.20, 0.25);
        const e = p.splitModules ? p.explode : 0;

        var parts = []; // [query, name, colour, explode offset]
        if (p.splitModules)
        {
            parts = append(parts, [bodyAt(context, id, centrePt(p, 0.5 * p.splitC1)), "C1 nose / camera", cBody, vector(-2 * e, 0, 0)]);
            parts = append(parts, [bodyAt(context, id, centrePt(p, 0.5 * (p.splitC1 + p.splitC2))), "C2 battery bay", cBody, vector(-e, 0, 0)]);
            parts = append(parts, [bodyAt(context, id, centrePt(p, 0.5 * (p.splitC2 + p.splitC3))), "C3 avionics bay", cBody, vector(0, 0, 0)]);
            parts = append(parts, [bodyAt(context, id, centrePt(p, p.splitC3 + 0.3 * (p.rootTE - p.splitC3))), "C4 tail + motor pods", cBody, vector(e, 0, 0)]);
            for (var side in [1, -1])
            {
                const s = side > 0 ? "R" : "L";
                parts = append(parts, [bodyAt(context, id, outerFrontPt(p, side)), s ~ "1 outer front", cOuter, vector(0, side * e, 0)]);
                parts = append(parts, [bodyAt(context, id, outerRearPt(p, side)), s ~ "2 outer rear", cOuter, vector(0.6 * e, side * e, 0)]);
            }
            if (p.hatch)
            {
                if (p.hatchStart < p.splitC2 && p.hatchEnd > p.splitC2)
                {
                    parts = append(parts, [bodyAt(context, id, hatchPt(p, 0.5 * (p.hatchStart + p.splitC2))), "Hatch front", cHatch, vector(-0.3 * e, 0, 1.5 * e)]);
                    parts = append(parts, [bodyAt(context, id, hatchPt(p, 0.5 * (p.splitC2 + p.hatchEnd))), "Hatch rear", cHatch, vector(0.3 * e, 0, 1.5 * e)]);
                }
                else
                    parts = append(parts, [bodyAt(context, id, hatchPt(p, 0.5 * (p.hatchStart + p.hatchEnd))), "Hatch", cHatch, vector(0, 0, 1.5 * e)]);
            }
        }
        else
        {
            parts = append(parts, [bodyAt(context, id, centrePt(p, 300)), "Airframe (unsplit)", cBody, vector(0, 0, 0)]);
            if (p.hatch)
                parts = append(parts, [bodyAt(context, id, hatchPt(p, 0.5 * (p.hatchStart + p.hatchEnd))), "Hatch", cHatch, vector(0, 0, 0)]);
        }
        for (var side in [1, -1])
        {
            const s = side > 0 ? "R" : "L";
            if (p.elevons)
                parts = append(parts, [bodyAt(context, id, elevonPt(p, side)), "Elevon " ~ s, cElev, vector(1.6 * e, side * 1.2 * e, 0)]);
            if (p.sharklets)
            {
                parts = append(parts, [bodyAt(context, id, sharkRootPt(p, side)), "Sharklet root " ~ s, cShark, vector(0.6 * e, side * 2 * e, 0)]);
                parts = append(parts, [bodyAt(context, id, bladePt(p, 0.3 * p.bladeLen, side, 0.4)), "Sharklet blade " ~ s, cShark, vector(0.6 * e, side * 2.4 * e, 0.8 * e)]);
            }
        }

        // freeze the queries before anything else is created or moved
        for (var i = 0; i < size(parts); i += 1)
        {
            parts[i] = [qUnion(evaluateQuery(context, parts[i][0])), parts[i][1], parts[i][2], parts[i][3]];
            nameBody(context, parts[i][0], parts[i][1], parts[i][2]);
        }

        // 10. Motor plates (printed, 39 mm dia x 4 on the firewall)
        for (var side in [1, -1])
        {
            const s = side > 0 ? "R" : "L";
            const mId = id + ("plate" ~ s);
            fCylinder(context, mId, {
                        "bottomCenter" : vector(p.podEnd, side * p.podY, p.podZ) * millimeter,
                        "topCenter" : vector(p.podEnd + 4, side * p.podY, p.podZ) * millimeter,
                        "radius" : 19.5 * millimeter });
            const q = qCreatedBy(mId, EntityType.BODY);
            nameBody(context, q, "Motor plate " ~ s, cPlate);
            parts = append(parts, [qUnion(evaluateQuery(context, q)), "", cPlate, vector(2 * e, 0, 0)]);
        }

        // 11. Carbon tubes
        for (var i = 0; i < size(spars); i += 1)
        {
            const tId = id + ("tube" ~ i);
            fCylinder(context, tId, {
                        "bottomCenter" : spars[i].a * millimeter,
                        "topCenter" : spars[i].b * millimeter,
                        "radius" : spars[i].r * millimeter });
            nameBody(context, qCreatedBy(tId, EntityType.BODY), spars[i].name, cTube);
        }

        // 12. Hardware / electronics reference bodies
        if (p.hardware)
        {
            for (var side in [1, -1])
            {
                const s = side > 0 ? "R" : "L";
                const x0 = p.podEnd + 4;
                fCylinder(context, id + ("motor" ~ s), {
                            "bottomCenter" : vector(x0, side * p.podY, p.podZ) * millimeter,
                            "topCenter" : vector(x0 + 22, side * p.podY, p.podZ) * millimeter,
                            "radius" : 14 * millimeter });
                nameBody(context, qCreatedBy(id + ("motor" ~ s), EntityType.BODY), "REF motor 2207 " ~ s, color(0.6, 0.6, 0.6));
                fCylinder(context, id + ("prop" ~ s), {
                            "bottomCenter" : vector(x0 + 26, side * p.podY, p.podZ) * millimeter,
                            "topCenter" : vector(x0 + 28, side * p.podY, p.podZ) * millimeter,
                            "radius" : 65 * millimeter });
                nameBody(context, qCreatedBy(id + ("prop" ~ s), EntityType.BODY), "REF prop disc 5.1in " ~ s, color(0.9, 0.9, 0.9));
            }
            const zb = midZ(p, p.battX, 0);
            refBox(context, id + "batt", vector(p.battX, 0, zb), vector(155, 48, 36), "REF battery 4S 5000", cBatt);
            const vtxX = p.battX + 77.5 + 25;
            const zv = midZ(p, vtxX, 0);
            refBox(context, id + "vtx", vector(vtxX, 0, zv), vector(36, 36, 12), "REF VTX", cBatt);
            refBox(context, id + "escR", vector(vtxX, 32, zv), vector(40, 22, 8), "REF ESC R", cFc);
            refBox(context, id + "escL", vector(vtxX, -32, zv), vector(40, 22, 8), "REF ESC L", cFc);
            const fcX = 0.5 * (p.splitModules ? p.splitC2 + p.splitC3 : 272 + 452);
            refBox(context, id + "fc", vector(fcX, 0, midZ(p, fcX, 0)), vector(36, 36, 14), "REF FC stack 30.5", cFc);
        }

        // 13. CG / NP markers
        if (p.markers)
        {
            fCylinder(context, id + "cg", {
                        "bottomCenter" : vector(p.cgX, 0, -60) * millimeter,
                        "topCenter" : vector(p.cgX, 0, 70) * millimeter,
                        "radius" : 1.5 * millimeter });
            nameBody(context, qCreatedBy(id + "cg", EntityType.BODY), "MARK CG " ~ p.cgX ~ " mm", color(0.1, 0.8, 0.2));
            fCylinder(context, id + "np", {
                        "bottomCenter" : vector(p.npX, 0, -60) * millimeter,
                        "topCenter" : vector(p.npX, 0, 70) * millimeter,
                        "radius" : 1.5 * millimeter });
            nameBody(context, qCreatedBy(id + "np", EntityType.BODY), "MARK NP " ~ p.npX ~ " mm", color(0.9, 0.1, 0.1));
        }

        // 14. Explode
        if (e > 0)
        {
            for (var i = 0; i < size(parts); i += 1)
            {
                if (norm(parts[i][3]) > 1e-6)
                    opTransform(context, id + ("explode" ~ i), {
                                "bodies" : parts[i][0],
                                "transform" : transform(parts[i][3] * millimeter) });
            }
        }

        // report planform figures in the feature dialog
        const pf = planformStats(p);
        reportFeatureInfo(context, id, "Wing area " ~ round(pf.area / 100) ~ " cm2 (planform from virtual apex), MAC " ~
                round(pf.mac) ~ " mm, span over sharklets " ~ round(2 * sharkletOuterY(p)) ~ " mm");
    });

// ------------------------------------------------------------- parameters
function readParams(d is map) returns map
{
    var p = {
        "noseCut" : d.noseCut / millimeter, "rootTE" : d.rootTE / millimeter, "noseExp" : d.noseExp,
        "blendY" : d.blendY / millimeter, "jointY" : d.jointY / millimeter, "jointLE" : d.jointLE / millimeter,
        "semi" : d.semi / millimeter, "tipLE" : d.tipLE / millimeter, "tipChord" : d.tipChord / millimeter,
        "tcRoot" : d.tcRoot / 100, "mRoot" : d.camberRoot / 100, "rRoot" : d.reflexRoot / 100,
        "tcTip" : d.tcTip / 100, "mTip" : d.camberTip / 100, "rTip" : d.reflexTip / 100,
        "washout" : d.washout / degree, "teThk" : d.teThk / millimeter,
        "sharklets" : d.sharklets,
        "podY" : d.podY / millimeter, "podStart" : d.podStart / millimeter, "podEnd" : d.podEnd / millimeter,
        "podDia" : d.podDia / millimeter, "podZ" : d.podZ / millimeter,
        "lensDia" : d.lensDia / millimeter, "lensDepth" : d.lensDepth / millimeter,
        "splitModules" : d.splitModules, "hatch" : d.hatch, "elevons" : d.elevons,
        "spars" : d.spars, "hardware" : d.hardware, "markers" : d.markers
    };
    if (d.sharklets)
    {
        p.bendR = d.bendR / millimeter; p.cant = d.cant / degree; p.bladeLen = d.bladeLen / millimeter;
        p.swLE0 = d.swLE0 / degree; p.swLE1 = d.swLE1 / degree; p.swTE = d.swTE / degree;
    }
    if (d.splitModules)
    {
        p.splitC1 = d.splitC1 / millimeter; p.splitC2 = d.splitC2 / millimeter;
        p.splitC3 = d.splitC3 / millimeter; p.splitOuter = d.splitOuter / millimeter;
        p.explode = d.explode / millimeter;
    }
    if (d.hatch)
    {
        p.hatchStart = d.hatchStart / millimeter; p.hatchEnd = d.hatchEnd / millimeter;
        p.hatchW = d.hatchW / millimeter; p.hatchZ = d.hatchZ / millimeter;
    }
    else
        p.hatchZ = 1000; // no hatch: probe points can sit on the camber line
    if (d.elevons)
    {
        p.elevY0 = d.elevY0 / millimeter; p.elevY1 = d.elevY1 / millimeter;
        p.hingeIn = d.hingeIn / millimeter; p.hingeOut = d.hingeOut / millimeter; p.hingeGap = d.hingeGap / millimeter;
    }
    if (d.spars)
    {
        p.mainX = d.mainX / millimeter; p.mainSweep = d.mainSweep / degree; p.mainLen = d.mainLen / millimeter;
        p.rearX = d.rearX / millimeter; p.rearEndY = d.rearEndY / millimeter; p.rearLen = d.rearLen / millimeter;
        p.sharkTube = d.sharkTube / millimeter; p.clearance = d.clearance / millimeter;
    }
    if (d.hardware)
        p.battX = d.battX / millimeter;
    if (d.markers)
    {
        p.cgX = d.cgX / millimeter; p.npX = d.npX / millimeter;
    }
    return p;
}

function checkParams(p is map)
{
    if (p.blendY >= p.jointY)
        throw regenError("Airfoil blend start must be inboard of the panel joint.");
    if (p.jointY >= p.semi)
        throw regenError("Panel joint must be inboard of the wing tip.");
    if (p.jointLE + p.noseCut <= 0 || p.tipLE < p.jointLE)
        throw regenError("Leading edge must sweep aft from the nose to the tip.");
    if (p.podEnd <= p.podStart + 20)
        throw regenError("Pod end must be well aft of pod start.");
    if (p.podY + 0.5 * p.podDia >= p.jointY && p.splitModules)
        throw regenError("Motor pods must sit inboard of the panel joint.");
    if (p.splitModules && !(p.splitC1 < p.splitC2 && p.splitC2 < p.splitC3 && p.splitC3 < p.rootTE))
        throw regenError("Centre body split stations must increase: C1 < C2 < C3 < root TE.");
    if (p.hatch && p.hatchEnd <= p.hatchStart)
        throw regenError("Hatch end must be aft of hatch start.");
    if (p.hatch && p.splitModules && p.hatchStart <= p.splitC1)
        throw regenError("Hatch must start aft of the C1 / C2 split.");
    if (p.elevons && (p.elevY1 <= p.elevY0 || p.elevY1 + p.hingeGap >= p.semi || p.elevY0 - p.hingeGap <= p.jointY))
        throw regenError("Elevons must lie between the panel joint and the tip.");
    if (p.spars && p.rearEndY - REAR_Y0 >= p.rearLen)
        throw regenError("Rear spar is too short to reach its outboard end y.");
}

// ---------------------------------------------------------------- geometry
function mix(a is number, b is number, t is number) returns number
{
    return a + (b - a) * t;
}

function clamp01(t is number) returns number
{
    return min(1, max(0, t));
}

/** Planform and section parameters at spanwise station y (mm). */
function sectionAt(p is map, y is number) returns map
{
    const ya = abs(y);
    var le;
    if (ya <= p.jointY)
        le = -p.noseCut + (p.jointLE + p.noseCut) * ((ya / p.jointY) ^ p.noseExp);
    else
        le = p.jointLE + (p.tipLE - p.jointLE) * (ya - p.jointY) / (p.semi - p.jointY);
    const teTip = p.tipLE + p.tipChord;
    const te = p.rootTE + (teTip - p.rootTE) * min(ya, p.semi) / p.semi;
    var b = clamp01((ya - p.blendY) / (p.jointY - p.blendY));
    b = b * b * (3 - 2 * b);
    var tw = 0;
    if (ya > p.jointY)
        tw = p.washout * (min(ya, p.semi) - p.jointY) / (p.semi - p.jointY);
    return { "le" : le, "chord" : te - le, "tc" : mix(p.tcRoot, p.tcTip, b),
             "m" : mix(p.mRoot, p.mTip, b), "r" : mix(p.rRoot, p.rTip, b), "twist" : tw };
}

function camberScale(m is number, r is number) returns number
{
    var mx = 0;
    for (var i = 1; i < 200; i += 1)
    {
        const x = i / 200;
        const f = x * (1 - x) * (r - x);
        if (f > mx)
            mx = f;
    }
    return mx > 0 ? m / mx : 0;
}

function camberAt(sec is map, k is number, x is number) returns number
{
    return k * x * (1 - x) * (sec.r - x);
}

function halfThickness(tc is number, x is number) returns number
{
    return 5 * tc * (0.2969 * sqrt(x) - 0.1260 * x - 0.3516 * x * x + 0.2843 * x * x * x - 0.1015 * x * x * x * x);
}

/** Chord-normalised (x, z) -> section plane (u, v) in mm, with twist about c/4 (positive = nose down). */
function toGlobal(sec is map, x is number, z is number) returns array
{
    const c = sec.chord;
    const dx = (x - 0.25) * c;
    const dz = z * c;
    const ct = cos(sec.twist * degree);
    const st = sin(sec.twist * degree);
    return [sec.le + 0.25 * c + dx * ct - dz * st, dx * st + dz * ct];
}

/** Closed airfoil outline: upper TE -> LE -> lower TE (TE closed by a line in the sketch). */
function sectionPoints(p is map, sec is map) returns array
{
    const k = camberScale(sec.m, sec.r);
    const teHalf = max(0, p.teThk / (2 * sec.chord) - 0.0105 * sec.tc);
    var upper = [];
    var lower = [];
    for (var i = 0; i <= N_PTS; i += 1)
    {
        const x = 0.5 * (1 - cos(PI * i / N_PTS * radian));
        const zc = camberAt(sec, k, x);
        const t = halfThickness(sec.tc, x) + teHalf * x;
        upper = append(upper, toGlobal(sec, x, zc + t));
        lower = append(lower, toGlobal(sec, x, zc - t));
    }
    var pts = [];
    for (var i = N_PTS; i >= 0; i -= 1)
        pts = append(pts, upper[i]);
    for (var i = 1; i <= N_PTS; i += 1)
        pts = append(pts, lower[i]);
    return pts;
}

/** Camber-line height (mm) of the wing at (x, y): used for probe points and tube heights. */
function midZ(p is map, x is number, y is number) returns number
{
    const sec = sectionAt(p, min(abs(y), p.semi));
    const xc = clamp01((x - sec.le) / sec.chord);
    return toGlobal(sec, xc, camberAt(sec, camberScale(sec.m, sec.r), xc))[1];
}

function upperZ(p is map, x is number, y is number) returns number
{
    const sec = sectionAt(p, min(abs(y), p.semi));
    const xc = clamp01((x - sec.le) / sec.chord);
    const zc = camberAt(sec, camberScale(sec.m, sec.r), xc) + halfThickness(sec.tc, xc);
    return toGlobal(sec, xc, zc)[1];
}

function drawSection(context is Context, skId is Id, pl is Plane, pts is array)
{
    var sk = newSketchOnPlane(context, skId, { "sketchPlane" : pl });
    var v = [];
    for (var pt in pts)
        v = append(v, vector(pt[0], pt[1]) * millimeter);
    skFitSpline(sk, "outline", { "points" : v });
    skLineSegment(sk, "te", { "start" : v[size(v) - 1], "end" : v[0] });
    skSolve(sk);
}

function loftSections(context is Context, id is Id, sections is array)
{
    // sections: array of [Plane, points]
    var profiles = [];
    var sketches = [];
    for (var i = 0; i < size(sections); i += 1)
    {
        const skId = id + ("sec" ~ i);
        drawSection(context, skId, sections[i][0], sections[i][1]);
        profiles = append(profiles, qSketchRegion(skId));
        sketches = append(sketches, qCreatedBy(skId, EntityType.BODY));
    }
    opLoft(context, id + "loft", { "profileSubqueries" : profiles, "bodyType" : ToolBodyType.SOLID });
    opDeleteBodies(context, id + "cleanup", { "entities" : qUnion(sketches) });
}

function wingStations(p is map) returns array
{
    const b = p.blendY;
    const half = [0, 0.2 * b, 0.5 * b, b, 0.5 * (b + p.jointY), p.jointY, 0.5 * (p.jointY + p.semi), p.semi];
    var ys = [];
    for (var i = size(half) - 1; i > 0; i -= 1)
        ys = append(ys, -half[i]);
    for (var i = 0; i < size(half); i += 1)
        ys = append(ys, half[i]);
    return ys;
}

function buildWing(context is Context, id is Id, p is map)
{
    var sections = [];
    for (var y in wingStations(p))
    {
        // normal -Y, x-axis +X  =>  sketch v-axis is +Z
        const pl = plane(vector(0, y, 0) * millimeter, vector(0, -1, 0), vector(1, 0, 0));
        sections = append(sections, [pl, sectionPoints(p, sectionAt(p, y))]);
    }
    loftSections(context, id, sections);
}

function buildPod(context is Context, id is Id, p is map, side is number)
{
    const R = 0.5 * p.podDia;
    const L = p.podEnd - p.podStart;
    const stations = [[0, 0.18], [0.25, 0.6], [0.5, 0.92], [0.7, 1.0], [1.0, 1.0]];
    var profiles = [];
    var sketches = [];
    for (var i = 0; i < size(stations); i += 1)
    {
        const skId = id + ("c" ~ i);
        const x = p.podStart + stations[i][0] * L;
        var sk = newSketchOnPlane(context, skId, {
                "sketchPlane" : plane(vector(x, side * p.podY, p.podZ) * millimeter, vector(1, 0, 0), vector(0, 1, 0)) });
        skCircle(sk, "c", { "center" : vector(0, 0) * millimeter, "radius" : stations[i][1] * R * millimeter });
        skSolve(sk);
        profiles = append(profiles, qSketchRegion(skId));
        sketches = append(sketches, qCreatedBy(skId, EntityType.BODY));
    }
    opLoft(context, id + "loft", { "profileSubqueries" : profiles, "bodyType" : ToolBodyType.SOLID });
    opDeleteBodies(context, id + "cleanup", { "entities" : qUnion(sketches) });
}

// --------------------------------------------------------------- sharklets
/** Section frame on the bend at angle th (deg). origin/normal/vdir are unitless (mm) vectors. */
function bendFrame(p is map, th is number, side is number) returns map
{
    const c = cos(th * degree);
    const s = sin(th * degree);
    return { "origin" : vector(0, side * (p.semi + p.bendR * s), p.bendR * (1 - c)),
             "normal" : vector(0, -c, -side * s),
             "vdir" : vector(0, -side * s, c) };
}

/** Section frame on the straight blade, s mm along it from the end of the bend. */
function bladeFrame(p is map, s is number, side is number) returns map
{
    var f = bendFrame(p, p.cant, side);
    f.origin = f.origin + s * vector(0, side * cos(p.cant * degree), sin(p.cant * degree));
    return f;
}

/** Tip airfoil carried up the blade: LE sweep grows swLE0 -> swLE1, TE sweeps at swTE, chord rounds off elliptically. */
function bladeSection(p is map, s is number) returns map
{
    var sec = sectionAt(p, p.semi);
    if (s <= 0)
        return sec;
    const L = p.bladeLen;
    var le = p.tipLE;
    const steps = 40;
    for (var i = 0; i < steps; i += 1)
    {
        const u = (i + 0.5) / steps * s;
        le += tan((p.swLE0 + (p.swLE1 - p.swLE0) * u / L) * degree) * s / steps;
    }
    const te = p.tipLE + p.tipChord + s * tan(p.swTE * degree);
    const raw = te - le;
    if (raw <= 2)
        throw regenError("Sharklet leading and trailing edges cross: shorten the blade or reduce the LE sweep.");
    const f = s / L;
    const chord = max(raw * sqrt(max(0, 1 - f * f)), 4);
    sec.le = te - chord;
    sec.chord = chord;
    return sec;
}

function framePoint(f is map, uv is array) returns Vector
{
    return f.origin + vector(uv[0], 0, 0) + uv[1] * f.vdir;
}

/** World point (mm) on the blade camber line at chord fraction frac. */
function bladePt(p is map, s is number, side is number, frac is number) returns Vector
{
    const sec = bladeSection(p, s);
    const uv = toGlobal(sec, frac, camberAt(sec, camberScale(sec.m, sec.r), frac));
    return framePoint(bladeFrame(p, s, side), uv);
}

function sharkRootPt(p is map, side is number) returns Vector
{
    const sec = sectionAt(p, p.semi);
    const uv = toGlobal(sec, 0.4, camberAt(sec, camberScale(sec.m, sec.r), 0.4));
    return framePoint(bendFrame(p, 0.5 * p.cant, side), uv);
}

function sharkletOuterY(p is map) returns number
{
    if (!p.sharklets)
        return p.semi;
    return p.semi + p.bendR * sin(p.cant * degree) + p.bladeLen * cos(p.cant * degree);
}

function buildSharklet(context is Context, id is Id, p is map, side is number)
{
    const tip = sectionAt(p, p.semi);
    const tipPts = sectionPoints(p, tip);

    // hollow-printed root: the bend, constant section
    var bend = [];
    const nb = 4;
    for (var j = 0; j <= nb; j += 1)
    {
        const f = bendFrame(p, p.cant * j / nb, side);
        bend = append(bend, [plane(f.origin * millimeter, f.normal, vector(1, 0, 0)), tipPts]);
    }
    loftSections(context, id + "root", bend);

    // solid blade
    var blade = [];
    for (var frac in [0, 0.25, 0.5, 0.7, 0.85, 0.95, 0.99])
    {
        const s = frac * p.bladeLen;
        const f = bladeFrame(p, s, side);
        blade = append(blade, [plane(f.origin * millimeter, f.normal, vector(1, 0, 0)), sectionPoints(p, bladeSection(p, s))]);
    }
    loftSections(context, id + "blade", blade);
}

// ------------------------------------------------------------------- spars
function sparDefs(p is map) returns array
{
    var defs = [];
    for (var side in [1, -1])
    {
        const s = side > 0 ? "R" : "L";

        // 6 mm main spar, swept, C3 -> outer panel
        const ax = p.mainX;
        const ay = side * MAIN_Y0;
        const bx = ax + p.mainLen * sin(p.mainSweep * degree);
        const by = side * (MAIN_Y0 + p.mainLen * cos(p.mainSweep * degree));
        defs = append(defs, { "name" : "Main spar " ~ s ~ " (6 mm carbon x " ~ p.mainLen ~ ")",
                    "a" : vector(ax, ay, midZ(p, ax, ay)), "b" : vector(bx, by, midZ(p, bx, by)), "r" : 3 });

        // 3 mm rear spar, centre body -> socket in the sharklet root
        const dy = p.rearEndY - REAR_Y0;
        const dx = sqrt(p.rearLen * p.rearLen - dy * dy);
        const rax = p.rearX;
        const ray = side * REAR_Y0;
        // without sharklets there is no socket: stop the tube 5 mm inside the tip
        const endY = p.sharklets ? p.rearEndY : min(p.rearEndY, p.semi - 5);
        const t = (endY - REAR_Y0) / dy;
        const rbx = p.rearX + dx * t;
        var rbz = midZ(p, rbx, min(endY, p.semi));
        var rby = side * endY;
        if (p.sharklets && p.rearEndY > p.semi)
        {
            // follow the bend so the socket end stays on the camber line
            const th = asin(min(1, (p.rearEndY - p.semi) / p.bendR));
            rbz = p.bendR * (1 - cos(th)) + rbz * cos(th);
        }
        defs = append(defs, { "name" : "Rear spar " ~ s ~ " (3 mm carbon x " ~ round(p.rearLen * t) ~ ")",
                    "a" : vector(rax, ray, midZ(p, rax, ray)), "b" : vector(rbx, rby, rbz), "r" : 1.5 });

        // 3 mm sharklet tube across the root / blade joint
        if (p.sharklets)
        {
            const A = bladePt(p, -10, side, SHARK_TUBE_FRAC);
            const B = bladePt(p, 0.5 * p.bladeLen, side, SHARK_TUBE_FRAC);
            const d = normalize(B - A);
            defs = append(defs, { "name" : "Sharklet tube " ~ s ~ " (3 mm carbon x " ~ p.sharkTube ~ ")",
                        "a" : A, "b" : A + p.sharkTube * d, "r" : 1.5 });
        }
    }
    return defs;
}

// --------------------------------------------------------- probes & helpers
function bodyAt(context is Context, id is Id, pt is Vector) returns Query
{
    return qContainsPoint(qBodyType(qCreatedBy(id, EntityType.BODY), BodyType.SOLID), pt * millimeter);
}

/** Point on the centreline inside the centre body, below the hatch cut. */
function centrePt(p is map, x is number) returns Vector
{
    return vector(x, 0, min(midZ(p, x, 0), p.hatchZ - 3));
}

function hatchPt(p is map, x is number) returns Vector
{
    return vector(x, 0, 0.5 * (p.hatchZ + upperZ(p, x, 0)));
}

function outerFrontPt(p is map, side is number) returns Vector
{
    const y = 0.5 * (p.jointY + p.semi);
    const x = 0.5 * (sectionAt(p, y).le + p.splitOuter);
    return vector(x, side * y, midZ(p, x, y));
}

function outerRearPt(p is map, side is number) returns Vector
{
    const y = p.elevons ? 0.5 * (p.jointY + p.elevY0 - p.hingeGap) : 0.5 * (p.jointY + p.semi);
    const sec = sectionAt(p, y);
    const x = 0.5 * (p.splitOuter + sec.le + sec.chord);
    return vector(x, side * y, midZ(p, x, y));
}

function elevonPt(p is map, side is number) returns Vector
{
    const y = 0.5 * (p.elevY0 + p.elevY1);
    const sec = sectionAt(p, y);
    const x = sec.le + sec.chord - 10;
    return vector(x, side * y, midZ(p, x, y));
}

/** Copy `body`, keep (copy AND keepTool) as a new part, and subtract cutTool from the original. */
function carveOut(context is Context, id is Id, body is Query, keepTool is Query, cutTool is Query)
{
    opPattern(context, id + "copy", {
                "entities" : body, "transforms" : [identityTransform()], "instanceNames" : ["copy"] });
    opBoolean(context, id + "keep", {
                "tools" : qUnion([qCreatedBy(id + "copy", EntityType.BODY), keepTool]),
                "operationType" : BooleanOperationType.INTERSECTION });
    opBoolean(context, id + "cut", {
                "targets" : body, "tools" : cutTool,
                "operationType" : BooleanOperationType.SUBTRACTION });
}

/** Vertical prism (z -500 .. 500) over a closed XY polygon given in mm. */
function prismXY(context is Context, id is Id, pts is array)
{
    const skId = id + "sk";
    var sk = newSketchOnPlane(context, skId, {
            "sketchPlane" : plane(vector(0, 0, -500) * millimeter, vector(0, 0, 1), vector(1, 0, 0)) });
    for (var i = 0; i < size(pts); i += 1)
    {
        const a = pts[i];
        const b = pts[(i + 1) % size(pts)];
        skLineSegment(sk, "l" ~ i, { "start" : vector(a[0], a[1]) * millimeter, "end" : vector(b[0], b[1]) * millimeter });
    }
    skSolve(sk);
    opExtrude(context, id + "ext", {
                "entities" : qSketchRegion(skId),
                "direction" : vector(0, 0, 1),
                "endBound" : BoundingType.BLIND,
                "endDepth" : 1000 * millimeter });
    opDeleteBodies(context, id + "cleanup", { "entities" : qCreatedBy(skId, EntityType.BODY) });
}

function splitPlane(context is Context, id is Id, targets is Query, origin is Vector, normal is Vector)
{
    opPlane(context, id + "plane", {
                "plane" : plane(origin * millimeter, normal),
                "width" : 4000 * millimeter, "height" : 4000 * millimeter });
    opSplitPart(context, id + "split", {
                "targets" : targets,
                "tool" : qCreatedBy(id + "plane", EntityType.FACE),
                "keepTools" : true });
    opDeleteBodies(context, id + "cleanup", { "entities" : qCreatedBy(id + "plane", EntityType.BODY) });
}

function nameBody(context is Context, q is Query, name is string, col is Color)
{
    if (isQueryEmpty(context, q))
        return;
    setProperty(context, { "entities" : q, "propertyType" : PropertyType.NAME, "value" : name });
    setProperty(context, { "entities" : q, "propertyType" : PropertyType.APPEARANCE, "value" : col });
}

function refBox(context is Context, id is Id, centre is Vector, dims is Vector, name is string, col is Color)
{
    fCuboid(context, id, {
                "corner1" : (centre - 0.5 * dims) * millimeter,
                "corner2" : (centre + 0.5 * dims) * millimeter });
    nameBody(context, qCreatedBy(id, EntityType.BODY), name, col);
}

function planformStats(p is map) returns map
{
    var a = 0;
    var m = 0;
    const n = 400;
    for (var i = 0; i < n; i += 1)
    {
        const c = sectionAt(p, (i + 0.5) / n * p.semi).chord;
        a += c * p.semi / n;
        m += c * c * p.semi / n;
    }
    return { "area" : 2 * a, "mac" : m / a };
}
