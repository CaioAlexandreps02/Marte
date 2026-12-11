using System.Collections.Generic;
using UnityEngine;

namespace Marte.Game
{
    using Marte.Simulation;

    // Shows the simulation's structures (built from the PAD, D21/D24, or by the robots at the start, D19) with their
    // 3D models. Lives on a root object at the origin, like the terrain, so FloatingOrigin keeps it aligned: local
    // position = true map position. Each instance gets mesh colliders (walk on it, aim at it to dismantle).
    // Base pieces seal themselves (D21, Caio 10/12/2026): every connection point with nothing attached shows a closed
    // hatch on the outside (the module uses its own hatches, tubes/hubs get one); attached points are open passages.
    // The airlock is the door set: outer door + tube + an inner hatch on its base side that opens (right click).
    public class StructureViews : MonoBehaviour
    {
        [SerializeField] SimulationHost host;
        [SerializeField] BuildModels models;

        const float AttachTolerance = 0.5f;
        const string HatchSource = "Base/domo_pequeno";   // the module's Hatch_N mesh is reused for every hatch

        readonly Dictionary<int, GameObject> views = new Dictionary<int, GameObject>();
        readonly Dictionary<Transform, GameObject> caps = new Dictionary<Transform, GameObject>();   // socket → hatch
        readonly Dictionary<Transform, GameObject> collars = new Dictionary<Transform, GameObject>(); // socket → seal ring
        static Mesh collarMesh;
        Material collarMaterial;
        Mesh hatchMesh;
        Material[] hatchMaterials;
        Vector3 hatchPos, hatchScale;   // the module's Hatch_N relative to its Socket_N (module space, unscaled)
        Quaternion hatchRot;
        int builtCount = -1;

        public IEnumerable<GameObject> Instances => views.Values;

        void Start()
        {
            if (host == null || host.World == null) return;
            // Runtime helpers (no scene edit): piles on the ground and the machine panel (D36).
            if (GetComponent<DropViews>() == null) gameObject.AddComponent<DropViews>();
            if (FindFirstObjectByType<MachinePanel>() == null) gameObject.AddComponent<MachinePanel>();
            if (FindFirstObjectByType<VehiclePanel>() == null) gameObject.AddComponent<VehiclePanel>();   // D39: bench + trunk
            host.StateChanged += Sync;
            Sync();
        }

        void OnDestroy()
        {
            if (host != null) host.StateChanged -= Sync;
        }

        void Sync()
        {
            var alive = new HashSet<int>();
            foreach (var st in host.World.Structures)
            {
                alive.Add(st.Id);
                if (!views.ContainsKey(st.Id)) views[st.Id] = Build(st);
            }
            var gone = new List<int>();
            foreach (var id in views.Keys) if (!alive.Contains(id)) gone.Add(id);
            foreach (var id in gone)
            {
                if (views[id] != null) Destroy(views[id]);
                views.Remove(id);
            }
            if (views.Count != builtCount || gone.Count > 0) UpdateSeals();
            builtCount = views.Count;
        }

        // ---------------------------------------------------------------- hatches

