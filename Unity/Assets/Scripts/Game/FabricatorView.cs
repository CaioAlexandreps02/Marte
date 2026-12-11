using System.Collections.Generic;
using UnityEngine;

namespace Marte.Game
{
    // Fabricator = 3D printer (D19/D37): through the window you see the gantry and the print head trace each layer
    // (zig-zag infill, alternating direction so the path never jumps) while the piece grows from the bed, the newest
    // layers glowing hot (shader Marte/Printing). A finished piece cools, slides to the output tray and the next starts.
    // Speed follows the power the machine gets (D34); no power = the head stops.
    // Parts measured from the model (fabrica.py): Gantry (moves in depth and height), PrintHead (moves across, child
    // of the gantry), PrintBed (empty on the bed's top centre), OutputTray.
    // Real state (D19/D37): the item and each piece's progress come from the simulation's queue (World.FabricatorLot);
    // when the simulation moves a piece to the tray (LotDone grows), the finished one slides to the OutputTray and the
    // next one starts. No lot = the head parks in the corner (the amber light is MachineView's).
    public class FabricatorView : MonoBehaviour
    {
        public BuildModels Models;

        const float EjectSeconds = 1.2f;
        const int Layers = 18, Rows = 6;
        const float FootprintFill = 0.6f;   // piece footprint ≈ 60% of the bed

        SimulationHost host;
        StructureView view;
        Transform gantry, head, bed, tray;
        Vector3 gantryRest, headRest, tipOffset;   // world, at spawn
        Vector3 right, depth;                      // printer axes (sign doesn't matter: the raster is symmetric)
        Light nozzleLight;

        Transform piece, ejecting;
        readonly List<Material> mats = new List<Material>();
        float bottomY, topY, halfW, halfD, ejectT, lastP;
        int pieceItem = -1, pieceDone = -1;
        static Material shapeMaterial;

        void Start()
        {
            host = FindFirstObjectByType<SimulationHost>();
            view = GetComponent<StructureView>();
            foreach (var c in GetComponentsInChildren<Transform>())
            {
                if (c.name == "Gantry") gantry = c;
                else if (c.name == "PrintHead") head = c;
                else if (c.name == "PrintBed") bed = c;
                else if (c.name == "OutputTray") tray = c;
            }
            if (host == null || view == null || gantry == null || head == null || bed == null || Models == null
                || Shader.Find("Marte/Printing") == null)
            { enabled = false; return; }

            right = transform.right;
            depth = transform.forward;
            gantryRest = gantry.position;
            headRest = head.position;
            var hr = head.GetComponentInChildren<Renderer>();
            Vector3 tip = hr != null ? new Vector3(hr.bounds.center.x, hr.bounds.min.y, hr.bounds.center.z) : head.position;
            tipOffset = tip - head.position;

            var lightGo = new GameObject("NozzleLight");
            lightGo.transform.SetParent(head, false);
            lightGo.transform.position = tip;
            nozzleLight = lightGo.AddComponent<Light>();
            nozzleLight.type = LightType.Point;
            nozzleLight.color = new Color(1f, 0.55f, 0.2f);
            nozzleLight.range = 0.6f * transform.lossyScale.x;
            nozzleLight.shadows = LightShadows.None;
            nozzleLight.enabled = false;
        }

