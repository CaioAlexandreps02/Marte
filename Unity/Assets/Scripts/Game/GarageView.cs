using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace Marte.Game
{
    // Vehicle garage (D27): a vehicle airlock with a locked, Subnautica-style docking sequence.
    // Outside, near the big door with a vehicle close by: [E] parks it — the player rides in the seat, the door slides
    // open, the vehicle drives itself onto its bay, the door closes, 5 s of dust-cleaning jets + pressurizing (seen from
    // the seat), then the player climbs out beside the vehicle. Inside, next to a parked vehicle: [E] takes it out
    // (5 s depressurizing, door opens, it drives out, the player climbs out outside).
    // ponytail: the cycle is presentation only (the simulation has no garage state); the vehicle's final position goes
    // to the simulation (MoveStructure). Next: the cycle as commands (like the airlock), started from the driver's seat.
    public class GarageView : MonoBehaviour
    {
        const float CycleSeconds = 5f, DoorSeconds = 1.5f, DriveSpeed = 3f, ClimbSeconds = 1.4f;
        const float DoorSlide = 1.8f;            // model units each leaf slides sideways (garagem.py)
        const float NozzleHeight = 3.3f;         // model units above the bay floor
        static readonly HashSet<string> Large = new HashSet<string> { "rover_pressurized", "cargo_truck", "terraformer_tractor" };
        static readonly HashSet<string> Small = new HashSet<string> { "rover_open", "rover_miner" };

        SimulationHost host;
        Marte.Player.FirstPersonController fpc;
        CharacterController cc;
        Transform cameraPivot;
        Transform door, bayL, bayR, bayLarge;
        readonly List<(Transform leaf, Vector3 closed, Vector3 open)> leaves = new List<(Transform, Vector3, Vector3)>();
        readonly Dictionary<Transform, List<ParticleSystem>> jets = new Dictionary<Transform, List<ParticleSystem>>();
        readonly Dictionary<Transform, StructureView> parked = new Dictionary<Transform, StructureView>();   // bay → vehicle
        ParticleSystem mist;
        Label hud;
        string hudText = "";
        bool busy;
        float doorT;   // 0 closed … 1 open

        void Start()
        {
            host = FindFirstObjectByType<SimulationHost>();
            fpc = FindFirstObjectByType<Marte.Player.FirstPersonController>();
            if (fpc != null) { cc = fpc.GetComponent<CharacterController>(); cameraPivot = Camera.main != null ? Camera.main.transform : null; }
            foreach (var t in GetComponentsInChildren<Transform>())
            {
                if (t.name == "VehicleDoor") door = t;
                else if (t.name == "Bay_L") bayL = t;
                else if (t.name == "Bay_R") bayR = t;
                else if (t.name == "Bay_Large") bayLarge = t;
            }
            if (door == null || bayL == null || bayR == null || bayLarge == null) { enabled = false; return; }
            foreach (Transform leaf in door)
            {
                // Each leaf slides away from the door's centre, along the door plane.
                Vector3 side = transform.InverseTransformVector(LeafCenter(leaf) - door.position);
                side.y = 0f;
                Vector3 closed = leaf.localPosition;
                Vector3 openLocal = transform.InverseTransformPoint(leaf.position) + side.normalized * DoorSlide;
                leaves.Add((leaf, closed, leaf.parent.InverseTransformPoint(transform.TransformPoint(openLocal))));
            }
            foreach (var bay in new[] { bayL, bayR, bayLarge })
            {
                var list = new List<ParticleSystem>();
                Vector3 b = transform.InverseTransformPoint(bay.position);
                foreach (var o in new[] { new Vector3(-0.9f, 0f, -1.2f), new Vector3(0.9f, 0f, -1.2f), new Vector3(-0.9f, 0f, 1.2f), new Vector3(0.9f, 0f, 1.2f) })
                {
                    Vector3 p = b + o + Vector3.up * NozzleHeight;
                    AirlockView.Nozzle(transform, p);
                    var core = AirlockView.JetCore(transform, p);
                    var plume = AirlockView.JetPlume(transform, p);
                    core.transform.localRotation = plume.transform.localRotation = Quaternion.Euler(90f, 0f, 0f);   // straight down
                    list.Add(core);
                    list.Add(plume);
                }
                jets[bay] = list;
            }
            mist = AirlockView.Soft(transform, transform.InverseTransformPoint(bayLarge.position) + Vector3.up * 2f,
                new Color(0.92f, 0.94f, 0.97f, 0.12f), 40f, 0.8f, 1.6f, 1.6f, false);
            var doc = FindFirstObjectByType<UIDocument>();
            if (doc != null) hud = doc.rootVisualElement.Q<Label>("hud-airlock");
        }

        static Vector3 LeafCenter(Transform leaf)
        {
            var r = leaf.GetComponentInChildren<Renderer>();
            return r != null ? r.bounds.center : leaf.position;
        }

        void Update()
        {
            if (busy || fpc == null) return;
            // Driving, PAD open, or a rover is offering/using the E key (RoverView): the garage stays quiet.
            if (!fpc.enabled || !fpc.InputEnabled || RoverView.Claimed != null) { SetHud(""); return; }
            var keyboard = Keyboard.current;
            string prompt = "";
            if (FindUndock(out var bay, out var vehicle))
            {
                prompt = $"[E] Sair com o {Name(vehicle)}{Battery(vehicle)}";
                if (keyboard != null && keyboard.eKey.wasPressedThisFrame) StartCoroutine(Undock(bay, vehicle));
            }
            else if (FindDock(out bay, out vehicle))
            {
                prompt = $"[E] Estacionar o {Name(vehicle)} na garagem";
                if (keyboard != null && keyboard.eKey.wasPressedThisFrame) StartCoroutine(Dock(bay, vehicle));
            }
            SetHud(prompt);
        }

        // " · bateria 64% (recarregando)" while parked: the garage charges the vehicles in its bays (sim, StepVehicle).
        string Battery(StructureView v)
        {
            var st = host != null ? host.World.GetStructure(v.Id) : null;
            if (st == null || !host.Data.Vehicles.TryGetValue(st.Def, out var def)) return "";
            int pct = host.World.ChargePercent(st);
            return pct >= 100 ? " · bateria cheia" : $" · bateria {pct}% (recarregando)";
        }

        string Name(StructureView v) => host != null && host.Data.CatalogById.TryGetValue(v.Def, out var b) ? b.Name : "veículo";

        Vector3 Outward
        {
            get
            {
                Vector3 d = door.position - transform.position;
                d.y = 0f;
                return d.normalized;
            }
        }

        // Player outside, near the door, with a free bay for the closest vehicle within 25 m.
        bool FindDock(out Transform bay, out StructureView vehicle)
        {
            bay = null;
            vehicle = null;
            Vector3 player = fpc.transform.position;
            if (Vector3.Distance(player, door.position) > 14f) return false;
            if (Vector3.Dot(player - door.position, Outward) < 0f) return false;   // must be outside
            float best = 25f;
            foreach (var v in FindObjectsByType<StructureView>(FindObjectsSortMode.None))
            {
                bool large = Large.Contains(v.Def);
                if (!large && !Small.Contains(v.Def)) continue;
                if (parked.ContainsValue(v)) continue;
                float d = Vector3.Distance(v.transform.position, player);
                if (d >= best) continue;
                var free = FreeBay(large);
                if (free == null) continue;
                best = d;
                vehicle = v;
                bay = free;
            }
            return vehicle != null;
        }

        Transform FreeBay(bool large)
        {
            if (parked.Count == 0) return large ? bayLarge : bayL;
            if (large || parked.ContainsKey(bayLarge)) return null;
            return parked.ContainsKey(bayL) ? (parked.ContainsKey(bayR) ? null : bayR) : bayL;
        }

        bool FindUndock(out Transform bay, out StructureView vehicle)
        {
            bay = null;
            vehicle = null;
            foreach (var kv in parked)
                if (kv.Value != null && Vector3.Distance(kv.Value.transform.position, fpc.transform.position) < 6f)
                {
                    bay = kv.Key;
                    vehicle = kv.Value;
                    return true;
                }
            return false;
        }

        // ---------------------------------------------------------------- sequences

        IEnumerator Dock(Transform bay, StructureView vehicle)
        {
            busy = true;
            Freeze(true);
            Transform v = vehicle.transform;
            yield return Climb(v, true);
            Vector3 outside = door.position + Outward * 7f;
            outside.y = v.position.y;
            StartCoroutine(MoveDoor(1f));
            yield return Drive(v, outside);
            yield return Drive(v, bay.position);
            parked[bay] = vehicle;
            if (host != null) vehicle.SendPose(host);   // the simulation keeps where it is parked (D32)
            yield return MoveDoor(0f);
            yield return Cycle(bay, "Limpando a poeira e pressurizando", true);
            yield return Climb(v, false);
            Freeze(false);
            busy = false;
        }

        IEnumerator Undock(Transform bay, StructureView vehicle)
        {
            busy = true;
            Freeze(true);
            Transform v = vehicle.transform;
            yield return Climb(v, true);
            yield return Cycle(bay, "Despressurizando", false);
            yield return MoveDoor(1f);
            parked.Remove(bay);
            Vector3 outside = door.position + Outward * 9f;
            outside.y = v.position.y;
            yield return Drive(v, door.position + Outward * 0.5f + Vector3.up * (v.position.y - door.position.y));
            yield return Drive(v, outside);
            if (host != null) vehicle.SendPose(host);
            StartCoroutine(MoveDoor(0f));
            yield return Climb(v, false);
            Freeze(false);
            busy = false;
        }

        IEnumerator Cycle(Transform bay, string stage, bool cleaning)
        {
            for (float t = 0f; t < CycleSeconds; t += Time.deltaTime)
            {
                bool jetsOn = cleaning && t < CycleSeconds - 1f;
                foreach (var ps in jets[bay]) AirlockView.Emit(ps, jetsOn);
                AirlockView.Emit(mist, !jetsOn);
                SetHud($"Garagem · {stage} · {Mathf.Max(0f, CycleSeconds - t):0} s");
                SeatPlayer();
                yield return null;
            }
            foreach (var ps in jets[bay]) AirlockView.Emit(ps, false);
            AirlockView.Emit(mist, false);
            SetHud("");
        }

        IEnumerator MoveDoor(float target)
        {
            float from = doorT;
            for (float t = 0f; t < DoorSeconds; t += Time.deltaTime)
            {
                SetDoor(Mathf.SmoothStep(from, target, t / DoorSeconds));
                yield return null;
            }
            SetDoor(target);
        }

        void SetDoor(float t)
        {
            doorT = t;
            foreach (var (leaf, closed, open) in leaves) leaf.localPosition = Vector3.Lerp(closed, open, t);
        }

        // Drives the vehicle (view only) in a straight line, turning to face where it goes; the player rides along.
        IEnumerator Drive(Transform v, Vector3 to)
        {
            Vector3 from = v.position;
            Vector3 dir = to - from;
            dir.y = 0f;
            if (dir.sqrMagnitude < 0.01f) yield break;
            Quaternion start = v.rotation, end = Quaternion.FromToRotation(Forward(v), dir.normalized) * v.rotation;
            float duration = dir.magnitude / DriveSpeed;
            for (float t = 0f; t < duration; t += Time.deltaTime)
            {
                float k = Mathf.SmoothStep(0f, 1f, t / duration);
                v.position = Vector3.Lerp(from, to, k);
                v.rotation = Quaternion.Slerp(start, end, Mathf.Clamp01(t / Mathf.Min(1f, duration)));
                SeatPlayer();
                yield return null;
            }
            v.position = to;
            v.rotation = end;
        }

        // Model front from the wheel layout (front wheels "Wheel_F*"); falls back to the transform's forward.
        static Vector3 Forward(Transform v)
        {
            Vector3 front = Vector3.zero, rear = Vector3.zero;
            int nf = 0, nr = 0;
            foreach (var t in v.GetComponentsInChildren<Transform>())
            {
                if (t.name.StartsWith("Wheel_F")) { front += t.position; nf++; }
                else if (t.name.StartsWith("Wheel_R")) { rear += t.position; nr++; }
            }
            Vector3 f = nf > 0 && nr > 0 ? front / nf - rear / nr : v.forward;
            f.y = 0f;
            return f.sqrMagnitude > 1e-4f ? f.normalized : Vector3.forward;
        }

        // ---------------------------------------------------------------- player

        Transform riding;

        void Freeze(bool on)
        {
            fpc.enabled = !on;
            if (cc != null) cc.enabled = !on;
            if (!on) riding = null;
        }

        static Bounds BoundsOf(Transform v)
        {
            var rs = v.GetComponentsInChildren<Renderer>();
            var b = rs.Length > 0 ? rs[0].bounds : new Bounds(v.position, Vector3.one);
            foreach (var r in rs) b.Encapsulate(r.bounds);
            return b;
        }

        Vector3 Seat(Transform v)
        {
            var b = BoundsOf(v);
            return b.center + Vector3.up * b.extents.y * 0.55f + Forward(v) * b.extents.magnitude * 0.25f;
        }

        Vector3 Beside(Transform v)
        {
            var b = BoundsOf(v);
            Vector3 right = Vector3.Cross(Vector3.up, Forward(v));
            return new Vector3(b.center.x, b.min.y + 1.7f, b.center.z) + right * (Mathf.Max(b.extents.x, b.extents.z) * 0.7f + 1.2f);
        }

        // Moves the player so the camera sits at `eye`, looking where the vehicle looks.
        void PlaceEye(Vector3 eye, Vector3 forward)
        {
            Vector3 offset = cameraPivot != null ? cameraPivot.position - fpc.transform.position : Vector3.up * 1.6f;
            fpc.transform.position = eye - offset;
            fpc.transform.rotation = Quaternion.LookRotation(forward, Vector3.up);
        }

        void SeatPlayer()
        {
            if (riding == null) return;
            if (riding.TryGetComponent<RoverView>(out var rover) && rover.enabled) rover.HoldSeat();   // seated on the Driver
            else PlaceEye(Seat(riding), Forward(riding));
        }

        // Climbs into the seat (in = true) or out beside the vehicle — the Subnautica-style "enter/exit" move. Drivable
        // vehicles play the astronaut's Enter/Exit clip (RoverView.Board); the rest (tractor) just glide the eye.
        IEnumerator Climb(Transform v, bool into)
        {
            riding = null;
            if (v.TryGetComponent<RoverView>(out var rover) && rover.enabled)
            {
                yield return rover.Board(into);
                if (into) riding = v;
                yield break;
            }
            Vector3 cam = cameraPivot != null ? cameraPivot.position : fpc.transform.position + Vector3.up * 1.6f;
            Vector3 target = into ? Seat(v) : Beside(v);
            Vector3 look = into ? Forward(v) : -Vector3.Cross(Vector3.up, Forward(v));
            Quaternion r0 = fpc.transform.rotation, r1 = Quaternion.LookRotation(look, Vector3.up);
            for (float t = 0f; t < ClimbSeconds; t += Time.deltaTime)
            {
                float k = Mathf.SmoothStep(0f, 1f, t / ClimbSeconds);
                Vector3 arc = Vector3.up * Mathf.Sin(k * Mathf.PI) * 0.6f;   // a little hop over the side
                PlaceEye(Vector3.Lerp(cam, target, k) + arc, Vector3.forward);
                fpc.transform.rotation = Quaternion.Slerp(r0, r1, k);
                yield return null;
            }
            PlaceEye(target, look);
            if (into) riding = v;
        }

        void SetHud(string text)
        {
            if (hud == null || text == hudText) return;
            if (text != "" || hud.text == hudText) hud.text = text;   // don't wipe the airlock's line
            hudText = text;
        }

        void OnDestroy()
        {
            if (hud != null && hud.text == hudText) hud.text = "";
        }
    }
}