        void UpdateSeals()
        {
            var connectors = new List<(Transform socket, Transform piece)>();
            foreach (var go in views.Values)
                // Only pressurized base pieces seal (Caio 11/12): foundations, transport tubes etc. also have Socket_*
                // for snapping, but must not get hatches or seal rings.
                if (go != null && host.Data.CatalogById.TryGetValue(go.GetComponent<StructureView>().Def, out var b) && b.Category == "Base")
                    foreach (var t in go.GetComponentsInChildren<Transform>())
                        if (BuildModels.IsConnector(t.name)) connectors.Add((t, go.transform));

            foreach (var (socket, piece) in connectors)
            {
                bool attached = false;
                foreach (var (other, otherPiece) in connectors)
                    if (otherPiece != piece && Vector3.Distance(other.position, socket.position) < AttachTolerance) { attached = true; break; }

                string def = piece.GetComponent<StructureView>().Def;
                var builtIn = FindChild(piece, "Hatch_" + socket.name.Substring(7));
                if (builtIn != null)
                {
                    // The module: its own hatch closes an open side and disappears where a piece is attached.
                    builtIn.gameObject.SetActive(!attached);
                    continue;
                }
                // Seal ring over the joint (hides the gap between the tube end and the module wall).
                collars.TryGetValue(socket, out var collar);
                if (attached && collar == null) collars[socket] = MakeCollar(socket, piece);
                if (!attached && collar != null) { Destroy(collar); collars.Remove(socket); }

                bool airlock = def == "airlock";
                bool wantHatch = airlock || !attached;   // the airlock always has its inner hatch
                caps.TryGetValue(socket, out var cap);
                if (wantHatch && cap == null) caps[socket] = cap = MakeHatch(socket, piece, airlock);
                if (!wantHatch && cap != null) { Destroy(cap); caps.Remove(socket); }
            }
            var dead = new List<Transform>();
            foreach (var pair in caps) if (pair.Key == null) dead.Add(pair.Key);
            foreach (var k in dead) caps.Remove(k);
            dead.Clear();
            foreach (var pair in collars) if (pair.Key == null) dead.Add(pair.Key);
            foreach (var k in dead) collars.Remove(k);
        }

        GameObject MakeHatch(Transform socket, Transform piece, bool openable)
        {
            if (hatchMesh == null && !PrepareTemplate()) return null;
            var holder = new GameObject("Cap_" + socket.name.Substring(7));
            holder.transform.SetParent(piece, false);
            Vector3 outward = socket.position - piece.position;
            outward.y = 0f;
            holder.transform.SetPositionAndRotation(socket.position, Quaternion.LookRotation(outward.normalized, Vector3.up));
            var hatch = new GameObject(holder.name);
            hatch.transform.SetParent(holder.transform, false);
            hatch.transform.localPosition = hatchPos;
            hatch.transform.localRotation = hatchRot;
            hatch.transform.localScale = hatchScale;
            hatch.AddComponent<MeshFilter>().sharedMesh = hatchMesh;
            hatch.AddComponent<MeshRenderer>().sharedMaterials = hatchMaterials;
            hatch.AddComponent<MeshCollider>().sharedMesh = hatchMesh;
            if (openable)
            {
                var door = hatch.AddComponent<Door>();
                door.Socket = socket;
                door.SwingIntoPiece = false;   // opens into the module (Caio: swinging into the airlock hit the player)
                door.Index = Command.InnerDoor;
            }
            return holder;
        }

        GameObject MakeCollar(Transform socket, Transform piece)
        {
            if (collarMesh == null) collarMesh = RingMesh(1.5f, 1.13f, 0.9f, 40);
            if (collarMaterial == null)
            {
                collarMaterial = new Material(Shader.Find("Universal Render Pipeline/Lit"));
                collarMaterial.SetColor("_BaseColor", new Color(0.42f, 0.45f, 0.5f));
                collarMaterial.SetFloat("_Smoothness", 0.45f);
                collarMaterial.SetFloat("_Cull", 0f);
            }
            var ring = new GameObject("SealRing");
            ring.transform.SetParent(piece, false);
            Vector3 outward = socket.position - piece.position;
            outward.y = 0f;
            ring.transform.SetPositionAndRotation(socket.position, Quaternion.LookRotation(outward.normalized, Vector3.up));
            ring.AddComponent<MeshFilter>().sharedMesh = collarMesh;
            var r = ring.AddComponent<MeshRenderer>();
            r.sharedMaterial = collarMaterial;
            return ring;
        }

