using System.Collections.Generic;
using UnityEngine;

namespace Marte.Game
{
    using Marte.Simulation;

    // Light working animations of the factory machines (D38 list, approved 11/12/2026): only whole parts turning or
    // sliding, emission pulsing and a few point particles. A machine animates only while it works (State Working or
    // LowPower), at the pace of the power it gets (Structure.Power ‰); stopped = everything frozen, which shows the
    // bottleneck. Off beyond MaxDistance or when not visible (checked every CullInterval s). Added by StructureViews.
    // Parts come from the models (ferramentas/blender/fabrica.py), found by name:
    //   Extrator (minerador)      DrillHead spins and "punches" down each cycle, dust at the hole
    //   Forno (forno_reducao)     Glow (molten-metal window) pulses orange, Smoke_Point puffs now and then
    //   Montadora (montadora)     RobotArm_1/2 → _Upper → _Fore pick, turn and place in a loop, spark on placing
    //   MOXIE (moxie)             Fan spins behind the grille, Glow (cyan band) breathes
    //   Reator de metano          Coil glows, Gauge_Needle wavers, Valve lifts with a steam puff at Steam_Point
    //   Extrator de umidade       Auger_1..3 spin, WaterLevel rises and falls in the sight glass, steam at Steam_Point
    //   Extrator de umidade (domo, v2)  Glow (heated soil) pulses hot, Drips slide down the glass in a loop, WaterLevel and
    //                             steam as in v1 (both versions buildable to compare, D40)
    //   Depósito (Storage)        the LED (M_Screen) flashes when an item arrives
    // Directions: the model's Blender axes (x, y, z) are (−x, z, −y) in the holder's space (Data/buildings.json).
    public class MachineAnimator : MonoBehaviour
    {
        // ---------------------------------------------------------------- tuning (full power; scaled by Power ‰)
        const float MaxDistance = 60f;           // m from the camera
        const float CullInterval = 0.25f;        // s between distance/visibility/state checks

        const float DrillSpinDeg = 300f;         // °/s (sign = direction: flip if the flights screw the wrong way)
        const float DrillPunchPeriod = 1.6f;     // s per punch
        const float DrillPunchDepth = 0.22f;     // m of model the drill drops
        const float DrillPunchDown = 0.12f;      // fraction of the cycle spent going down (fast), the rest rising
        const float DrillDustBelowPivot = 1.6f;  // m of model from the DrillHead pivot to the hole
        const int DrillDust = 6;

        static readonly Color HotColor = new Color(1f, 0.29f, 0f);
        const float ForgeGlow = 2.2f, ForgeGlowSwing = 1.0f, ForgeGlowHz = 0.6f, ForgeGlowIdle = 0.7f;
        const float SmokeEveryMin = 2.5f, SmokeEveryMax = 6f;   // s between chimney puffs
        const int SmokePuff = 2;

        const float ArmCycle = 4f;               // s per pick → turn → place → back
        const float ArmYawDeg = 35f;             // base turn
        const float ArmUpperDeg = 22f;           // shoulder lean on reaching down (sign: + = towards the conveyor)
        const float ArmForeDeg = 18f;            // elbow bend on reaching down
        const int ArmSpark = 6;

        static readonly Color CyanColor = new Color(0.37f, 0.94f, 1f);
        const float FanSpinDeg = 540f;
        const float BreathPeriod = 3.5f, BreathMin = 1.2f, BreathMax = 4f, BreathIdle = 0.8f;

        static readonly Color CoilColor = new Color(1f, 0.35f, 0.06f);
        const float CoilGlow = 1.6f, CoilGlowSwing = 0.35f, CoilGlowHz = 0.4f;
        const float NeedleMidDeg = 40f, NeedleSwingDeg = 12f, NeedleHz = 0.5f, NeedleJitterDeg = 4f;
        const float SteamEveryMin = 4f, SteamEveryMax = 8f;
        const float ValveLift = 0.05f, ValveOpenSeconds = 0.7f;
        const int SteamPuff = 5;

