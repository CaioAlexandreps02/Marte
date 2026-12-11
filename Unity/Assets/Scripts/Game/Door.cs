using UnityEngine;

namespace Marte.Game
{
    using Marte.Simulation;

    // A door of the airlock set (D21): the outer door (Porta_* in the model, door 0) or the inner hatch (door 1, placed by
    // StructureViews on the base side). Open/closed lives in the simulation (Structure.OuterOpen/InnerOpen, with the
    // pressure interlock); this only animates it. Outer door: unlatch (small kick), swing ~100° on a vertical hinge on
    // its right edge. Inner hatch against a round module (ISS style): unlatch, pull back off the seal, then slide along
    // the module's curved inner wall (orbit around the module's centre) — it never swings into the room. Closing plays
    // it backwards and latches. The collider stays on, so it can be aimed at.
    public class Door : MonoBehaviour
    {
        const float OpenAngle = 100f;
        const float SwingSeconds = 1.1f;
        const float LatchSeconds = 0.35f;
        const float LatchKick = 3f;           // degrees of play when the latch releases / engages
        const float AttachTolerance = 0.5f;   // m between connection points to count as attached

        /// <summary>Connection point this door seals (inner hatch): it only opens with a piece attached there.</summary>
        [System.NonSerialized] public Transform Socket;
        /// <summary>The door opens into its own piece (inner hatch → into the airlock tube).</summary>
        [System.NonSerialized] public bool SwingIntoPiece;
        /// <summary>0 = outer door, 1 = inner hatch (Command.OuterDoor / InnerDoor).</summary>
        [System.NonSerialized] public int Index;

        Vector3 closedLocalPos;
        Quaternion closedLocalRot;
        Vector3 hingeParent;        // hinge point in the parent's space
        float sign = 1f;
        float swing, latch;         // 0..1 progress of each phase
        Transform piece;
        StructureViews structures;
        // Slide mode (inner hatch against a round module): pull back, then orbit around the module's vertical axis.
        bool slide;
        Vector3 orbitCenterParent, pullParent;   // in the parent's space
        float orbitAngle;
        float pull;                // 0..1 progress of the pull-back phase
        SimulationHost host;
        int structureId;

        public bool IsOpen => Structure != null && (Index == Command.OuterDoor ? Structure.OuterOpen : Structure.InnerOpen);
        public Structure Structure => host != null && host.World != null ? host.World.GetStructure(structureId) : null;

        /// <summary>Doors that come in the models: the airlock's outer door. The inner hatch is placed by StructureViews.</summary>
        public static bool IsDoor(string name) => name.StartsWith("Porta_");

        void Start()
        {
            closedLocalPos = transform.localPosition;
            closedLocalRot = transform.localRotation;
            var view = GetComponentInParent<StructureView>();
            piece = view != null ? view.transform : null;
            structureId = view != null ? view.Id : 0;
            structures = FindFirstObjectByType<StructureViews>();
            host = FindFirstObjectByType<SimulationHost>();

            // Door mesh in its own space: the thinnest axis is the normal; the other horizontal axis is its width.
            var size = GetComponent<MeshFilter>().sharedMesh.bounds.size;
            Vector3[] axes = { Vector3.right, Vector3.up, Vector3.forward };
            float[] sizes = { size.x, size.y, size.z };
            int thin = 0;
            for (int i = 1; i < 3; i++) if (sizes[i] < sizes[thin]) thin = i;
            int across = -1;
            float flattest = 2f;
            for (int i = 0; i < 3; i++)
            {
                if (i == thin) continue;
                float up = Mathf.Abs(Vector3.Dot(transform.TransformDirection(axes[i]).normalized, Vector3.up));
                if (up < flattest) { flattest = up; across = i; }
            }
            Vector3 center = GetComponent<Renderer>().bounds.center;
            Vector3 half = transform.TransformVector(axes[across] * sizes[across] * 0.5f);
            half.y = 0f;

            // Seen from outside the airlock piece (from the platform / from the module), the hinge is on the RIGHT.
            Vector3 toPiece = piece != null ? piece.position - center : -transform.forward;
            toPiece.y = 0f;
            toPiece.Normalize();
            Vector3 approach = -toPiece;
            Vector3 right = Vector3.Cross(Vector3.up, -approach).normalized;
            Vector3 hinge = center + right * half.magnitude;
            hingeParent = transform.parent.InverseTransformPoint(hinge);

            // Both swing out of the airlock: the outer door onto the platform, the inner hatch into the module.
            Vector3 want = SwingIntoPiece ? toPiece : approach;
            Vector3 swungCenter = hinge + Quaternion.AngleAxis(OpenAngle, Vector3.up) * (center - hinge);
            sign = Vector3.Dot(swungCenter - center, want) >= 0f ? 1f : -1f;
        }

