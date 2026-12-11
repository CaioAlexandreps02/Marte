using UnityEngine;
using UnityEngine.UIElements;

namespace Marte.Game
{
    using Marte.Simulation;

    // Shows the airlock's cycle (D21; state in the simulation): a light over each door (red = locked, amber = cycling,
    // green = can open / open), a panel on the inner wall (right click = cycle without opening), air jets cleaning the
    // dust before pressurizing, a puff of air out of the vent while depressurizing, and a status line on the HUD when
    // the player is in or near the airlock (stage, pressure, seconds left). Positions are in the airlock model's space.
    public class AirlockView : MonoBehaviour
    {
        const float BaseKPa = 70f;     // habitat pressure (ISS-like reduced pressure for EVA prep)
        const float MarsKPa = 0.6f;    // Jezero surface, ~0.6 kPa
        const float HudRange = 9f;

        static readonly Color Red = new Color(1f, 0.22f, 0.2f), Amber = new Color(1f, 0.72f, 0.18f), Green = new Color(0.3f, 1f, 0.45f);

        SimulationHost host;
        Transform player;
        bool inside;
        int id;
        Material outerLight, innerLight;
        ParticleSystem vent, mist, dust;
        readonly System.Collections.Generic.List<ParticleSystem> nozzles = new System.Collections.Generic.List<ParticleSystem>();
        Label hud;

        public static AirlockView Nearest { get; private set; }
        public Transform Panel { get; private set; }

        void Start()
        {
            host = FindFirstObjectByType<SimulationHost>();
            var fpc = FindFirstObjectByType<Marte.Player.FirstPersonController>();
            if (fpc != null) player = fpc.transform;
            id = GetComponent<StructureView>().Id;
            outerLight = Lamp(new Vector3(1.25f, 2.7f, 0.7f));
            innerLight = Lamp(new Vector3(-1.25f, 2.7f, 0.7f));
            Panel = BuildPanel(new Vector3(0f, 1.75f, -1.02f));
            // Air knives on the walls (upper and lower, both sides) that blast the suit during the dust cleaning.
            foreach (var p in new[] { new Vector3(-0.9f, 2.6f, 0.95f), new Vector3(0.9f, 2.6f, -0.95f),
                                      new Vector3(-0.6f, 1.0f, -1.0f), new Vector3(0.6f, 1.0f, 1.0f) })
                nozzles.Add(Jet(p));
            dust = Particles(Vector3.zero, new Color(0.62f, 0.4f, 0.26f), 160f, 0.12f);   // dust blown off the suit
            var dustMain = dust.main;
            dustMain.gravityModifier = 0.35f;
            dustMain.startSpeed = new ParticleSystem.MinMaxCurve(1.5f, 4f);
            var dustShape = dust.shape;
            dustShape.radius = 0.35f;
            mist = Particles(new Vector3(0f, 1.9f, 0f), new Color(0.92f, 0.94f, 0.97f), 50f, 0.9f);   // air rushing in/out
            var mistMain = mist.main;
            mistMain.startSpeed = new ParticleSystem.MinMaxCurve(0.3f, 1.2f);
            mistMain.startLifetime = 1.4f;
            vent = Particles(new Vector3(1.6f, 2.9f, 0f), new Color(0.9f, 0.92f, 0.95f), 60f, 0.6f);
            var doc = FindFirstObjectByType<UIDocument>();
            if (doc != null) hud = doc.rootVisualElement.Q<Label>("hud-airlock");
        }

