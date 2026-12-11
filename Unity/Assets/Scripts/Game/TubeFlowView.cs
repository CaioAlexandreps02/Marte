using System.Collections.Generic;
using UnityEngine;

namespace Marte.Game
{
    using Marte.Simulation;

    // Items levitating on maglev trays through the transport tube (D22, Caio 11/12/2026): the 3D material models
    // (Art/Materiais/<id>) ride a glowing tray (Art/Fabrica/bandeja) along the tube, visible through the windows.
    // Real state (D36): the simulation keeps each tube's items (Structure.Cargo) and their positions in mm from
    // Socket_A (Structure.CargoPos). Trays glide towards the simulated position between ticks (20/s) so they don't step.
    // Items without a 3D model (ingot, plate...) ride as a small coloured block.
    public class TubeFlowView : MonoBehaviour
    {
        public BuildModels Models;

        const float TrayBelowAxis = 0.17f;
        const float ItemSize = 0.3f;   // biggest side of an item inside the Ø0.72 m bore

        SimulationHost host;
        StructureView view;
        BuildingDef def;
        Vector3 p0, p1, p2;            // quadratic Bezier in local space (straight: p1 = midpoint)
        readonly List<Transform> pods = new List<Transform>();
        readonly List<int> podItem = new List<int>();
        readonly List<float> podT = new List<float>();
        static Material blockMaterial;

        void Start()
        {
            host = FindFirstObjectByType<SimulationHost>();
            view = GetComponent<StructureView>();
            Transform a = null, b = null;
            foreach (var t in GetComponentsInChildren<Transform>())
            {
                if (t.name == "Socket_A") a = t;
                if (t.name == "Socket_B") b = t;
            }
            if (a == null || b == null || Models == null || host == null || view == null) { enabled = false; return; }
            def = host.Data.CatalogById[view.Def];

            p0 = transform.InverseTransformPoint(a.position);
            p2 = transform.InverseTransformPoint(b.position);
            Vector3 outA = transform.InverseTransformDirection(BuildModels.Outward(a, transform));
            Vector3 outB = transform.InverseTransformDirection(BuildModels.Outward(b, transform));
            p1 = Corner(p0, -outA, p2, -outB);
        }

        // Where the two inward lines meet (in the plane of the curve); parallel lines → midpoint (straight tube).
        static Vector3 Corner(Vector3 a, Vector3 da, Vector3 b, Vector3 db)
        {
            Vector3 n = Vector3.Cross(da, db);
            if (n.sqrMagnitude < 1e-4f) return (a + b) * 0.5f;
            float t = Vector3.Dot(Vector3.Cross(b - a, db), n) / n.sqrMagnitude;
            return a + da * t;
        }

        Vector3 Point(float t) => (1 - t) * (1 - t) * p0 + 2 * (1 - t) * t * p1 + t * t * p2;

        Transform MakePod(int item)
        {
            var pod = new GameObject("Pod").transform;
            pod.SetParent(transform, false);
            var tray = Models.Get("Fabrica/bandeja");
            if (tray != null) Instantiate(tray, pod, false).transform.localPosition = Vector3.zero;
            string id = host.Data.Items[item].Id;
            var itemModel = Models.Get("Materiais/" + id);
            Transform look;
            if (itemModel != null) look = Instantiate(itemModel, pod, false).transform;
            else
            {
                // ponytail: placeholder block for items without a Materiais/<id> model (ingots, plates, beams...).
                look = GameObject.CreatePrimitive(PrimitiveType.Cube).transform;
                look.SetParent(pod, false);
                if (blockMaterial == null)
                {
                    blockMaterial = new Material(Shader.Find("Universal Render Pipeline/Lit"));
                    blockMaterial.SetColor("_BaseColor", new Color(0.62f, 0.64f, 0.68f));
                    blockMaterial.SetFloat("_Metallic", 0.7f);
                }
                look.GetComponent<Renderer>().sharedMaterial = blockMaterial;
                look.localScale = new Vector3(1f, 0.45f, 0.6f);
            }
            Fit(look);
            look.localPosition = Vector3.up * 0.03f;
            foreach (var c in pod.GetComponentsInChildren<Collider>()) Destroy(c);
            return pod;
        }

        static void Fit(Transform item)
        {
            var renderers = item.GetComponentsInChildren<Renderer>();
            if (renderers.Length == 0) return;
            var bounds = renderers[0].bounds;
            foreach (var r in renderers) bounds.Encapsulate(r.bounds);
            float size = Mathf.Max(bounds.size.x, bounds.size.y, bounds.size.z);
            if (size > 1e-3f) item.localScale *= ItemSize / size;
        }

        void Update()
        {
            var st = host.World.GetStructure(view.Id);
            if (st == null) return;
            int n = st.Cargo.Count;
            // Pods follow the cargo list by index (ordered from Socket_A); a different item at an index = new pod.
            for (int i = 0; i < n; i++)
            {
                float target = Mathf.Clamp01(st.CargoPos[i] / (float)def.LengthMm);
                if (i >= pods.Count) { pods.Add(MakePod(st.Cargo[i])); podItem.Add(st.Cargo[i]); podT.Add(target); }
                else if (podItem[i] != st.Cargo[i])
                {
                    Destroy(pods[i].gameObject);
                    pods[i] = MakePod(st.Cargo[i]); podItem[i] = st.Cargo[i]; podT[i] = target;
                }
                // Glide: at most a bit faster than the tube speed, so a blocked queue settles and a moving one is smooth.
                float maxStep = def.TubeSpeed * World.TicksPerSecond * 1.3f / def.LengthMm * Time.deltaTime;
                podT[i] = Mathf.Abs(target - podT[i]) > 0.25f ? target : Mathf.MoveTowards(podT[i], target, maxStep);
                float t = podT[i];
                Vector3 pos = Point(t), ahead = Point(Mathf.Min(1f, t + 0.01f)) - Point(Mathf.Max(0f, t - 0.01f));
                float bob = Mathf.Sin(Time.time * 3f + i) * 0.015f;
                pods[i].localPosition = pos + Vector3.down * (TrayBelowAxis - bob);
                if (ahead.sqrMagnitude > 1e-8f)
                    pods[i].localRotation = Quaternion.LookRotation(ahead, Vector3.up) * Quaternion.Euler(0f, 90f, 0f);   // tray's long side (model X) along the tube
            }
            for (int i = pods.Count - 1; i >= n; i--)
            {
                Destroy(pods[i].gameObject);
                pods.RemoveAt(i); podItem.RemoveAt(i); podT.RemoveAt(i);
            }
        }
    }
}