        void StartPiece(int item)
        {
            ClearPiece();
            string id = host.Data.Items[item].Id;
            var prefab = Models.Get("Materiais/" + id);
            piece = prefab != null ? Instantiate(prefab, transform).transform : Shape(id);
            piece.rotation = transform.rotation;
            foreach (var c in piece.GetComponentsInChildren<Collider>()) Destroy(c);

            // Fit the footprint on the bed, sit on its top.
            var b = Measure(piece);
            float bedSize = 1.0f * transform.lossyScale.x;   // bed ≈ 1 m of model (fabrica.py)
            float fit = Mathf.Min(bedSize * FootprintFill / Mathf.Max(b.size.x, b.size.z, 1e-3f), 2.5f);
            piece.localScale *= fit;
            b = Measure(piece);
            piece.position += bed.position - new Vector3(b.center.x, b.min.y, b.center.z);
            b = Measure(piece);
            bottomY = b.min.y;
            topY = b.max.y;
            halfW = HalfExtent(b, right);
            halfD = HalfExtent(b, depth);

            var shader = Shader.Find("Marte/Printing");
            foreach (var r in piece.GetComponentsInChildren<Renderer>())
            {
                var src = r.sharedMaterials;
                var dst = new Material[src.Length];
                for (int i = 0; i < src.Length; i++)
                {
                    var m = new Material(shader);
                    if (src[i] != null)
                    {
                        if (src[i].HasProperty("_BaseColor")) m.SetColor("_BaseColor", src[i].GetColor("_BaseColor"));
                        if (src[i].HasProperty("_BaseMap")) m.SetTexture("_BaseMap", src[i].GetTexture("_BaseMap"));
                    }
                    m.SetFloat("_GlowHeight", 0.04f * transform.lossyScale.x);
                    dst[i] = m;
                    mats.Add(m);
                }
                r.sharedMaterials = dst;
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            }
            SetCut(bottomY);
        }

        // ponytail: simple stand-in shapes for items without a Materiais/<id> model (plate = thin box, beam = I profile,
        // pipe = cylinder, else a block) — swap for the real model when it exists.
        Transform Shape(string id)
        {
            if (shapeMaterial == null)
            {
                shapeMaterial = new Material(Shader.Find("Universal Render Pipeline/Lit"));
                shapeMaterial.SetColor("_BaseColor", new Color(0.6f, 0.62f, 0.66f));
            }
            var root = new GameObject("Piece_" + id).transform;
            root.SetParent(transform, false);
            void Part(PrimitiveType type, Vector3 pos, Vector3 size, Quaternion rot)
            {
                var p = GameObject.CreatePrimitive(type).transform;
                p.SetParent(root, false);
                p.localPosition = pos; p.localScale = size; p.localRotation = rot;
                p.GetComponent<Renderer>().sharedMaterial = shapeMaterial;
            }
            if (id.EndsWith("_plate")) Part(PrimitiveType.Cube, new Vector3(0, 0.02f, 0), new Vector3(0.5f, 0.04f, 0.35f), Quaternion.identity);
            else if (id.EndsWith("_beam"))
            {
                Part(PrimitiveType.Cube, new Vector3(0, 0.01f, 0), new Vector3(0.6f, 0.02f, 0.12f), Quaternion.identity);   // lower flange
                Part(PrimitiveType.Cube, new Vector3(0, 0.07f, 0), new Vector3(0.6f, 0.1f, 0.02f), Quaternion.identity);    // web
                Part(PrimitiveType.Cube, new Vector3(0, 0.13f, 0), new Vector3(0.6f, 0.02f, 0.12f), Quaternion.identity);   // upper flange
            }
            else if (id.EndsWith("_pipe")) Part(PrimitiveType.Cylinder, new Vector3(0, 0.06f, 0), new Vector3(0.12f, 0.3f, 0.12f), Quaternion.Euler(0, 0, 90));
            else Part(PrimitiveType.Cube, new Vector3(0, 0.1f, 0), Vector3.one * 0.2f, Quaternion.identity);
            return root;
        }

        void Update()
        {
            if (ejecting != null) Eject();
            var st = host.World.GetStructure(view.Id);
            if (st == null || !host.World.FabricatorLot(st, out var recipe, out int pieces, out int done, out double p, out _))
            {
                // No lot: the last piece went to the tray (or the order was cancelled); park in the corner.
                if (piece != null) { if (lastP > 0.5f) StartEject(); else ClearPiece(); }
                pieceItem = -1;
                Park();
                return;
            }
            int item = host.Data.ItemIndex(recipe.Output);
            bool changed = pieceItem != item || done != pieceDone;   // the simulation moved a piece to the tray (or a new lot)
            if (piece != null && changed && lastP > 0.5f) StartEject();
            if (piece == null || changed)
            {
                StartPiece(item);
                pieceItem = item;
                pieceDone = done;
            }
            if (st.State == Marte.Simulation.MachineState.OutputFull) { SetCut(topY + 1f); Park(); return; }   // tray full: wait
            lastP = (float)p;
            Print(lastP, st.Power > 0);
        }