        void Update()
        {
            var st = host != null && host.World != null ? host.World.GetStructure(id) : null;
            if (st == null) return;
            bool cycling = st.Air == AirlockState.Depressurizing || st.Air == AirlockState.Cleaning || st.Air == AirlockState.Pressurizing;
            SetLamp(outerLight, cycling ? Amber : st.Air == AirlockState.Depressurized ? Green : Red);
            SetLamp(innerLight, cycling ? Amber : st.Air == AirlockState.Pressurized ? Green : Red);
            bool cleaning = st.Air == AirlockState.Cleaning;
            foreach (var n in nozzles)
            {
                if (cleaning && player != null)   // aim each jet at the suit's chest
                    n.transform.rotation = Quaternion.LookRotation(player.position + Vector3.up * 0.3f - n.transform.position);
                Emit(n, cleaning);
            }
            if (player != null) dust.transform.position = player.position + Vector3.up * 0.2f;
            Emit(dust, cleaning && inside);
            Emit(mist, st.Air == AirlockState.Depressurizing || st.Air == AirlockState.Pressurizing);
            Emit(vent, st.Air == AirlockState.Depressurizing);
            UpdateOccupancy();
            UpdateHud(st);
        }

        void UpdateHud(Structure st)
        {
            if (hud == null) return;
            var cam = Camera.main;
            bool near = cam != null && Vector3.Distance(cam.transform.position, transform.position) < HudRange * transform.lossyScale.x / 1.6f + 4f;
            if (near) Nearest = this;
            else if (Nearest == this) Nearest = null;
            if (Nearest != this) return;
            if (!near) { hud.text = ""; return; }

            var a = host.Data.Airlock;
            float t = st.AirTimer / (float)World.TicksPerSecond;
            string text;
            switch (st.Air)
            {
                case AirlockState.Depressurizing:
                    text = Line("Despressurizando", Mathf.Lerp(BaseKPa, MarsKPa, Ease(st.AirTimer / (float)a.DepressurizeTicks)), a.DepressurizeTicks / 20f - t);
                    break;
                case AirlockState.Cleaning:
                    text = Line("Limpando a poeira do traje", MarsKPa, (a.CleanTicks + a.PressurizeTicks) / 20f - t);
                    break;
                case AirlockState.Pressurizing:
                    text = Line("Pressurizando", Mathf.Lerp(MarsKPa, BaseKPa, Ease(st.AirTimer / (float)a.PressurizeTicks)), a.PressurizeTicks / 20f - t);
                    break;
                case AirlockState.Depressurized:
                    text = $"Câmara de ar · pressão de Marte ({MarsKPa:0.0} kPa) · porta externa liberada";
                    break;
                default:
                    text = $"Câmara de ar · pressurizada ({BaseKPa:0} kPa) · escotilha interna liberada";
                    break;
            }
            hud.text = text;
        }

        // Tells the simulation when the local player enters/leaves the chamber (it closes an empty airlock after 10 s).
        void UpdateOccupancy()
        {
            if (player == null) return;
            Vector3 p = transform.InverseTransformPoint(player.position);   // model units (holder scale removed)
            bool now = p.x > -1.5f && p.x < 1.5f && Mathf.Abs(p.z) < 1.3f && p.y > -0.5f && p.y < 3.5f;
            if (now == inside) return;
            inside = now;
            host.Apply(Command.SetAirlockOccupant(id, host.LocalPlayerId, inside));
        }

        static string Line(string stage, float kPa, float secondsLeft) =>
            $"Câmara de ar · {stage} · {kPa:0.0} kPa · {Mathf.Max(0f, secondsLeft):0} s";

        static float Ease(float t) => Mathf.Clamp01(t) * Mathf.Clamp01(t) * (3f - 2f * Mathf.Clamp01(t));

        void OnDestroy()
        {
            if (Nearest == this) { Nearest = null; if (hud != null) hud.text = ""; }
        }

        // ---------------------------------------------------------------- parts

        Material Lamp(Vector3 local)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            Destroy(go.GetComponent<Collider>());
            go.name = "AirlockLight";
            go.transform.SetParent(transform, false);
            go.transform.localPosition = local;
            go.transform.localScale = new Vector3(0.18f, 0.06f, 0.06f);
            var r = go.GetComponent<MeshRenderer>();
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            var m = new Material(Shader.Find("Universal Render Pipeline/Unlit"));
            r.sharedMaterial = m;
            return m;
        }

