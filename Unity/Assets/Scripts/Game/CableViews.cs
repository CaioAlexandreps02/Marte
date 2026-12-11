using System.Collections.Generic;
using UnityEngine;

namespace Marte.Game
{
    using Marte.Simulation;

    // Power cables (D40): one catenary LineRenderer per World.Cables entry, between the two pieces' power sockets.
    // Socket = a "Socket_Power" empty in the model when there is one, else the top centre of the piece's bounds.
    // Points are recomputed every LateUpdate from the views' transforms (follows FloatingOrigin shifts and moved pieces).
    // ponytail: recomputes every cable every frame; cache by endpoint movement when there are hundreds.
    public class CableViews : MonoBehaviour
    {
        public const int Segments = 16;
        const float Width = 0.04f;

        SimulationHost host;
        StructureViews structures;
        Material material;
        readonly Dictionary<int, LineRenderer> lines = new Dictionary<int, LineRenderer>();
        readonly Dictionary<int, GameObject> views = new Dictionary<int, GameObject>();
        readonly Dictionary<GameObject, Transform> sockets = new Dictionary<GameObject, Transform>();
        readonly List<int> gone = new List<int>();

        void Start()
        {
            host = FindFirstObjectByType<SimulationHost>();
            structures = FindFirstObjectByType<StructureViews>();
            material = new Material(Shader.Find("Universal Render Pipeline/Unlit"));
            material.SetColor("_BaseColor", new Color(0.12f, 0.13f, 0.15f));
        }

        void LateUpdate()
        {
            if (host == null || host.World == null || structures == null) return;
            RefreshViews();
            var alive = new HashSet<int>();
            foreach (var c in host.World.Cables)
            {
                alive.Add(c.Id);
                if (!lines.TryGetValue(c.Id, out var lr)) lines[c.Id] = lr = NewLine($"Cable_{c.Id}", material, Width);
                var a = SocketPoint(c.A);
                var b = SocketPoint(c.B);
                lr.enabled = a.HasValue && b.HasValue;
                if (lr.enabled) Catenary(lr, a.Value, b.Value);
            }
            gone.Clear();
            foreach (var id in lines.Keys) if (!alive.Contains(id)) gone.Add(id);
            foreach (var id in gone) { Destroy(lines[id].gameObject); lines.Remove(id); }
        }

        void RefreshViews()
        {
            views.Clear();
            foreach (var go in structures.Instances)
            {
                if (go == null) continue;
                var v = go.GetComponent<StructureView>();
                if (v != null) views[v.Id] = go;
            }
        }

        /// <summary>World position of the structure's power socket, or null if it has no view.</summary>
        public Vector3? SocketPoint(int structureId)
        {
            if (views.Count == 0 && structures != null) RefreshViews();
            if (!views.TryGetValue(structureId, out var go) || go == null) return null;
            if (!sockets.TryGetValue(go, out var socket))
            {
                socket = null;
                // "Socket_Power" exact wins; else the first "Socket_Power_N" (the pole has _2 on the other insulator)
                foreach (var t in go.GetComponentsInChildren<Transform>(true))
                {
                    if (t.name == "Socket_Power") { socket = t; break; }
                    if (socket == null && t.name.StartsWith("Socket_Power")) socket = t;
                }
                sockets[go] = socket;
            }
            if (socket != null) return socket.position;
            var renderers = go.GetComponentsInChildren<Renderer>();
            if (renderers.Length == 0) return go.transform.position;
            var bounds = renderers[0].bounds;
            foreach (var r in renderers) bounds.Encapsulate(r.bounds);
            return new Vector3(bounds.center.x, bounds.max.y, bounds.center.z);
        }

        /// <summary>Cable whose line passes within `radius` of the ray (nearest along the ray), or 0. distance = along the ray.</summary>
        public int Aim(Ray ray, float maxDistance, out float distance, float radius = 0.35f)
        {
            int best = 0;
            distance = maxDistance;
            foreach (var kv in lines)
            {
                var lr = kv.Value;
                if (!lr.enabled) continue;
                for (int i = 1; i < lr.positionCount; i++)
                {
                    Vector3 p0 = lr.GetPosition(i - 1), p1 = lr.GetPosition(i);
                    if (!ClosestToRay(ray, p0, p1, out float along, out float gap) || gap > radius || along >= distance) continue;
                    distance = along;
                    best = kv.Key;
                }
            }
            return best;
        }

        // Closest approach between the ray and the segment p0–p1 (sampled: segments are short).
        static bool ClosestToRay(Ray ray, Vector3 p0, Vector3 p1, out float along, out float gap)
        {
            along = 0f; gap = float.MaxValue;
            for (int k = 0; k <= 4; k++)
            {
                Vector3 p = Vector3.Lerp(p0, p1, k / 4f);
                float t = Vector3.Dot(p - ray.origin, ray.direction);
                if (t <= 0f) continue;
                float g = Vector3.Distance(ray.origin + ray.direction * t, p);
                if (g < gap) { gap = g; along = t; }
            }
            return gap < float.MaxValue;
        }

        public static LineRenderer NewLine(string name, Material material, float width)
        {
            var go = new GameObject(name);
            var lr = go.AddComponent<LineRenderer>();
            lr.sharedMaterial = material;
            lr.widthMultiplier = width;
            lr.positionCount = Segments + 1;
            lr.useWorldSpace = true;
            lr.numCapVertices = 2;
            lr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            return lr;
        }

        /// <summary>Hanging cable from a to b: straight line plus a parabolic sag (≈ catenary for a taut cable).</summary>
        public static void Catenary(LineRenderer lr, Vector3 a, Vector3 b)
        {
            float sag = 0.1f + 0.04f * Vector3.Distance(a, b);
            for (int i = 0; i <= Segments; i++)
            {
                float t = i / (float)Segments;
                lr.SetPosition(i, Vector3.Lerp(a, b, t) + Vector3.down * (sag * 4f * t * (1f - t)));
            }
        }
    }
}
