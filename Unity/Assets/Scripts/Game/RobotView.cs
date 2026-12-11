using System.Collections.Generic;
using Marte.Simulation;
using UnityEngine;

namespace Marte.Game
{
    // The single robot (robot_multi, model Veiculos/robo, D39/D40) looks busy (Caio 11/12/2026): drives a short shuttle in
    // front of where it was placed, stops to work (waist turns, arms lower and come back, head looks around, the right
    // hand switches tool now and then), turns around in place (tank turn) and comes back. The tracks roll their tread
    // texture (UV0 scroll in Kit.shader) by the real distance, opposite sides opposite ways on the turn.
    // ponytail: presentation only, the simulation still sees the robot standing at its spot. When the robot gets real
    // jobs (completing blueprints, cleaning panels, D29) the movement goes to the simulation and this just follows it.
    // Parts by name (ferramentas/blender/robos.py): Track_L/R, Waist → Head, Arm_L/R → Fore_L/R → Hand_L/R,
    // Hand_R → Tool_Gripper / Tool_Welder / Tool_Brush (only the active one shown, as StructureViews starts it).
    public class RobotView : MonoBehaviour
    {
        // ---------------------------------------------------------------- tuning
        const float Leg = 3f;              // m of shuttle (in robot scale 1)
        const float Speed = 0.6f;          // m/s
        const float TurnSpeed = 90f;       // deg/s
        const float WorkTime = 4f;         // s stopped working at each end
        const float TrackUvSign = 1f;      // flip (−1) if the tread texture runs against the motion
        const float WaistDeg = 25f;        // waist swing while working
        const float WaistHz = 0.35f;
        const float ShoulderDeg = -25f;    // upper arms swing forward while working (sign: flip if they go backwards)
        const float ForeDeg = 40f;         // forearms tip down to the work (sign: flip if they go up)
        const float ForePumpDeg = 10f;     // right forearm works up and down on top of that
        const float ForePumpHz = 1.2f;
        const float HeadYawDeg = 30f, HeadYawHz = 0.25f;   // head looks left and right
        const float HeadTiltDeg = 12f;     // and down at the work (sign: flip if it looks up)
        const int ToolEveryWorks = 2;      // the right hand switches tool every N work stops
        static readonly string[] Tools = { "Tool_Gripper", "Tool_Welder", "Tool_Brush" };

        class Joint { public Transform T; public Quaternion Rest; public Vector3 Axis, Axis2; }
        class Track { public Renderer R; public int Index; public float Side; }   // Side: -1 left, +1 right

        static MaterialPropertyBlock block;
        static readonly int ScrollId = Shader.PropertyToID("_UVScroll");

        readonly List<Track> tracks = new List<Track>();
        readonly List<GameObject> tools = new List<GameObject>();
        Joint waist, head, armL, armR, foreL, foreR;
        Vector3 forward;
        float halfTrack, phaseTime, scrollL, scrollR;
        int phase;          // 0 drive out, 1 work, 2 turn, 3 drive back, 4 work, 5 turn
        int works, tool;
        float travelled, turned;
        // Battery (D34): when the simulation sends the robot to a charging post, the view follows the simulated position.
        SimulationHost host;
        StructureView view;
        bool following;

        void Start()
        {
            host = FindFirstObjectByType<SimulationHost>();
            view = GetComponent<StructureView>();
            var parts = new Dictionary<string, Transform>();
            foreach (var t in GetComponentsInChildren<Transform>(true)) if (!parts.ContainsKey(t.name)) parts[t.name] = t;

            // Forward = from the waist to the load point between the grippers (in front of the body), flattened.
            forward = parts.TryGetValue("Carry_Point", out var carry) && parts.TryGetValue("Waist", out var w)
                ? Vector3.ProjectOnPlane(carry.position - w.position, Vector3.up).normalized : Vector3.zero;
            if (forward == Vector3.zero) forward = Vector3.ProjectOnPlane(transform.forward, Vector3.up).normalized;
            Vector3 right = Vector3.Cross(Vector3.up, forward);

            foreach (string name in new[] { "Track_L", "Track_R" })
            {
                if (!parts.TryGetValue(name, out var t)) continue;
                float side = Vector3.Dot(t.position - transform.position, right);
                halfTrack = Mathf.Max(halfTrack, Mathf.Abs(side));
                foreach (var r in t.GetComponentsInChildren<Renderer>())
                {
                    var mats = r.sharedMaterials;
                    for (int i = 0; i < mats.Length; i++)   // only the belt (M_Tyre): wheels and side covers stay put
                        if (mats[i] != null && mats[i].name.StartsWith("M_Tyre"))
                            tracks.Add(new Track { R = r, Index = i, Side = Mathf.Sign(side) });
                }
            }

            waist = MakeJoint(parts, "Waist", Vector3.up, Vector3.zero);
            head = MakeJoint(parts, "Head", Vector3.up, right);
            armL = MakeJoint(parts, "Arm_L", right, Vector3.zero);
            armR = MakeJoint(parts, "Arm_R", right, Vector3.zero);
            foreL = MakeJoint(parts, "Fore_L", right, Vector3.zero);
            foreR = MakeJoint(parts, "Fore_R", right, Vector3.zero);
            foreach (string name in Tools) if (parts.TryGetValue(name, out var t)) tools.Add(t.gameObject);
            ShowTool();
        }

        // Axes are measured in world at start (rest pose) and kept in the parent's space, so a turned waist carries them.
        static Joint MakeJoint(Dictionary<string, Transform> parts, string name, Vector3 worldAxis, Vector3 worldAxis2)
        {
            if (!parts.TryGetValue(name, out var t)) return null;
            Vector3 Local(Vector3 a) => t.parent != null ? t.parent.InverseTransformDirection(a).normalized : a;
            return new Joint { T = t, Rest = t.localRotation, Axis = Local(worldAxis), Axis2 = worldAxis2 == Vector3.zero ? Vector3.zero : Local(worldAxis2) };
        }