        // p 0..1 over the whole piece: layer by layer, each layer a zig-zag of Rows lines.
        void Print(float p, bool powered)
        {
            float lf = p * Layers;
            int layer = Mathf.Min((int)lf, Layers - 1);
            float lp = lf - layer;
            if ((layer & 1) == 1) lp = 1f - lp;              // odd layers run backwards: no jump between layers
            float rf = lp * Rows;
            int row = Mathf.Min((int)rf, Rows - 1);
            float s = rf - row;
            if ((row & 1) == 1) s = 1f - s;
            float x = Mathf.Lerp(-halfW, halfW, s);
            float y = Mathf.Lerp(-halfD, halfD, Rows > 1 ? row / (float)(Rows - 1) : 0.5f);
            float cut = Mathf.Lerp(bottomY, topY, p);
            SetCut(cut);
            MoveTip(bed.position + right * x + depth * y, cut + 0.004f);
            nozzleLight.enabled = powered;
            nozzleLight.intensity = 0.6f + 0.3f * Mathf.PerlinNoise(Time.time * 12f, 0f);
        }

        void Park()
        {
            float half = halfD > 0f ? halfD : 0.3f * transform.lossyScale.x;
            MoveTip(bed.position + depth * half + right * half, bed.position.y + 0.25f * transform.lossyScale.x);
            nozzleLight.enabled = false;
        }

        // The finished piece (fully shown) leaves the bed and slides into the output tray, shrinking into the drawer.
        void StartEject()
        {
            if (ejecting != null) Destroy(ejecting.gameObject);
            SetCut(topY + 1f);
            ejecting = piece;
            piece = null;
            mats.Clear();   // its materials go with it (destroyed in Eject)
            ejectT = 0f;
        }

        void Eject()
        {
            ejectT += Time.deltaTime / EjectSeconds;
            Vector3 to = (tray != null ? tray.position : bed.position) + Vector3.up * 0.05f;
            ejecting.position = Vector3.MoveTowards(ejecting.position, to, Time.deltaTime * 1.5f * transform.lossyScale.x);
            if (ejectT > 0.7f || tray == null) ejecting.localScale *= 1f - Time.deltaTime * 2f;   // drops into the drawer
            if (ejectT < 1f) return;
            foreach (var r in ejecting.GetComponentsInChildren<Renderer>())
                foreach (var m in r.sharedMaterials) if (m != null && m.shader.name == "Marte/Printing") Destroy(m);
            Destroy(ejecting.gameObject);
            ejecting = null;
        }

        // Places the nozzle tip at (x, z) of `xz` and height y: the gantry takes depth and height, the head the width.
        void MoveTip(Vector3 xz, float y)
        {
            Vector3 d = xz - bed.position;
            Vector3 tipRest = headRest + tipOffset;
            float dDepth = Vector3.Dot(d, depth) - Vector3.Dot(tipRest - bed.position, depth);
            float dRight = Vector3.Dot(d, right) - Vector3.Dot(tipRest - bed.position, right);
            float dUp = y - tipRest.y;
            gantry.position = gantryRest + depth * dDepth + Vector3.up * dUp;
            head.position = headRest + depth * dDepth + Vector3.up * dUp + right * dRight;
        }

        void SetCut(float y)
        {
            foreach (var m in mats) m.SetFloat("_CutY", y);
        }

        void ClearPiece()
        {
            foreach (var m in mats) Destroy(m);
            mats.Clear();
            if (piece != null) Destroy(piece.gameObject);
            piece = null;
        }

        void OnDestroy()
        {
            ClearPiece();
            if (ejecting != null) Destroy(ejecting.gameObject);
        }

        static Bounds Measure(Transform root)
        {
            var rs = root.GetComponentsInChildren<Renderer>();
            if (rs.Length == 0) return new Bounds(root.position, Vector3.zero);
            var b = rs[0].bounds;
            foreach (var r in rs) b.Encapsulate(r.bounds);
            return b;
        }

        static float HalfExtent(Bounds b, Vector3 axis) =>
            Mathf.Abs(axis.x) * b.extents.x + Mathf.Abs(axis.y) * b.extents.y + Mathf.Abs(axis.z) * b.extents.z;
    }
}