        static void SetLamp(Material m, Color c)
        {
            float pulse = c == Amber ? 0.6f + 0.4f * Mathf.Sin(Time.time * 8f) : 1f;
            m.SetColor("_BaseColor", c * pulse);
        }

        Transform BuildPanel(Vector3 local)
        {
            var panel = GameObject.CreatePrimitive(PrimitiveType.Cube);
            panel.name = "AirlockPanel";
            panel.transform.SetParent(transform, false);
            panel.transform.localPosition = local;
            panel.transform.localScale = new Vector3(0.38f, 0.28f, 0.05f);
            var m = new Material(Shader.Find("Universal Render Pipeline/Lit"));
            m.SetColor("_BaseColor", new Color(0.12f, 0.16f, 0.2f));
            m.EnableKeyword("_EMISSION");
            m.SetColor("_EmissionColor", new Color(0.15f, 0.55f, 0.75f));
            panel.GetComponent<MeshRenderer>().sharedMaterial = m;
            return panel.transform;
        }

        // Fast white streaks in a narrow cone (an air knife).
        ParticleSystem Jet(Vector3 local)
        {
            var ps = Particles(local, new Color(0.95f, 0.97f, 1f), 220f, 0.06f);
            var main = ps.main;
            main.startSpeed = new ParticleSystem.MinMaxCurve(9f, 14f);
            main.startLifetime = 0.22f;
            var shape = ps.shape;
            shape.shapeType = ParticleSystemShapeType.Cone;
            shape.angle = 7f;
            shape.radius = 0.04f;
            var r = ps.GetComponent<ParticleSystemRenderer>();
            r.renderMode = ParticleSystemRenderMode.Stretch;
            r.lengthScale = 4f;
            r.velocityScale = 0.04f;
            var housing = GameObject.CreatePrimitive(PrimitiveType.Cylinder);   // the nozzle itself
            Destroy(housing.GetComponent<Collider>());
            housing.transform.SetParent(transform, false);
            housing.transform.localPosition = local;
            housing.transform.localScale = new Vector3(0.08f, 0.05f, 0.08f);
            housing.GetComponent<MeshRenderer>().material.SetColor("_BaseColor", new Color(0.3f, 0.32f, 0.35f));
            return ps;
        }

        ParticleSystem Particles(Vector3 local, Color color, float rate, float size)
        {
            var go = new GameObject("AirlockParticles");
            go.transform.SetParent(transform, false);
            go.transform.localPosition = local;
            var ps = go.AddComponent<ParticleSystem>();
            ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            var main = ps.main;
            main.playOnAwake = false;
            main.startLifetime = 0.8f;
            main.startSpeed = new ParticleSystem.MinMaxCurve(1.5f, 3.5f);
            main.startSize = new ParticleSystem.MinMaxCurve(size * 0.4f, size);
            main.startColor = new Color(color.r, color.g, color.b, 0.35f);
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.maxParticles = 400;
            var emission = ps.emission;
            emission.rateOverTime = rate;
            var shape = ps.shape;
            shape.shapeType = ParticleSystemShapeType.Sphere;
            shape.radius = 0.6f;
            var renderer = go.GetComponent<ParticleSystemRenderer>();
            var mat = new Material(Shader.Find("Universal Render Pipeline/Particles/Unlit"));
            mat.SetFloat("_Surface", 1f);
            mat.SetColor("_BaseColor", Color.white);
            renderer.sharedMaterial = mat;
            return ps;
        }

        static void Emit(ParticleSystem ps, bool on)
        {
            if (on && !ps.isEmitting) ps.Play();
            else if (!on && ps.isEmitting) ps.Stop(true, ParticleSystemStopBehavior.StopEmitting);
        }
    }
}