        /// <summary>The inner hatch only opens with a piece attached on its side; the outer door always can.</summary>
        public bool CanOpen
        {
            get
            {
                if (Socket == null) return true;
                if (structures == null) return false;
                foreach (var other in structures.Instances)
                {
                    if (other == null || other.transform == piece) continue;
                    foreach (var t in other.GetComponentsInChildren<Transform>())
                        if (BuildModels.IsConnector(t.name) && Vector3.Distance(t.position, Socket.position) < AttachTolerance) return true;
                }
                return false;
            }
        }

        /// <summary>Asks the simulation to open/close this door (it cycles the airlock when needed).</summary>
        public bool Request()
        {
            if (host == null || Structure == null) return false;
            if (!IsOpen && !CanOpen) return false;
            return host.Apply(Command.OperateDoor(structureId, Index)).Ok;
        }

        // Finds the round module this hatch faces and sets up the slide along its inner wall.
        void SetupSlide()
        {
            if (Socket == null || structures == null) return;
            foreach (var other in structures.Instances)
            {
                if (other == null || other.transform == piece) continue;
                var view = other.GetComponent<StructureView>();
                if (view == null || view.Def != "base_module") continue;
                bool touches = false;
                foreach (var t in other.GetComponentsInChildren<Transform>())
                    if (BuildModels.IsConnector(t.name) && Vector3.Distance(t.position, Socket.position) < AttachTolerance) touches = true;
                if (!touches) continue;

                Vector3 center = GetComponent<Renderer>().bounds.center;
                Vector3 axis = other.transform.position;
                Vector3 inward = axis - center; inward.y = 0f;
                float radius = inward.magnitude;
                inward.Normalize();
                float width = Mathf.Max(GetComponent<Renderer>().bounds.size.x, GetComponent<Renderer>().bounds.size.z);
                float scale = piece != null ? piece.lossyScale.x : 1f;
                Vector3 pullWorld = inward * 0.22f * scale;
                // Slide to the right as seen from inside the module, far enough to clear the doorway.
                Vector3 right = Vector3.Cross(Vector3.up, -inward).normalized;
                float deg = (width * 1.15f / Mathf.Max(radius - 0.22f * scale, 0.5f)) * Mathf.Rad2Deg;
                Vector3 test = Quaternion.AngleAxis(deg, Vector3.up) * (center - axis);
                orbitAngle = Vector3.Dot(test - (center - axis), right) >= 0f ? deg : -deg;
                orbitCenterParent = transform.parent.InverseTransformPoint(new Vector3(axis.x, center.y, axis.z));
                pullParent = transform.parent.InverseTransformVector(pullWorld);
                slide = true;
                return;
            }
        }

        void Update()
        {
            if (!slide && Socket != null && Time.frameCount % 30 == 0) SetupSlide();
            if (slide) { UpdateSlide(); return; }
            bool open = IsOpen;
            float dt = Time.deltaTime;
            if (open)
            {
                if (latch < 1f) latch = Mathf.MoveTowards(latch, 1f, dt / LatchSeconds);             // unlatch first
                else swing = Mathf.MoveTowards(swing, 1f, dt / SwingSeconds);
            }
            else
            {
                if (swing > 0f) swing = Mathf.MoveTowards(swing, 0f, dt / SwingSeconds);             // close, then latch
                else latch = Mathf.MoveTowards(latch, 0f, dt / LatchSeconds);
            }
            float kick = Mathf.Sin(latch * Mathf.PI) * LatchKick;   // small play while the latch moves
            float angle = sign * (OpenAngle * Smooth(swing) + kick);
            transform.localPosition = closedLocalPos;
            transform.localRotation = closedLocalRot;
            transform.RotateAround(transform.parent.TransformPoint(hingeParent), Vector3.up, angle);
        }

        void UpdateSlide()
        {
            bool open = IsOpen;
            float dt = Time.deltaTime;
            const float PullSeconds = 0.35f, OrbitSeconds = 1.0f;
            if (open)
            {
                if (latch < 1f) latch = Mathf.MoveTowards(latch, 1f, dt / LatchSeconds);
                else if (pull < 1f) pull = Mathf.MoveTowards(pull, 1f, dt / PullSeconds);
                else swing = Mathf.MoveTowards(swing, 1f, dt / OrbitSeconds);
            }
            else
            {
                if (swing > 0f) swing = Mathf.MoveTowards(swing, 0f, dt / OrbitSeconds);
                else if (pull > 0f) pull = Mathf.MoveTowards(pull, 0f, dt / PullSeconds);
                else latch = Mathf.MoveTowards(latch, 0f, dt / LatchSeconds);
            }
            transform.localPosition = closedLocalPos + pullParent * Smooth(pull);
            transform.localRotation = closedLocalRot;
            // Latch: the hatch shivers a little (the wheel turning the dogs) before it moves.
            float shake = Mathf.Sin(latch * Mathf.PI) * Mathf.Sin(Time.time * 60f) * 0.6f;
            Vector3 pivotWorld = transform.parent.TransformPoint(orbitCenterParent);
            transform.RotateAround(pivotWorld, Vector3.up, orbitAngle * Smooth(swing) + shake * 0.1f);
        }

        static float Smooth(float t) => t * t * (3f - 2f * t);
    }
}