        const float AugerSpinDeg = 220f;
        const float WaterPeriod = 9f, WaterMin = 0.3f, WaterMax = 0.9f;
        const float MoistSteamEveryMin = 3f, MoistSteamEveryMax = 6f;
        const int MoistSteam = 3;
        const float SoilGlow = 1.4f, SoilGlowSwing = 0.5f, SoilGlowHz = 0.25f;   // dome: heated soil under the glass
        const float DripPeriod = 6f;             // s for the drops to slide down once (then they start again on top)
        const float DripDrop = 0.07f;            // m of model they slide (small: the glass is curved, they slide straight)

        const float StorageFlashSeconds = 0.45f, StorageFlashBoost = 10f;

        // ---------------------------------------------------------------- setup
        enum Kind { Extractor, Furnace, Assembler, Moxie, Sabatier, Moisture, Storage }
        static readonly Dictionary<string, Kind> ByModel = new Dictionary<string, Kind>
        {
            { "Fabrica/minerador", Kind.Extractor }, { "Fabrica/forno_reducao", Kind.Furnace },
            { "Fabrica/montadora", Kind.Assembler }, { "Fabrica/moxie", Kind.Moxie },
            { "Fabrica/sabatier", Kind.Sabatier }, { "Fabrica/extrator_umidade", Kind.Moisture },
            { "Fabrica/extrator_umidade_domo", Kind.Moisture },
        };

        public static bool Handles(GameData data, string def) =>
            data.CatalogById.TryGetValue(def, out var b) && (ByModel.ContainsKey(b.Model) || b.Machine == MachineKind.Storage);

        // A part turning about a fixed axis of its own (rest pose kept: angles are absolute, no drift).
        sealed class Spin
        {
            public Transform T; public Quaternion Rest; public Vector3 Axis;
            public void Set(float deg) => T.localRotation = Rest * Quaternion.AngleAxis(Mathf.Repeat(deg, 360f), Axis);
        }

        // A part sliding along a fixed direction (offset in m of model).
        sealed class Slide
        {
            public Transform T; public Vector3 Rest, Dir;
            public void Set(float m) => T.localPosition = Rest + Dir * m;
        }

        sealed class Glow { public Renderer R; public int Index; }

        static readonly Dictionary<Material, Material> emissive = new Dictionary<Material, Material>();
        static MaterialPropertyBlock block;
        static readonly int EmissionId = Shader.PropertyToID("_EmissionColor");

        SimulationHost host;
        StructureView view;
        Structure st;
        Kind kind;
        Renderer body;
        float scale = 1f;
        bool active;
        float nextCheck, clock, k;

        // parts
        Spin drill, fan, needle;
        Slide drillPunch, valve, drips;
        readonly List<Spin> augers = new List<Spin>();
        readonly Spin[] armBase = new Spin[2], armUpper = new Spin[2], armFore = new Spin[2];
        readonly Vector3[] armTip = new Vector3[2];   // gripper tip in the forearm's space
        readonly List<Glow> glows = new List<Glow>();
        Transform water, puffPoint;
        int waterAxis = -1;
        Vector3 waterRest;
        Vector3 dustPoint;   // holder space

        // particles (made on first use)
        ParticleSystem puffs, sparks;
        float nextPuff, valveT = -1f, flash;
        int lastCount = -1;
        Color storageColor;

