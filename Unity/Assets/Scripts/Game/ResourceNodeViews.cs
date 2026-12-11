using UnityEngine;

namespace Marte.Game
{
    using Marte.Simulation;

    // Resource nodes (D17/D18/D29): the deposit model Depositos/<item> (Shelf + Outcrop + Debris, ferramentas/blender/
    // depositos.py) with colliders the laser can hit; a cluster of coloured spheres when the model is missing.
    // Built from the simulation's nodes when Play starts. Lives on a root object at the origin (FloatingOrigin-safe).
    public class ResourceNodeViews : MonoBehaviour
    {
        [SerializeField] SimulationHost host;
        [SerializeField] Marte.World.JezeroWorldInfo world;
        [Tooltip("Deposit models (Depositos/<item>), from Marte/Build/Setup Build Models.")]
        [SerializeField] BuildModels models;
        [Tooltip("Beacon over deposits found by the satellite (D18), hidden when the player is this close (m).")]
        [SerializeField] float beaconHideDistance = 15f;
        [SerializeField] float beaconHeight = 40f;

        readonly System.Collections.Generic.List<(ResourceNode node, Transform root, GameObject beacon)> views =
            new System.Collections.Generic.List<(ResourceNode, Transform, GameObject)>();
        float nextBeaconCheck;

        void Start()
        {
            if (host == null || host.World == null || world == null) return;
            foreach (var node in host.World.Nodes) Build(node);
        }

        void Update()
        {
            if (Time.time < nextBeaconCheck || host == null || host.World == null) return;
            nextBeaconCheck = Time.time + 0.25f;
            var cam = Camera.main;
            foreach (var (node, root, beacon) in views)
            {
                bool far = cam == null || (cam.transform.position - root.position).sqrMagnitude > beaconHideDistance * beaconHideDistance;
                bool show = far && host.World.IsDiscovered(node);
                if (beacon.activeSelf != show) beacon.SetActive(show);
            }
        }

        void Build(ResourceNode node)
        {
            Vector3 p = SimGrid.CellCenter(node.X, node.Y);
            p.y = world.SampleHeight(p);

            var root = new GameObject($"Node_{node.Item}_{node.X}_{node.Y}");
            root.transform.SetParent(transform, false);
            root.transform.localPosition = p;
            var view = root.AddComponent<ResourceNodeView>();
            view.X = node.X;
            view.Y = node.Y;
            views.Add((node, root.transform, BuildBeacon(root.transform, node)));
            var rng = new System.Random(node.X * 73856093 ^ node.Y * 19349663);
            var prefab = models != null ? models.Get("Depositos/" + node.Item) : null;
            if (prefab != null)
            {
                root.transform.localRotation = Quaternion.Euler(0f, (float)rng.NextDouble() * 360f, 0f);
                var deposit = Instantiate(prefab, root.transform, false);
                foreach (var mf in deposit.GetComponentsInChildren<MeshFilter>())
                {
                    // Shelf = slab (extractor sits on Socket_Extractor), Outcrop = hand-collectable cluster; Debris has no collider.
                    // ponytail: the Outcrop never breaks yet — hide it when the node's hand stock runs out, once the
                    // simulation keeps that stock per node (D29).
                    if (mf.name.StartsWith("Shelf") || mf.name.StartsWith("Outcrop"))
                        mf.gameObject.AddComponent<MeshCollider>().sharedMesh = mf.sharedMesh;
                }
                return;
            }
            var mat = new Material(Shader.Find("Universal Render Pipeline/Lit"));
            mat.SetColor("_BaseColor", ColorFor(node.Item, node.Grade));
            mat.SetFloat("_Smoothness", 0.15f);
            for (int i = 0; i < 4; i++)
            {
                var rock = GameObject.CreatePrimitive(PrimitiveType.Sphere);
                // Collider follows the (non-uniformly scaled) rock exactly, so the laser hits the visible surface.
                Object.Destroy(rock.GetComponent<Collider>());
                rock.AddComponent<MeshCollider>().sharedMesh = rock.GetComponent<MeshFilter>().sharedMesh;
                rock.transform.SetParent(root.transform, false);
                float a = (float)rng.NextDouble() * Mathf.PI * 2f, r = i == 0 ? 0f : 0.9f + (float)rng.NextDouble();
                rock.transform.localPosition = new Vector3(Mathf.Cos(a) * r, 0.3f, Mathf.Sin(a) * r);
                float s = i == 0 ? 2.2f : 1.0f + (float)rng.NextDouble() * 0.8f;
                rock.transform.localScale = new Vector3(s, s * 0.6f, s * (0.8f + (float)rng.NextDouble() * 0.4f));
                rock.transform.localRotation = Quaternion.Euler(0f, (float)rng.NextDouble() * 360f, 0f);
                rock.GetComponent<MeshRenderer>().sharedMaterial = mat;
            }
        }

        // Thin glowing pillar over a found deposit, in the resource colour, so it can be spotted from far away.
        GameObject BuildBeacon(Transform parent, ResourceNode node)
        {
            var beacon = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            beacon.name = "Beacon";
            Object.Destroy(beacon.GetComponent<Collider>());
            beacon.transform.SetParent(parent, false);
            beacon.transform.localPosition = new Vector3(0f, beaconHeight / 2f + 1f, 0f);
            beacon.transform.localScale = new Vector3(0.25f, beaconHeight / 2f, 0.25f);
            var mr = beacon.GetComponent<MeshRenderer>();
            mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            mr.receiveShadows = false;
            var mat = new Material(Shader.Find("Universal Render Pipeline/Unlit"));
            mat.SetColor("_BaseColor", node.Item == "iron_ore" ? new Color(0.91f, 0.45f, 0.24f) : node.Item == "basalt" ? new Color(0.62f, 0.66f, 0.72f) : new Color(0.94f, 0.88f, 0.71f));
            mr.sharedMaterial = mat;
            beacon.SetActive(false);
            return beacon;
        }

        // Richer colour for higher grade. Also used for the collected fragments.
        public static Color ColorFor(string item, Grade grade)
        {
            Color c = item switch
            {
                "iron_ore" => new Color(0.42f, 0.16f, 0.10f),
                "martian_soil" => new Color(0.62f, 0.48f, 0.36f),
                "basalt" => new Color(0.20f, 0.19f, 0.19f),
                _ => new Color(0.5f, 0.5f, 0.5f),
            };
            float k = grade == Grade.High ? 1.25f : grade == Grade.Low ? 0.8f : 1f;
            return new Color(c.r * k, c.g * k, c.b * k);
        }
    }

    public class ResourceNodeView : MonoBehaviour
    {
        public int X, Y;
    }
}