        // Hollow cylinder along +Z centred on the origin (model units; the piece's scale applies).
        static Mesh RingMesh(float outer, float inner, float length, int segments)
        {
            var v = new List<Vector3>();
            var n = new List<Vector3>();
            var tris = new List<int>();
            float h = length / 2f;
            void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, Vector3 normalA, Vector3 normalB)
            {
                int i = v.Count;
                v.Add(a); v.Add(b); v.Add(c); v.Add(d);
                n.Add(normalA); n.Add(normalB); n.Add(normalB); n.Add(normalA);
                tris.AddRange(new[] { i, i + 1, i + 2, i, i + 2, i + 3 });
            }
            for (int s = 0; s < segments; s++)
            {
                float a0 = s * Mathf.PI * 2f / segments, a1 = (s + 1) * Mathf.PI * 2f / segments;
                Vector3 d0 = new Vector3(Mathf.Cos(a0), Mathf.Sin(a0), 0f), d1 = new Vector3(Mathf.Cos(a1), Mathf.Sin(a1), 0f);
                Quad(d0 * outer + Vector3.back * h, d1 * outer + Vector3.back * h, d1 * outer + Vector3.forward * h, d0 * outer + Vector3.forward * h, d0, d1);
                Quad(d1 * inner + Vector3.back * h, d0 * inner + Vector3.back * h, d0 * inner + Vector3.forward * h, d1 * inner + Vector3.forward * h, -d1, -d0);
                Quad(d0 * inner + Vector3.forward * h, d0 * outer + Vector3.forward * h, d1 * outer + Vector3.forward * h, d1 * inner + Vector3.forward * h, Vector3.forward, Vector3.forward);
                Quad(d1 * inner + Vector3.back * h, d1 * outer + Vector3.back * h, d0 * outer + Vector3.back * h, d0 * inner + Vector3.back * h, Vector3.back, Vector3.back);
            }
            var mesh = new Mesh { name = "SealRing" };
            mesh.SetVertices(v);
            mesh.SetNormals(n);
            mesh.SetTriangles(tris, 0);
            mesh.RecalculateBounds();
            return mesh;
        }

        // The module's Hatch_N, measured relative to its Socket_N (module space, unscaled; Socket_N faces +Z).
        bool PrepareTemplate()
        {
            var prefab = models != null ? models.Get(HatchSource) : null;
            if (prefab == null) return false;
            var probe = Instantiate(prefab, Vector3.zero, prefab.transform.rotation);
            var hatch = FindChild(probe.transform, "Hatch_N");
            var socket = FindChild(probe.transform, "Socket_N");
            if (hatch != null && socket != null)
            {
                hatchMesh = hatch.GetComponent<MeshFilter>().sharedMesh;
                hatchMaterials = hatch.GetComponent<MeshRenderer>().sharedMaterials;
                hatchPos = hatch.position - socket.position;
                hatchRot = hatch.rotation;
                hatchScale = hatch.lossyScale;
            }
            Destroy(probe);
            return hatchMesh != null;
        }

        static Transform FindChild(Transform root, string name)
        {
            foreach (var t in root.GetComponentsInChildren<Transform>(true)) if (t.name == name) return t;
            return null;
        }

        static Material glass;