        void Start()
        {
            host = FindFirstObjectByType<SimulationHost>();
            view = GetComponent<StructureView>();
            if (host == null || view == null || !host.Data.CatalogById.TryGetValue(view.Def, out var def)) { enabled = false; return; }
            if (def.Machine == MachineKind.Storage) kind = Kind.Storage;
            else if (!ByModel.TryGetValue(def.Model, out kind)) { enabled = false; return; }
            scale = transform.lossyScale.x;

            var parts = new Dictionary<string, Transform>();
            foreach (var t in GetComponentsInChildren<Transform>(true)) if (!parts.ContainsKey(t.name)) parts[t.name] = t;
            Transform P(string name) => parts.TryGetValue(name, out var found) ? found : null;

            foreach (var r in GetComponentsInChildren<Renderer>())
                if (body == null || r.name == "Body") body = r;

            switch (kind)
            {
                case Kind.Extractor:
                    var d = P("DrillHead");
                    if (d != null)
                    {
                        drill = MakeSpin(d, Dir(0, 0, 1));
                        drillPunch = MakeSlide(d, Dir(0, 0, -1));
                        dustPoint = transform.InverseTransformPoint(d.position - Dir(0, 0, 1) * DrillDustBelowPivot * scale);
                    }
                    break;
                case Kind.Furnace:
                    AddGlow(P("Glow"), -1);
                    puffPoint = P("Smoke_Point");
                    break;
                case Kind.Assembler:
                    for (int i = 0; i < 2; i++)
                    {
                        string arm = "RobotArm_" + (i + 1);
                        var b = P(arm); var u = P(arm + "_Upper"); var f = P(arm + "_Fore");
                        if (b == null || u == null || f == null) continue;
                        // Same geometry as robot_arm() in fabrica.py: reach direction, side (joint) axis, tip offset ×1,4.
                        var rd = new Vector3(i == 0 ? -0.25f : 0.25f, -1f, 0f).normalized;
                        var side = Vector3.Cross(rd, new Vector3(0, 0, 1)).normalized;
                        var reach = (rd * 0.95f + new Vector3(0, 0, -0.35f)).normalized;
                        var tip = 1.4f * (reach * 0.72f + new Vector3(0, 0, -0.30f));
                        armBase[i] = MakeSpin(b, Dir(0, 0, 1));
                        armUpper[i] = MakeSpin(u, Dir(side.x, side.y, side.z));
                        armFore[i] = MakeSpin(f, Dir(side.x, side.y, side.z));
                        armTip[i] = f.InverseTransformPoint(f.position + Dir(tip.x, tip.y, tip.z) * scale);
                    }
                    break;
                case Kind.Moxie:
                    var fanT = P("Fan");
                    if (fanT != null) fan = MakeSpin(fanT, Dir(0, -1, 0));
                    AddGlow(P("Glow"), -1);
                    break;
                case Kind.Sabatier:
                    AddGlow(P("Coil"), -1);
                    var nd = P("Gauge_Needle");
                    if (nd != null) needle = MakeSpin(nd, Dir(0, -1, 0));
                    var v = P("Valve");
                    if (v != null) valve = MakeSlide(v, Dir(0, 0, 1));
                    puffPoint = P("Steam_Point");
                    break;
                case Kind.Moisture:
                    for (int i = 1; i <= 3; i++) { var a = P("Auger_" + i); if (a != null) augers.Add(MakeSpin(a, Dir(0, 0, 1))); }
                    water = P("WaterLevel");
                    if (water != null)
                    {
                        // The local axis that is "up" (pivot at the bottom of the sight glass: scaling it moves the top).
                        Vector3 up = water.InverseTransformDirection(transform.up);
                        waterAxis = Mathf.Abs(up.x) > Mathf.Abs(up.y) ? (Mathf.Abs(up.x) > Mathf.Abs(up.z) ? 0 : 2) : (Mathf.Abs(up.y) > Mathf.Abs(up.z) ? 1 : 2);
                        waterRest = water.localScale;
                    }
                    AddGlow(P("Glow"), -1);   // dome only (v1 has no Glow)
                    var dr = P("Drips");
                    if (dr != null) drips = MakeSlide(dr, Dir(0, 0, -1));
                    puffPoint = P("Steam_Point");
                    break;
                case Kind.Storage:
                    foreach (var r in GetComponentsInChildren<Renderer>())
                    {
                        var mats = r.sharedMaterials;
                        for (int i = 0; i < mats.Length; i++)
                            if (mats[i] != null && mats[i].name.StartsWith("M_Screen"))
                            {
                                storageColor = mats[i].HasProperty(EmissionId) ? mats[i].GetColor(EmissionId) : CyanColor;
                                if (storageColor.maxColorComponent < 0.05f) storageColor = CyanColor;
                                AddGlow(r.transform, i);
                            }
                    }
                    break;
            }
            nextPuff = Time.time + Random.Range(1f, 3f);
            nextCheck = Time.time + Random.Range(0f, CullInterval);   // spread the checks over the frames
        }

