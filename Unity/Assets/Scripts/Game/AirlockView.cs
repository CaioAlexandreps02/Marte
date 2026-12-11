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
        ParticleSystem vent, mist, dust, floorMist;
        readonly System.Collections.Generic.List<ParticleSystem> nozzles = new System.Collections.Generic.List<ParticleSystem>();
        readonly System.Collections.Generic.List<ParticleSystem> plumes = new System.Collections.Generic.List<ParticleSystem>();
        static Texture2D softTexture;
        static Material softAlpha, softAdditive;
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
            // Air shower: six nozzles in the ceiling blast down at the suit during the dust cleaning. Each jet is a fast
            // bright core (stretched streaks) inside a cone-shaped plume of air that widens and fades, plus mist that
            // hits the floor and spreads out.
            foreach (var p in new[] { new Vector3(-0.8f, 2.85f, -0.45f), new Vector3(0f, 2.9f, -0.5f), new Vector3(0.8f, 2.85f, -0.45f),
                                      new Vector3(-0.8f, 2.85f, 0.45f), new Vector3(0f, 2.9f, 0.5f), new Vector3(0.8f, 2.85f, 0.45f) })
            {
                Nozzle(transform, p);
                nozzles.Add(JetCore(transform, p));
                plumes.Add(JetPlume(transform, p));
            }
            floorMist = Soft(transform, new Vector3(0f, 0.95f, 0f), new Color(0.9f, 0.92f, 0.95f, 0.18f), 45f, 0.5f, 1.2f, 1.6f, false);
            var fmShape = floorMist.shape;
            fmShape.shapeType = ParticleSystemShapeType.Circle;
            fmShape.radius = 0.5f;
            fmShape.rotation = new Vector3(90f, 0f, 0f);
            fmShape.radiusThickness = 0f;   // starts at the rim and flows outwards along the floor
            var fmMain = floorMist.main;
            fmMain.startSpeed = new ParticleSystem.MinMaxCurve(0.8f, 1.6f);
            dust = Soft(transform, Vector3.zero, new Color(0.6f, 0.38f, 0.24f, 0.55f), 120f, 0.03f, 0.08f, 0.9f, false);   // dust blown off the suit
            var dustMain = dust.main;
            dustMain.gravityModifier = 0.5f;
            dustMain.startSpeed = new ParticleSystem.MinMaxCurve(0.6f, 2.2f);
            var dustShape = dust.shape;
            dustShape.shapeType = ParticleSystemShapeType.Sphere;
            dustShape.radius = 0.4f;
            var dustNoise = dust.noise;
            dustNoise.enabled = true;
            dustNoise.strength = 0.8f;
            dustNoise.frequency = 1.5f;
            mist = Soft(transform, new Vector3(0f, 1.9f, 0f), new Color(0.92f, 0.94f, 0.97f, 0.12f), 40f, 0.5f, 1.1f, 1.4f, false);   // air rushing in/out
            var mistMain = mist.main;
            mistMain.startSpeed = new ParticleSystem.MinMaxCurve(0.3f, 1.2f);
            mistMain.startLifetime = 1.4f;
            vent = Soft(transform, new Vector3(1.6f, 2.9f, 0f), new Color(0.9f, 0.92f, 0.95f, 0.25f), 60f, 0.2f, 0.6f, 0.9f, false);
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
            for (int i = 0; i < nozzles.Count; i++)
            {
                if (cleaning && player != null && inside)   // aim each jet at the suit (shoulders to chest)
                {
                    Vector3 aim = player.position + Vector3.up * (-0.15f + 0.2f * (i % 3)) - nozzles[i].transform.position;
                    var rot = Quaternion.LookRotation(aim);
                    nozzles[i].transform.rotation = plumes[i].transform.rotation = rot;
                }
                else nozzles[i].transform.rotation = plumes[i].transform.rotation = transform.rotation * Quaternion.Euler(90f, 0f, 0f);
                Emit(nozzles[i], cleaning);
                Emit(plumes[i], cleaning);
            }
            if (player != null && inside) floorMist.transform.position = new Vector3(player.position.x, floorMist.transform.position.y, player.position.z);
            Emit(floorMist, cleaning);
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


        // ------------------------------------------------------------------ air shower effects

        internal static void Nozzle(Transform parent, Vector3 local)
        {
            var body = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            Destroy(body.GetComponent<Collider>());
            body.name = "AirNozzle";
            body.transform.SetParent(parent, false);
            body.transform.localPosition = local + Vector3.up * 0.04f;
            body.transform.localScale = new Vector3(0.11f, 0.04f, 0.11f);
            body.GetComponent<MeshRenderer>().material.SetColor("_BaseColor", new Color(0.22f, 0.24f, 0.27f));
            var tip = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            Destroy(tip.GetComponent<Collider>());
            tip.transform.SetParent(body.transform, false);
            tip.transform.localPosition = new Vector3(0f, -1.2f, 0f);
            tip.transform.localScale = new Vector3(0.45f, 0.6f, 0.45f);
            tip.GetComponent<MeshRenderer>().material.SetColor("_BaseColor", new Color(0.55f, 0.57f, 0.6f));
        }

        // Fast bright streaks along the jet axis: what makes it read as "high-pressure air".
        internal static ParticleSystem JetCore(Transform parent, Vector3 local)
        {
            var ps = Soft(parent, local, new Color(0.85f, 0.92f, 1f, 0.35f), 300f, 0.02f, 0.045f, 0.14f, true);
            var main = ps.main;
            main.startSpeed = new ParticleSystem.MinMaxCurve(11f, 16f);
            var shape = ps.shape;
            shape.shapeType = ParticleSystemShapeType.Cone;
            shape.angle = 4f;
            shape.radius = 0.015f;
            var r = ps.GetComponent<ParticleSystemRenderer>();
            r.renderMode = ParticleSystemRenderMode.Stretch;
            r.lengthScale = 1f;
            r.velocityScale = 0.022f;
            var col = ps.colorOverLifetime;
            col.enabled = true;
            col.color = Fade(0.9f, 0.1f);
            return ps;
        }

        // The plume: soft puffs leaving the nozzle in a cone that widen and fade — the visible "shape" of the jet.
        internal static ParticleSystem JetPlume(Transform parent, Vector3 local)
        {
            var ps = Soft(parent, local, new Color(0.92f, 0.95f, 1f, 0.3f), 140f, 0.06f, 0.1f, 0.42f, false);
            var main = ps.main;
            main.startSpeed = new ParticleSystem.MinMaxCurve(5f, 7.5f);
            var shape = ps.shape;
            shape.shapeType = ParticleSystemShapeType.Cone;
            shape.angle = 9f;
            shape.radius = 0.02f;
            var size = ps.sizeOverLifetime;
            size.enabled = true;
            size.size = new ParticleSystem.MinMaxCurve(1f, new AnimationCurve(new Keyframe(0f, 0.6f), new Keyframe(1f, 6f)));
            var vel = ps.limitVelocityOverLifetime;   // the air slows down as it spreads
            vel.enabled = true;
            vel.limit = 1.5f;
            vel.dampen = 0.12f;
            var col = ps.colorOverLifetime;
            col.enabled = true;
            col.color = Fade(0.8f, 0.0f);
            var noise = ps.noise;
            noise.enabled = true;
            noise.strength = 0.4f;
            noise.frequency = 2f;
            return ps;
        }

        static ParticleSystem.MinMaxGradient Fade(float start, float end)
        {
            var g = new Gradient();
            g.SetKeys(new[] { new GradientColorKey(Color.white, 0f), new GradientColorKey(Color.white, 1f) },
                      new[] { new GradientAlphaKey(0f, 0f), new GradientAlphaKey(start, 0.12f), new GradientAlphaKey(end, 1f) });
            return new ParticleSystem.MinMaxGradient(g);
        }

        // Particle system with a soft round sprite (no square pixels), alpha-blended or additive.
        internal static ParticleSystem Soft(Transform parent, Vector3 local, Color color, float rate, float minSize, float maxSize, float lifetime, bool additive)
        {
            var ps = Particles(parent, local, color, rate, maxSize);
            var main = ps.main;
            main.startSize = new ParticleSystem.MinMaxCurve(minSize, maxSize);
            main.startColor = color;
            main.startLifetime = new ParticleSystem.MinMaxCurve(lifetime * 0.7f, lifetime);
            main.maxParticles = 1000;
            main.scalingMode = ParticleSystemScalingMode.Hierarchy;
            ps.GetComponent<ParticleSystemRenderer>().sharedMaterial = additive ? SoftAdditive() : SoftAlpha();
            return ps;
        }

        static Texture2D SoftTexture()
        {
            if (softTexture != null) return softTexture;
            const int n = 64;
            softTexture = new Texture2D(n, n, TextureFormat.RGBA32, true) { wrapMode = TextureWrapMode.Clamp, name = "SoftParticle" };
            var px = new Color[n * n];
            for (int y = 0; y < n; y++)
                for (int x = 0; x < n; x++)
                {
                    float dx = (x + 0.5f) / n * 2f - 1f, dy = (y + 0.5f) / n * 2f - 1f;
                    float d = Mathf.Clamp01(Mathf.Sqrt(dx * dx + dy * dy));
                    float a = Mathf.Pow(1f - d, 2.2f);   // smooth falloff to the edge
                    px[y * n + x] = new Color(1f, 1f, 1f, a);
                }
            softTexture.SetPixels(px);
            softTexture.Apply(true);
            return softTexture;
        }

        static Material SoftAlpha()
        {
            if (softAlpha != null) return softAlpha;
            softAlpha = SoftMaterial(UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
            return softAlpha;
        }

        static Material SoftAdditive()
        {
            if (softAdditive != null) return softAdditive;
            softAdditive = SoftMaterial(UnityEngine.Rendering.BlendMode.One);
            softAdditive.SetFloat("_Blend", 2f);   // additive
            return softAdditive;
        }

        static Material SoftMaterial(UnityEngine.Rendering.BlendMode dst)
        {
            var m = new Material(Shader.Find("Universal Render Pipeline/Particles/Unlit"));
            m.SetFloat("_Surface", 1f);
            m.SetFloat("_Blend", 0f);
            m.SetFloat("_SrcBlend", (float)UnityEngine.Rendering.BlendMode.SrcAlpha);
            m.SetFloat("_DstBlend", (float)dst);
            m.SetFloat("_ZWrite", 0f);
            m.SetFloat("_SoftParticlesEnabled", 1f);
            m.SetVector("_SoftParticleFadeParams", new Vector4(0f, 0.6f, 0f, 0f));
            m.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
            m.EnableKeyword("_SOFTPARTICLES_ON");
            m.SetTexture("_BaseMap", SoftTexture());
            m.SetColor("_BaseColor", Color.white);
            m.renderQueue = (int)UnityEngine.Rendering.RenderQueue.Transparent;
            return m;
        }

        static ParticleSystem Particles(Transform parent, Vector3 local, Color color, float rate, float size)
        {
            var go = new GameObject("AirlockParticles");
            go.transform.SetParent(parent, false);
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
            main.cullingMode = ParticleSystemCullingMode.AlwaysSimulate;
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

        internal static void Emit(ParticleSystem ps, bool on)
        {
            if (on && !ps.isEmitting) ps.Play();
            else if (!on && ps.isEmitting) ps.Stop(true, ParticleSystemStopBehavior.StopEmitting);
        }
    }
}