        // The Blender glass (M_Glass) imports as an opaque Lit material: swap it for a clear one on the window panes
        // ("Windows" objects) so they show the outside. Elsewhere M_Glass is the small cyan light accents: kept as is.
        static void MakeGlassClear(GameObject go)
        {
            if (glass == null)
            {
                glass = new Material(Shader.Find("Universal Render Pipeline/Lit")) { name = "M_Glass_Clear" };
                glass.SetFloat("_Surface", 1f);   // transparent
                glass.SetFloat("_Blend", 0f);     // alpha
                glass.SetFloat("_SrcBlend", (float)UnityEngine.Rendering.BlendMode.SrcAlpha);
                glass.SetFloat("_DstBlend", (float)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
                glass.SetFloat("_SrcBlendAlpha", (float)UnityEngine.Rendering.BlendMode.One);
                glass.SetFloat("_DstBlendAlpha", (float)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
                glass.SetFloat("_ZWrite", 0f);
                glass.SetFloat("_Cull", 0f);      // seen from inside and outside
                glass.SetFloat("_Smoothness", 0.95f);
                glass.SetColor("_BaseColor", new Color(0.75f, 0.85f, 0.9f, 0.12f));
                glass.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
                glass.renderQueue = (int)UnityEngine.Rendering.RenderQueue.Transparent;
            }
            foreach (var r in go.GetComponentsInChildren<MeshRenderer>())
            {
                if (r.name != "Windows" && r.name != "Glass") continue;   // Glass = view windows of tubes/machines/vehicles (vehicle panes are M_Window)
                var mats = r.sharedMaterials;
                bool changed = false;
                for (int i = 0; i < mats.Length; i++)
                    if (mats[i] != null && (mats[i].name.StartsWith("M_Glass") || mats[i].name.StartsWith("M_ViewGlass") || mats[i].name.StartsWith("M_Window"))) { mats[i] = glass; changed = true; }
                if (changed)
                {
                    r.sharedMaterials = mats;
                    r.shadowCastingMode = mats.Length == 1 ? UnityEngine.Rendering.ShadowCastingMode.Off : r.shadowCastingMode;
                }
            }
        }

        // Self-levelling legs ("Legs" objects from Blender: foundations, miner, base modules, tubes, garage). The models
        // are made on flat ground, so on a slope the feet float or sink. Every leg vertex within `footBand` of the
        // lowest point (foot pads, screw, column bottom) drops by the gap to the terrain right under it; the rest stays,
        // so the columns stretch. Sinking is capped (a foot can't rise past its own column); deeper ones stay buried.
        void LevelLegs(GameObject go, float footBand)
        {
            var info = host.WorldInfo;
            if (info == null) return;
            var legs = new List<MeshFilter>();
            foreach (var f in go.GetComponentsInChildren<MeshFilter>(true))
                if (f.sharedMesh != null && f.sharedMesh.isReadable && f.name.StartsWith("Legs")) legs.Add(f);   // Read/Write: Setup Build Models
            if (legs.Count == 0) return;

            // Leg vertices in this root's space (= true map position, what SampleHeight takes).
            var all = new List<Vector3[]>();
            float yMin = float.MaxValue;
            foreach (var f in legs)
            {
                var v = f.sharedMesh.vertices;
                for (int i = 0; i < v.Length; i++)
                {
                    v[i] = transform.InverseTransformPoint(f.transform.TransformPoint(v[i]));
                    yMin = Mathf.Min(yMin, v[i].y);
                }
                all.Add(v);
            }
            float maxRise = footBand * 0.4f;
            for (int k = 0; k < legs.Count; k++)
            {
                var f = legs[k];
                var v = all[k];
                for (int i = 0; i < v.Length; i++)
                {
                    if (v[i].y > yMin + footBand) { v[i] = f.transform.InverseTransformPoint(transform.TransformPoint(v[i])); continue; }
                    float shift = Mathf.Min(info.SampleHeight(v[i]) - yMin, maxRise);   // < 0: floating, drop to the ground
                    v[i].y += shift;
                    v[i] = f.transform.InverseTransformPoint(transform.TransformPoint(v[i]));
                }
                // Per instance (the imported mesh is shared). A fresh Mesh, not Instantiate: a copy of an imported mesh
                // can come out non-readable ("Not allowed to call RecalculateBounds()").
                var src = f.sharedMesh;
                var mesh = new Mesh { name = src.name + "_Levelled", indexFormat = src.indexFormat };
                mesh.vertices = v;
                mesh.normals = src.normals;
                mesh.tangents = src.tangents;
                mesh.uv = src.uv;
                mesh.uv2 = src.uv2;
                mesh.colors = src.colors;
                mesh.subMeshCount = src.subMeshCount;
                for (int sm = 0; sm < src.subMeshCount; sm++) mesh.SetTriangles(src.GetTriangles(sm), sm);
                mesh.RecalculateBounds();
                f.sharedMesh = mesh;
            }
        }

        GameObject Build(Structure st)
        {
            var def = host.Data.CatalogById[st.Def];
            // Holder carries position and yaw; the model keeps its own import rotation (Blender Z-up axis conversion).
            var go = new GameObject($"{def.Id}_{st.Id}");
            go.transform.SetParent(transform, false);
            var prefab = models != null ? models.Get(def.Model) : null;
            if (prefab != null) Instantiate(prefab, go.transform, false);
            else GameObject.CreatePrimitive(PrimitiveType.Cube).transform.SetParent(go.transform, false);
            go.transform.localPosition = new Vector3(st.X / 1000f, st.Y / 1000f, st.Z / 1000f);
            go.transform.localRotation = Quaternion.Euler(0f, st.Yaw / 10f, 0f);
            go.transform.localScale = Vector3.one * (float)def.Scale;
            bool moves = host.Data.Vehicles.ContainsKey(def.Id) || host.Data.Power.RobotById.ContainsKey(def.Id);
            if (!moves) LevelLegs(go, 0.2f * (float)def.Scale);   // before the colliders, so they get the stretched legs
            foreach (var filter in go.GetComponentsInChildren<MeshFilter>())
                if (filter.GetComponent<Collider>() == null) filter.gameObject.AddComponent<MeshCollider>().sharedMesh = filter.sharedMesh;
            MakeGlassClear(go);
            BuildModels.SyncPorts(go, def);   // tube ports where the simulation expects them (D36)
            var view = go.AddComponent<StructureView>();
            view.Id = st.Id;
            view.Def = st.Def;
            foreach (var t in go.GetComponentsInChildren<Transform>())
                if (Door.IsDoor(t.name)) t.gameObject.AddComponent<Door>().Index = Command.OuterDoor;
            if (def.Id == "airlock") go.AddComponent<AirlockView>();
            if (def.Id == "garage") go.AddComponent<GarageView>();
            if (host.Data.Vehicles.ContainsKey(def.Id)) go.AddComponent<RoverView>();   // drivable (Data/vehicles.json, D32)
            if (host.Data.Power.RobotById.ContainsKey(def.Id)) go.AddComponent<RobotView>();   // battery + trips to the charging post (D34)
            if (def.Id == "robot_multi")   // single robot (D39): starts with the gripper; RobotView switches the right-hand tool
                foreach (var t in go.GetComponentsInChildren<Transform>(true))
                    if (t.name == "Tool_Welder" || t.name == "Tool_Brush") t.gameObject.SetActive(false);
            if (def.Machine == MachineKind.Tube) go.AddComponent<TubeFlowView>().Models = models;           // real items (D36)
            if (MachineView.Handles(host.Data, def.Id)) go.AddComponent<MachineView>();                     // light + rate hologram
            if (MachineAnimator.Handles(host.Data, def.Id)) go.AddComponent<MachineAnimator>();             // working animations (D38)
            if (host.Data.Power.ById.ContainsKey(def.Id)) go.AddComponent<PowerView>();   // grid piece (D34)
            if (st.BuildLeft > 0) go.AddComponent<ConstructionView>();                     // assembling with the laser (D41)
            if (def.Id == "suit_station") go.AddComponent<SuitStationView>();              // hang the suit to charge
            if (def.Id == "bunk_bed") go.AddComponent<BedView>();                          // sleep through the night (D21)
            if (def.Id == "fabricator") go.AddComponent<FabricatorView>().Models = models;   // printing animation (demo)
            return go;
        }
    }

    public class StructureView : MonoBehaviour
    {
        public int Id;
        public string Def;

        /// <summary>Tells the simulation where this piece is now (vehicles: driven or parked). Local space of the
        /// StructureViews root = true map position; local yaw = heading, as StructureViews.Build sets it.</summary>
        public void SendPose(SimulationHost host)
        {
            Vector3 p = transform.localPosition;
            host.Apply(Command.MoveStructure(Id, Mathf.RoundToInt(p.x * 1000f), Mathf.RoundToInt(p.y * 1000f),
                Mathf.RoundToInt(p.z * 1000f), Mathf.RoundToInt(transform.localEulerAngles.y * 10f)));
        }
    }
}
