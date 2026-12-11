using System.Collections.Generic;
using UnityEngine;

namespace Marte.Game
{
    using Marte.Simulation;

    // Presentation of a piece of the power grid (D34, Data/power.json). Added by StructureViews to every piece with
    // a power entry:
    // - StatusLight: green = full power, amber pulsing = partial, red = none (only pieces that consume).
    // - Battery (Charge_1..5): segments light up from the bottom with the stored charge.
    // - Solar tracker (Head + Panel): turns and tilts towards the Sun; parks facing up at night.
    // Directions are measured from the model, not assumed (as in RoverView): the Power empty sits on the side the
    // panel faces, and the panel starts tilted 30° (normal 60° above the horizon) — keep in sync with fabrica.py.
    public class PowerView : MonoBehaviour
    {
        const float TrackerSpeedDeg = 12f;   // the motor turns slowly
        const float StartElevationDeg = 60f;
        const float MinElevationDeg = 15f;
        static readonly Color Green = new Color(0.25f, 1f, 0.45f), Amber = new Color(1f, 0.76f, 0.28f), Red = new Color(0.9f, 0.28f, 0.3f);

        SimulationHost host;
        StructureView view;
        PowerEntryDef entry;
        Material status;
        Material[] instanced;   // r.materials makes copies of every slot: destroyed with the view
        readonly List<GameObject> segments = new List<GameObject>();
        Transform head, panel;
        Quaternion headRest, panelRest;   // world rotations at spawn
        Vector3 facingRest, normalRest;   // world directions at spawn

        void Start()
        {
            host = FindFirstObjectByType<SimulationHost>();
            view = GetComponent<StructureView>();
            if (host == null || view == null || !host.Data.Power.ById.TryGetValue(view.Def, out entry)) { enabled = false; return; }
            foreach (var t in GetComponentsInChildren<Transform>())
            {
                // Machines (D36) drive their own light by machine state (MachineView).
                if (t.name == "StatusLight" && entry.LoadW > 0 && !MachineView.Handles(host.Data, view.Def) && t.TryGetComponent<Renderer>(out var r))
                {
                    instanced = r.materials;
                    foreach (var m in instanced) if (m.name.StartsWith("M_Status")) status = m;   // the lens, not the ring
                }
                if (t.name.StartsWith("Charge_")) segments.Add(t.gameObject);
                if (t.name == "Head") head = t;
                if (t.name == "Panel") panel = t;
            }
            segments.Sort((a, b) => string.CompareOrdinal(a.name, b.name));
            if (head != null && panel != null) InitTracker();
        }

        void InitTracker()
        {
            Transform power = null;
            foreach (var t in GetComponentsInChildren<Transform>()) if (t.name == "Power") power = t;
            Vector3 facing = power != null ? Vector3.ProjectOnPlane(power.position - head.position, Vector3.up) : transform.forward;
            facingRest = facing.sqrMagnitude > 1e-4f ? facing.normalized : transform.forward;
            float e = StartElevationDeg * Mathf.Deg2Rad;
            normalRest = facingRest * Mathf.Cos(e) + Vector3.up * Mathf.Sin(e);
            headRest = head.rotation;
            panelRest = panel.rotation;
        }

        void Update()
        {
            var st = host.World.GetStructure(view.Id);
            if (st == null) return;
            if (status != null)
            {
                Color c = st.Power >= 1000 ? Green : st.Power > 0 ? Amber * (0.6f + 0.4f * Mathf.Sin(Time.time * 8f)) : Red;
                status.SetColor("_BaseColor", c);
                status.SetColor("_EmissionColor", c * 4f);
            }
            if (segments.Count > 0 && entry.Capacity > 0)
            {
                int lit = (int)Mathf.Ceil(segments.Count * (float)st.Charge / entry.Capacity - 0.01f);
                for (int i = 0; i < segments.Count; i++) segments[i].SetActive(i < lit);
            }
            if (head != null && panel != null) AimTracker();
        }

        // Yaw the head so the panel faces the Sun's azimuth, then tilt the panel in that vertical plane to the Sun's
        // elevation (world space, from the rest pose: no axis signs to guess). Night: back to facing straight up-ish.
        void AimTracker()
        {
            Vector3 sun = SunCycle.Direction(host.World);
            Vector3 sunH = Vector3.ProjectOnPlane(sun, Vector3.up);
            bool day = !host.World.IsNight && sunH.sqrMagnitude > 1e-4f;
            float yaw = day ? Vector3.SignedAngle(facingRest, sunH, Vector3.up) : 0f;
            float elev = day ? Mathf.Max(MinElevationDeg, Mathf.Asin(Mathf.Clamp(sun.y, -1f, 1f)) * Mathf.Rad2Deg) : 80f;

            Quaternion yawQ = Quaternion.AngleAxis(yaw, Vector3.up);
            Vector3 facing = yawQ * facingRest;
            Vector3 target = facing * Mathf.Cos(elev * Mathf.Deg2Rad) + Vector3.up * Mathf.Sin(elev * Mathf.Deg2Rad);
            Quaternion headGoal = yawQ * headRest;
            Quaternion panelGoal = Quaternion.FromToRotation(yawQ * normalRest, target) * yawQ * panelRest;

            float step = TrackerSpeedDeg * Time.deltaTime;
            head.rotation = Quaternion.RotateTowards(head.rotation, headGoal, step);
            panel.rotation = Quaternion.RotateTowards(panel.rotation, panelGoal, step);
        }

        void OnDestroy()
        {
            if (instanced != null) foreach (var m in instanced) Destroy(m);
        }
    }
}