        // Blender model direction → world.
        Vector3 Dir(float x, float y, float z) => transform.TransformDirection(new Vector3(-x, z, -y)).normalized;

        static Spin MakeSpin(Transform t, Vector3 worldAxis) =>
            new Spin { T = t, Rest = t.localRotation, Axis = t.InverseTransformDirection(worldAxis).normalized };

        Slide MakeSlide(Transform t, Vector3 worldDir) =>
            new Slide { T = t, Rest = t.localPosition, Dir = t.parent.InverseTransformVector(worldDir * scale) };

        // Emission driven per renderer (MaterialPropertyBlock) on a shared copy of the material with emission on.
        void AddGlow(Transform t, int index)
        {
            if (t == null || !t.TryGetComponent<Renderer>(out var r)) return;
            var mats = r.sharedMaterials;
            for (int i = 0; i < mats.Length; i++)
                if ((index < 0 || i == index) && mats[i] != null) mats[i] = Emissive(mats[i]);
            r.sharedMaterials = mats;
            glows.Add(new Glow { R = r, Index = index });
        }

        static Material Emissive(Material src)
        {
            if (emissive.TryGetValue(src, out var m)) return m;
            m = new Material(src) { name = src.name + "_Anim" };
            m.EnableKeyword("_EMISSION");
            m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
            emissive[src] = m;
            emissive[m] = m;
            return m;
        }

        void SetGlow(Color c)
        {
            if (block == null) block = new MaterialPropertyBlock();
            block.SetColor(EmissionId, c);
            foreach (var g in glows)
                if (g.Index < 0) g.R.SetPropertyBlock(block);
                else g.R.SetPropertyBlock(block, g.Index);
        }