        static void Pose(Joint j, float degrees, float degrees2 = 0f)
        {
            if (j == null) return;
            var q = Quaternion.AngleAxis(degrees, j.Axis);
            if (j.Axis2 != Vector3.zero) q *= Quaternion.AngleAxis(degrees2, j.Axis2);
            j.T.localRotation = q * j.Rest;
        }

        void Update()
        {
            float dt = Time.deltaTime, scale = transform.lossyScale.x;
            var st = host != null && view != null ? host.World.GetStructure(view.Id) : null;
            if (st != null && (st.Robot != RobotMode.Work || st.Charge <= 0))
            {
                FollowSimulation(st, dt);
                return;
            }
            if (following && st != null)   // back home: restart the shuttle from the simulated spot
            {
                transform.localPosition = new Vector3(st.X / 1000f, transform.localPosition.y, st.Z / 1000f);
                following = false;
                phase = 0; phaseTime = travelled = turned = 0f;
            }
            phaseTime += dt;
            bool working = phase == 1 || phase == 4;

            if (phase == 0 || phase == 3)
            {
                float step = Mathf.Min(Speed * dt, Leg * scale - travelled);
                transform.position += forward * step;
                travelled += step;
                Roll(step, step);
                if (travelled >= Leg * scale - 1e-4f) Next();
            }
            else if (phase == 2 || phase == 5)
            {
                float deg = Mathf.Min(TurnSpeed * dt, 180f - turned);
                transform.Rotate(Vector3.up, deg, Space.World);
                forward = Quaternion.AngleAxis(deg, Vector3.up) * forward;
                turned += deg;
                float arc = deg * Mathf.Deg2Rad * halfTrack;   // turning right: left track forward, right track back
                Roll(arc, -arc);
                if (turned >= 180f - 1e-3f) Next();
            }
            else if (phaseTime >= WorkTime) Next();

            // Work: everything eases in and out with w (0 → 1 → 0 over the stop), rest pose while driving.
            float w = working ? Mathf.Sin(phaseTime / WorkTime * Mathf.PI) : 0f;
            Pose(waist, w * WaistDeg * Mathf.Sin(phaseTime * WaistHz * 2f * Mathf.PI));
            Pose(head, w * HeadYawDeg * Mathf.Sin(phaseTime * HeadYawHz * 2f * Mathf.PI), w * HeadTiltDeg);
            Pose(armL, w * ShoulderDeg);
            Pose(armR, w * ShoulderDeg);
            Pose(foreL, w * ForeDeg);
            Pose(foreR, w * (ForeDeg + ForePumpDeg * Mathf.Sin(phaseTime * ForePumpHz * 2f * Mathf.PI)));
        }

        // Drives towards the simulated position (to the post, charging, back home); stands still with an empty battery.
        void FollowSimulation(Structure st, float dt)
        {
            following = true;
            Pose(waist, 0f); Pose(head, 0f); Pose(armL, 0f); Pose(armR, 0f); Pose(foreL, 0f); Pose(foreR, 0f);
            Vector3 p = transform.localPosition, target = new Vector3(st.X / 1000f, p.y, st.Z / 1000f);
            Vector3 d = target - p;
            if (d.sqrMagnitude < 1e-6f) return;
            Vector3 dirWorld = transform.parent != null ? transform.parent.TransformDirection(d.normalized) : d.normalized;
            dirWorld = Vector3.ProjectOnPlane(dirWorld, Vector3.up).normalized;
            float ang = Vector3.SignedAngle(forward, dirWorld, Vector3.up);
            float turn = Mathf.Clamp(ang, -TurnSpeed * dt, TurnSpeed * dt);
            transform.Rotate(Vector3.up, turn, Space.World);
            forward = Quaternion.AngleAxis(turn, Vector3.up) * forward;
            float arc = turn * Mathf.Deg2Rad * halfTrack;
            Roll(arc, -arc);
            if (Mathf.Abs(ang) > 30f) return;   // turn in place first
            float step = Mathf.Min(d.magnitude, Mathf.Max(Speed, d.magnitude * 2f) * dt);   // catches up if behind
            transform.localPosition = p + d.normalized * step;
            Roll(step, step);
        }

        // Rolls the tread of the left and the right track by a distance (m in the world, negative = backwards).
        // UV0 is a box mapping of 1 UV = 1 m of model, so the scroll is the distance in model metres.
        void Roll(float left, float right)
        {
            if (tracks.Count == 0) return;
            float scale = Mathf.Max(1e-4f, transform.lossyScale.x);
            scrollL = Mathf.Repeat(scrollL + TrackUvSign * left / scale, 1000f);
            scrollR = Mathf.Repeat(scrollR + TrackUvSign * right / scale, 1000f);
            if (block == null) block = new MaterialPropertyBlock();
            foreach (var t in tracks)
            {
                t.R.GetPropertyBlock(block, t.Index);
                block.SetVector(ScrollId, new Vector4(0f, t.Side < 0 ? scrollL : scrollR, 0f, 0f));
                t.R.SetPropertyBlock(block, t.Index);
            }
        }

        void Next()
        {
            phase = (phase + 1) % 6;
            phaseTime = travelled = turned = 0f;
            if ((phase == 1 || phase == 4) && ++works % ToolEveryWorks == 0 && tools.Count > 0)
            {
                tool = (tool + 1) % tools.Count;
                ShowTool();
            }
        }

        void ShowTool()
        {
            for (int i = 0; i < tools.Count; i++) tools[i].SetActive(i == tool);
        }
    }
}
