using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace Marte.Game
{
    using Marte.Simulation;

    // Hand laser collector (D18): hold the left mouse button while aiming at a resource node. The simulation does the
    // collecting (StartCollect/StopCollect, one item every HandTicks of the node's grade); this only aims, draws the
    // beam and shows the status. Range check lives here until the simulation knows where the player is.
    public class CollectorTool : MonoBehaviour
    {
        [SerializeField] SimulationHost host;
        [SerializeField] Transform cameraTransform;
        [SerializeField] Marte.Player.FirstPersonController controller;
        [SerializeField] Marte.Player.FirstPersonArms arms;

        LineRenderer beam;
        ParticleSystem fragments, sparks;
        float fragmentDebt;
        Label actionLabel;
        bool collecting;
        Vector2Int target;

        void Start()
        {
            beam = new GameObject("LaserBeam").AddComponent<LineRenderer>();
            beam.transform.SetParent(transform, false);
            beam.positionCount = 2;
            beam.useWorldSpace = true;
            beam.widthMultiplier = 0.035f;
            var mat = new Material(Shader.Find("Universal Render Pipeline/Unlit"));
            mat.SetColor("_BaseColor", new Color(0.25f, 0.85f, 1f));   // D12 cold cyan
            beam.sharedMaterial = mat;
            beam.enabled = false;

            fragments = MakeParticles("CollectFragments", 0f, 0f);
            sparks = MakeParticles("CollectSparks", 90f, 0.4f);
            var sparkMain = sparks.main;
            sparkMain.startLifetime = new ParticleSystem.MinMaxCurve(0.12f, 0.3f);
            sparkMain.startSpeed = new ParticleSystem.MinMaxCurve(1.2f, 3.2f);
            sparkMain.startSize = new ParticleSystem.MinMaxCurve(0.012f, 0.03f);
            sparkMain.startColor = new ParticleSystem.MinMaxGradient(new Color(1f, 0.85f, 0.55f), new Color(1f, 0.55f, 0.2f));
            var shape = sparks.shape;
            shape.enabled = true;
            shape.shapeType = ParticleSystemShapeType.Hemisphere;
            shape.radius = 0.05f;

            var doc = FindFirstObjectByType<UIDocument>();
            if (doc != null) actionLabel = doc.rootVisualElement.Q<Label>("hud-action");
        }

        void Update()
        {
            var mouse = Mouse.current;
            bool canUse = mouse != null && controller != null && controller.InputEnabled && !BuildMode.IsActive
                          && UnityEngine.Cursor.lockState == CursorLockMode.Locked;
            Vector3 hit = default;
            ResourceNode node = canUse ? Aim(out hit) : null;
            bool holding = canUse && mouse.leftButton.isPressed;
            if (arms != null) arms.Aiming = holding;

            if (holding && node != null)
            {
                var cell = new Vector2Int(node.X, node.Y);
                bool fits = Inventory.HasRoom(host.LocalPlayer.Inventory, host.Data, host.Data.ItemIndex(node.Item));
                if (fits && (!host.LocalPlayer.Collecting || cell != target))
                    host.Apply(Command.StartCollect(host.LocalPlayerId, node.X, node.Y));
                target = cell;
                collecting = host.LocalPlayer.Collecting;
                beam.enabled = collecting;
                if (arms != null) arms.Firing = collecting;
                if (collecting) PlayEffects(node, hit);
                else StopEffects();
            }
            else
            {
                if (collecting || host.LocalPlayer.Collecting) host.Apply(Command.StopCollect(host.LocalPlayerId));
                collecting = false;
                beam.enabled = false;
                if (arms != null) arms.Firing = false;
                StopEffects();
            }
            UpdateLabel(node, holding);
        }

        // Laser beam + sparks where it hits + rock fragments pulled into the collector (magnetic collector, D18).
        void PlayEffects(ResourceNode node, Vector3 hit)
        {
            Vector3 tip = arms != null && arms.ToolTip != null ? arms.ToolTip.position : cameraTransform.position;
            beam.SetPosition(0, tip);
            beam.SetPosition(1, hit);
            beam.widthMultiplier = 0.02f + 0.012f * (Mathf.Sin(Time.time * 47f) * 0.5f + 0.5f);

            Vector3 toCamera = (cameraTransform.position - hit).normalized;
            sparks.transform.SetPositionAndRotation(hit, Quaternion.LookRotation(toCamera));
            if (!sparks.isEmitting) sparks.Play();

            // Fragments: emitted by hand so each one flies from the rock straight into the tool.
            fragmentDebt += Time.deltaTime * 45f;
            var p = new ParticleSystem.EmitParams { applyShapeToPosition = false };
            Color rock = ResourceNodeViews.ColorFor(node.Item, node.Grade);
            while (fragmentDebt >= 1f)
            {
                fragmentDebt -= 1f;
                Vector3 from = hit + Random.insideUnitSphere * 0.18f + toCamera * 0.05f;
                Vector3 path = tip - from;
                float speed = Random.Range(4f, 7f);
                p.position = from;
                p.velocity = path.normalized * speed + Random.insideUnitSphere * 0.3f;
                p.startLifetime = path.magnitude / speed;
                p.startSize = Random.Range(0.015f, 0.045f);
                p.startColor = rock * Random.Range(0.8f, 1.3f);
                fragments.Emit(p, 1);
            }
        }

        void StopEffects()
        {
            if (sparks != null && sparks.isEmitting) sparks.Stop();
            fragmentDebt = 0f;
        }

        ParticleSystem MakeParticles(string name, float rate, float gravity)
        {
            var go = new GameObject(name);
            go.transform.SetParent(transform, false);
            var ps = go.AddComponent<ParticleSystem>();
            ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            var main = ps.main;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.gravityModifier = gravity;
            main.maxParticles = 300;
            main.playOnAwake = false;
            var emission = ps.emission;
            emission.rateOverTime = rate;
            var shape = ps.shape;
            shape.enabled = false;
            var renderer = go.GetComponent<ParticleSystemRenderer>();
            var mat = new Material(Shader.Find("Universal Render Pipeline/Particles/Unlit"));
            mat.SetColor("_BaseColor", Color.white);
            renderer.sharedMaterial = mat;
            return ps;
        }

        ResourceNode Aim(out Vector3 hit)
        {
            hit = default;
            float range = host.Data.Collection.HandRangeM;
            if (!Physics.Raycast(cameraTransform.position, cameraTransform.forward, out var info, range)) return null;
            var view = info.collider.GetComponentInParent<ResourceNodeView>();
            if (view == null) return null;
            hit = info.point;
            return host.World.NodeAt(view.X, view.Y);
        }

        void UpdateLabel(ResourceNode node, bool holding)
        {
            if (actionLabel == null) return;
            if (node == null)
            {
                actionLabel.text = "";
                return;
            }
            var item = host.Data.Items[host.Data.ItemIndex(node.Item)];
            var inventory = host.LocalPlayer.Inventory;
            int have = Inventory.CountOf(inventory, host.Data.ItemIndex(node.Item));
            if (!Inventory.HasRoom(inventory, host.Data, host.Data.ItemIndex(node.Item)))
                actionLabel.text = $"{item.Name} · inventário cheio";
            else if (holding && host.LocalPlayer.Collecting)
            {
                int pct = Mathf.RoundToInt(100f * host.LocalPlayer.CollectProgress / host.World.HandTicks(node));
                actionLabel.text = $"Coletando {item.Name} · {pct}%   ({have} no traje)";
            }
            else
                actionLabel.text = $"{item.Name} · teor {GradeName(node.Grade)} — segure o botão esquerdo para coletar   ({have} no traje)";
        }

        static string GradeName(Grade g) => g == Grade.High ? "alto" : g == Grade.Low ? "baixo" : "médio";
    }
}