        // ---------------------------------------------------------------- per frame
        void Update()
        {
            if (Time.time >= nextCheck) Check();
            if (!active) return;
            float dt = Time.deltaTime;

            if (kind == Kind.Storage) { UpdateStorage(dt); return; }
            if (k <= 0f) return;   // stopped: frozen where it was
            float prev = clock;
            clock += dt * k;       // the machine's own time runs at the power fraction

            switch (kind)
            {
                case Kind.Extractor:
                    if (drill == null) break;
                    drill.Set(clock * DrillSpinDeg);
                    float p = Mathf.Repeat(clock / DrillPunchPeriod, 1f), p0 = Mathf.Repeat(prev / DrillPunchPeriod, 1f);
                    drillPunch.Set(-DrillPunchDepth * (p < DrillPunchDown ? Smooth(p / DrillPunchDown) : 1f - Smooth((p - DrillPunchDown) / (1f - DrillPunchDown))));
                    if (p0 < DrillPunchDown && p >= DrillPunchDown || p < p0 && p >= DrillPunchDown)
                        Puff(transform.TransformPoint(dustPoint), DrillDust, PuffKind.Dust);
                    break;

                case Kind.Furnace:
                    SetGlow(HotColor * (ForgeGlow + ForgeGlowSwing * (0.7f * Mathf.Sin(clock * ForgeGlowHz * 2f * Mathf.PI) + 0.3f * (Mathf.PerlinNoise(clock * 2f, 0.3f) * 2f - 1f))));
                    if (Time.time >= nextPuff && puffPoint != null)
                    {
                        Puff(puffPoint.position, SmokePuff, PuffKind.Smoke);
                        nextPuff = Time.time + Random.Range(SmokeEveryMin, SmokeEveryMax) / k;
                    }
                    break;

                case Kind.Assembler:
                    for (int i = 0; i < 2; i++)
                    {
                        if (armBase[i] == null) continue;
                        float off = i * 0.5f;   // the two arms alternate
                        float u = Mathf.Repeat(clock / ArmCycle + off, 1f), u0 = Mathf.Repeat(prev / ArmCycle + off, 1f);
                        float yaw = Window(u, 0.45f, 0.65f) - Window(u, 0.9f, 1f);
                        float reach = Bump(u, 0f, 0.2f, 0.3f, 0.45f) + Bump(u, 0.65f, 0.75f, 0.8f, 0.9f);
                        armBase[i].Set((i == 0 ? ArmYawDeg : -ArmYawDeg) * yaw);
                        armUpper[i].Set(ArmUpperDeg * reach);
                        armFore[i].Set(ArmForeDeg * reach);
                        if (u0 < 0.76f && u >= 0.76f) Puff(armFore[i].T.TransformPoint(armTip[i]), ArmSpark, PuffKind.Spark);
                    }
                    break;

                case Kind.Moxie:
                    fan?.Set(clock * FanSpinDeg);
                    float b = 0.5f + 0.5f * Mathf.Sin(clock * 2f * Mathf.PI / BreathPeriod);
                    SetGlow(CyanColor * Mathf.Lerp(BreathMin, BreathMax, b * b));
                    break;

                case Kind.Sabatier:
                    SetGlow(CoilColor * (CoilGlow + CoilGlowSwing * Mathf.Sin(clock * CoilGlowHz * 2f * Mathf.PI)));
                    needle?.Set(NeedleMidDeg + NeedleSwingDeg * Mathf.Sin(clock * NeedleHz * 2f * Mathf.PI)
                                + NeedleJitterDeg * (Mathf.PerlinNoise(clock * 3f, 0.7f) * 2f - 1f));
                    if (Time.time >= nextPuff && puffPoint != null)
                    {
                        Puff(puffPoint.position, SteamPuff, PuffKind.Steam);
                        valveT = 0f;
                        nextPuff = Time.time + Random.Range(SteamEveryMin, SteamEveryMax) / k;
                    }
                    if (valveT >= 0f && valve != null)
                    {
                        valveT += dt;
                        valve.Set(ValveLift * Mathf.Sin(Mathf.Clamp01(valveT / ValveOpenSeconds) * Mathf.PI));
                        if (valveT >= ValveOpenSeconds) valveT = -1f;
                    }
                    break;

                case Kind.Moisture:
                    for (int i = 0; i < augers.Count; i++) augers[i].Set(clock * AugerSpinDeg + i * 40f);
                    if (glows.Count > 0) SetGlow(HotColor * (SoilGlow + SoilGlowSwing * Mathf.Sin(clock * SoilGlowHz * 2f * Mathf.PI)));
                    drips?.Set(DripDrop * Mathf.Repeat(clock / DripPeriod, 1f));
                    if (water != null)
                    {
                        var s = waterRest;
                        s[waterAxis] *= Mathf.Lerp(WaterMin, WaterMax, 0.5f + 0.5f * Mathf.Sin(clock * 2f * Mathf.PI / WaterPeriod));
                        water.localScale = s;
                    }
                    if (Time.time >= nextPuff && puffPoint != null)
                    {
                        Puff(puffPoint.position, MoistSteam, PuffKind.Steam);
                        nextPuff = Time.time + Random.Range(MoistSteamEveryMin, MoistSteamEveryMax) / k;
                    }
                    break;
            }
        }

        // Cheap check a few times per second: in range, on screen, and the machine's state/power.
        void Check()
        {
            nextCheck = Time.time + CullInterval;
            var cam = Camera.main;
            bool was = active;
            active = cam != null && body != null && body.isVisible
                     && (cam.transform.position - transform.position).sqrMagnitude < MaxDistance * MaxDistance;
            if (!active) { lastCount = -1; return; }
            st = host.World.GetStructure(view.Id);   // re-fetched here (a load replaces the objects), not per frame
            if (st == null) { active = false; return; }
            float newK = st.State == MachineState.Working || st.State == MachineState.LowPower ? st.Power / 1000f : 0f;
            if (kind != Kind.Storage && newK <= 0f && (k > 0f || !was)) IdleLook();
            k = newK;
        }

        // Emission when the machine stops (the moving parts just freeze).
        void IdleLook()
        {
            switch (kind)
            {
                case Kind.Furnace: SetGlow(HotColor * ForgeGlowIdle); break;
                case Kind.Moxie: SetGlow(CyanColor * BreathIdle); break;
                case Kind.Sabatier: SetGlow(Color.black); break;
            }
        }

        void UpdateStorage(float dt)
        {
            int count = 0;
            foreach (int n in st.In) count += n;
            if (lastCount >= 0 && count > lastCount) flash = 1f;
            lastCount = count;
            if (flash <= 0f) return;
            flash = Mathf.Max(0f, flash - dt / StorageFlashSeconds);
            SetGlow(storageColor * (1f + StorageFlashBoost * flash));
        }

        // ---------------------------------------------------------------- particles
        enum PuffKind { Dust, Smoke, Steam, Spark }

        void Puff(Vector3 world, int count, PuffKind what)
        {
            var ps = what == PuffKind.Spark ? (sparks != null ? sparks : sparks = MakeParticles(what)) : (puffs != null ? puffs : puffs = MakeParticles(what));
            var p = new ParticleSystem.EmitParams { position = world, applyShapeToPosition = true };
            ps.Emit(p, count);
        }

        // One small system per machine (World space, emitted by bursts at the given point; nothing emits on its own).
        ParticleSystem MakeParticles(PuffKind what)
        {
            Color c; float min, max, life, speedMin, speedMax, cone, gravity; int maxN; bool add = false;
            switch (what)
            {
                case PuffKind.Dust: c = new Color(0.62f, 0.4f, 0.27f, 0.55f); min = 0.15f; max = 0.35f; life = 1.3f; speedMin = 0.5f; speedMax = 1.4f; cone = 70f; gravity = 0.15f; maxN = 24; break;
                case PuffKind.Smoke: c = new Color(0.36f, 0.33f, 0.31f, 0.35f); min = 0.5f; max = 0.9f; life = 3.2f; speedMin = 0.6f; speedMax = 1.1f; cone = 12f; gravity = -0.02f; maxN = 10; break;
                case PuffKind.Steam: c = new Color(0.92f, 0.94f, 0.97f, 0.4f); min = 0.25f; max = 0.5f; life = 1.6f; speedMin = 1.2f; speedMax = 2.2f; cone = 15f; gravity = -0.03f; maxN = 16; break;
                default: c = new Color(1f, 0.75f, 0.35f, 1f); min = 0.02f; max = 0.045f; life = 0.35f; speedMin = 1f; speedMax = 2.5f; cone = 60f; gravity = 0.38f; maxN = 12; add = true; break;
            }
            var ps = AirlockView.Soft(transform, Vector3.zero, c, 0f, min, max, life, add);
            ps.gameObject.name = "MachineParticles";
            ps.transform.localRotation = Quaternion.Euler(-90f, 0f, 0f);   // cone (+Z) points up
            var main = ps.main;
            main.maxParticles = maxN;
            main.startSpeed = new ParticleSystem.MinMaxCurve(speedMin, speedMax);
            main.gravityModifier = gravity;
            main.cullingMode = ParticleSystemCullingMode.Automatic;
            var shape = ps.shape;
            shape.shapeType = ParticleSystemShapeType.Cone;
            shape.angle = cone;
            shape.radius = what == PuffKind.Dust ? 0.3f : 0.06f;
            var size = ps.sizeOverLifetime;
            size.enabled = true;
            size.size = new ParticleSystem.MinMaxCurve(1f, AnimationCurve.Linear(0f, what == PuffKind.Spark ? 1f : 0.6f, 1f, what == PuffKind.Spark ? 0.2f : 1.8f));
            var col = ps.colorOverLifetime;
            col.enabled = true;
            var g = new Gradient();
            g.SetKeys(new[] { new GradientColorKey(Color.white, 0f), new GradientColorKey(Color.white, 1f) },
                      new[] { new GradientAlphaKey(what == PuffKind.Spark ? 1f : 0f, 0f), new GradientAlphaKey(1f, 0.15f), new GradientAlphaKey(0f, 1f) });
            col.color = new ParticleSystem.MinMaxGradient(g);
            ps.Play();   // rate 0: plays only to simulate the bursts
            return ps;
        }

        // ---------------------------------------------------------------- curves
        static float Smooth(float t) { t = Mathf.Clamp01(t); return t * t * (3f - 2f * t); }
        static float Window(float u, float a, float b) => Smooth((u - a) / (b - a));
        static float Bump(float u, float a, float b, float c, float d) => Window(u, a, b) - Window(u, c, d);
    }
}
