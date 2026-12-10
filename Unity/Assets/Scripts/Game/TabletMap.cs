using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace Marte.Game
{
    using Marte.Simulation;

    // "Mapa" page of the forearm tablet (D18): shaded relief of the whole map (ferramentas/terreno/mapa_tablet.py),
    // the satellite sectors over the playable area (click = queue a scan, click again = cancel), deposits found by the
    // satellite, landmarks, the player and the destination (right click). Wheel zooms, drag pans.
    // Everything on the map is positioned in % of the image, so zoom/pan only resize and move one element.
    [RequireComponent(typeof(UIDocument))]
    public class TabletMap : MonoBehaviour
    {
        [SerializeField] SimulationHost host;
        [SerializeField] Marte.World.JezeroWorldInfo world;
        [SerializeField] Transform player;
        [SerializeField] Waypoint waypoint;
        [SerializeField] Texture2D relief;
        [SerializeField] float maxZoom = 8f;

        VisualElement page, view, content;
        Label satLabel, hoverLabel;
        Label playerIcon, targetIcon;
        readonly Dictionary<(int, int), VisualElement> sectors = new Dictionary<(int, int), VisualElement>();
        readonly Dictionary<ResourceNode, Label> nodeIcons = new Dictionary<ResourceNode, Label>();
        float zoom = 1f;
        Vector2 pan;                    // content top-left inside the view (px)
        Vector2 pressPos, lastPos;
        bool pressed, dragged;
        int pressButton;
        bool built;

        float SectorMetres => host.Data.Satellite.SectorCells * SimGrid.CellSize;

        void OnEnable()
        {
            var root = GetComponent<UIDocument>().rootVisualElement;
            page = root.Q("page-mapa");
            view = root.Q("map-view");
            content = root.Q("map-content");
            satLabel = root.Q<Label>("map-sat");
            hoverLabel = root.Q<Label>("map-hover");
            if (relief != null) content.style.backgroundImage = new StyleBackground(relief);
            view.RegisterCallback<WheelEvent>(OnWheel);
            view.RegisterCallback<PointerDownEvent>(OnPointerDown);
            view.RegisterCallback<PointerMoveEvent>(OnPointerMove);
            view.RegisterCallback<PointerUpEvent>(OnPointerUp);
            view.RegisterCallback<GeometryChangedEvent>(_ => Layout());
        }

        bool Visible => page != null && page.resolvedStyle.display == DisplayStyle.Flex && page.panel != null
                        && page.worldBound.width > 0f;

        void Update()
        {
            if (host == null || host.World == null || world == null) return;
            if (!built) Build();
            if (!Visible) return;
            if (Keyboard.current != null && Keyboard.current.cKey.wasPressedThisFrame) CenterOnPlayer();
            RefreshSectors();
            RefreshNodes();
            RefreshMarkers();
            satLabel.text = SatelliteText();
        }

        // ---------------------------------------------------------------- build

        void Build()
        {
            built = true;
            // Sectors that touch the playable area (sample a 5x5 grid of points in each).
            float s = SectorMetres;
            int x0 = Mathf.FloorToInt(-world.HalfX / s), x1 = Mathf.CeilToInt(world.HalfX / s);
            int y0 = Mathf.FloorToInt(-world.HalfZ / s), y1 = Mathf.CeilToInt(world.HalfZ / s);
            for (int sx = x0; sx < x1; sx++)
                for (int sy = y0; sy < y1; sy++)
                    if (TouchesPlayableArea(sx, sy)) sectors[(sx, sy)] = CreateSector(sx, sy);

            foreach (var lm in world.landmarks)
            {
                bool isBase = lm.type == "base";
                Icon(isBase ? "⌂" : "●", isBase ? "icon-base" : "icon-landmark", lm.position);
                if (!isBase && lm.number == 0) continue;   // trail starts etc. stay as dots without names
                var label = new Label(lm.name) { pickingMode = PickingMode.Ignore };
                label.AddToClassList("map-label");
                Place(label, lm.position);
                content.Add(label);
            }
            foreach (var node in host.World.Nodes)
            {
                var icon = Icon("◆", node.Item == "iron_ore" ? "icon-iron" : "icon-soil", NodeWorld(node));
                icon.style.display = DisplayStyle.None;
                nodeIcons[node] = icon;
            }
            targetIcon = Icon("◎", "icon-target", Vector3.zero);
            playerIcon = Icon("▲", "icon-player", Vector3.zero);
            Layout();
        }

        bool TouchesPlayableArea(int sx, int sy)
        {
            float s = SectorMetres;
            for (int i = 0; i <= 4; i++)
                for (int j = 0; j <= 4; j++)
                    if (InPolygon(new Vector2((sx + i / 4f) * s, (sy + j / 4f) * s), world.playableArea)) return true;
            return false;
        }

        static bool InPolygon(Vector2 p, Vector2[] poly)
        {
            bool inside = false;
            for (int i = 0, j = poly.Length - 1; i < poly.Length; j = i++)
                if ((poly[i].y > p.y) != (poly[j].y > p.y) &&
                    p.x < (poly[j].x - poly[i].x) * (p.y - poly[i].y) / (poly[j].y - poly[i].y) + poly[i].x)
                    inside = !inside;
            return inside;
        }

        VisualElement CreateSector(int sx, int sy)
        {
            float s = SectorMetres;
            var e = new VisualElement();
            e.AddToClassList("sector");
            Vector2 a = Fraction(new Vector3(sx * s, 0f, (sy + 1) * s));   // north-west corner (top-left)
            e.style.left = Length.Percent(a.x * 100f);
            e.style.top = Length.Percent(a.y * 100f);
            e.style.width = Length.Percent(s / (world.HalfX * 2f) * 100f);
            e.style.height = Length.Percent(s / (world.HalfZ * 2f) * 100f);
            var bar = new VisualElement { name = "progress", pickingMode = PickingMode.Ignore };
            bar.AddToClassList("sector-progress");
            e.Add(bar);
            e.pickingMode = PickingMode.Ignore;   // clicks are resolved by position in OnPointerUp
            content.Add(e);
            return e;
        }

        Label Icon(string glyph, string cls, Vector3 truePosition)
        {
            var l = new Label(glyph) { pickingMode = PickingMode.Ignore };
            l.AddToClassList("map-icon");
            l.AddToClassList(cls);
            Place(l, truePosition);
            content.Add(l);
            return l;
        }

        void Place(VisualElement e, Vector3 truePosition)
        {
            Vector2 f = Fraction(truePosition);
            e.style.left = Length.Percent(f.x * 100f);
            e.style.top = Length.Percent(f.y * 100f);
        }

        // ---------------------------------------------------------------- coordinates

        /// <summary>True position -> fraction of the map image (0,0 = north-west corner, y down).</summary>
        Vector2 Fraction(Vector3 p) => new Vector2((p.x + world.HalfX) / (world.HalfX * 2f), 1f - (p.z + world.HalfZ) / (world.HalfZ * 2f));

        Vector3 FromFraction(Vector2 f) => new Vector3(f.x * world.HalfX * 2f - world.HalfX, 0f, (1f - f.y) * world.HalfZ * 2f - world.HalfZ);

        Vector3 NodeWorld(ResourceNode n) => SimGrid.CellCenter(n.X, n.Y);

        Vector3 PlayerTrue => Marte.World.FloatingOrigin.ToTrueWorld(player.position);

        /// <summary>Pointer position (panel space) -> true map position.</summary>
        Vector3 PointerWorld(Vector2 panelPosition)
        {
            Vector2 local = content.WorldToLocal(panelPosition);
            return FromFraction(new Vector2(local.x / content.layout.width, local.y / content.layout.height));
        }

        // ---------------------------------------------------------------- zoom / pan

        Vector2 BaseSize()
        {
            // Fit the whole map inside the view.
            var v = view.layout.size;
            float aspect = world.HalfX / world.HalfZ;
            return v.x / v.y > aspect ? new Vector2(v.y * aspect, v.y) : new Vector2(v.x, v.x / aspect);
        }

        void Layout()
        {
            if (float.IsNaN(view.layout.width) || view.layout.width <= 0f) return;
            Vector2 size = BaseSize() * zoom;
            Vector2 v = view.layout.size;
            // Keep the map covering the view when zoomed in, centred when it is smaller.
            pan.x = size.x <= v.x ? (v.x - size.x) / 2f : Mathf.Clamp(pan.x, v.x - size.x, 0f);
            pan.y = size.y <= v.y ? (v.y - size.y) / 2f : Mathf.Clamp(pan.y, v.y - size.y, 0f);
            content.style.width = size.x;
            content.style.height = size.y;
            content.style.left = pan.x;
            content.style.top = pan.y;
        }

        void OnWheel(WheelEvent e)
        {
            Vector2 local = view.WorldToLocal(e.mousePosition);
            Vector2 before = (local - pan) / zoom;
            zoom = Mathf.Clamp(zoom * (e.delta.y > 0 ? 1f / 1.25f : 1.25f), 1f, maxZoom);
            pan = local - before * zoom;
            Layout();
            e.StopPropagation();
        }

        void CenterOnPlayer()
        {
            zoom = Mathf.Max(zoom, 3f);
            Vector2 size = BaseSize() * zoom;
            Vector2 f = Fraction(PlayerTrue);
            pan = view.layout.size / 2f - new Vector2(f.x * size.x, f.y * size.y);
            Layout();
        }

        void OnPointerDown(PointerDownEvent e)
        {
            pressed = true; dragged = false;
            pressButton = e.button;
            pressPos = lastPos = e.position;
            view.CapturePointer(e.pointerId);
        }

        void OnPointerMove(PointerMoveEvent e)
        {
            Hover(e.position);
            if (!pressed) return;
            Vector2 p = e.position;
            if ((p - pressPos).sqrMagnitude > 25f) dragged = true;
            if (dragged)
            {
                pan += p - lastPos;
                Layout();
            }
            lastPos = p;
        }

        void OnPointerUp(PointerUpEvent e)
        {
            if (!pressed) return;
            pressed = false;
            view.ReleasePointer(e.pointerId);
            if (dragged) return;
            Vector3 at = PointerWorld(e.position);
            if (pressButton == 1) ToggleWaypoint(at);
            else if (pressButton == 0) ClickSector(at);
        }

        // ---------------------------------------------------------------- actions

        (int, int) SectorAt(Vector3 truePosition) =>
            (Mathf.FloorToInt(truePosition.x / SectorMetres), Mathf.FloorToInt(truePosition.z / SectorMetres));

        void ClickSector(Vector3 at)
        {
            var key = SectorAt(at);
            if (!sectors.ContainsKey(key)) return;
            var sat = host.World.Satellite;
            if (host.World.IsScanned(key.Item1, key.Item2)) return;
            bool queued = sat.Queue.Exists(q => q.X == key.Item1 && q.Y == key.Item2);
            host.Apply(queued ? Command.CancelScan(key.Item1, key.Item2) : Command.QueueScan(key.Item1, key.Item2));
        }

        void ToggleWaypoint(Vector3 at)
        {
            if (waypoint == null) return;
            var node = NearestDiscoveredNode(at, 14f);
            Vector3 spot = node != null ? NodeWorld(node) : at;
            if (waypoint.HasTarget && PixelDistance(waypoint.Target, spot) < 14f) waypoint.Clear();
            else waypoint.Set(spot);
        }

        ResourceNode NearestDiscoveredNode(Vector3 at, float maxPixels)
        {
            ResourceNode best = null;
            float bestD = maxPixels;
            foreach (var n in host.World.Nodes)
            {
                if (!host.World.IsDiscovered(n)) continue;
                float d = PixelDistance(NodeWorld(n), at);
                if (d < bestD) { bestD = d; best = n; }
            }
            return best;
        }

        float PixelDistance(Vector3 a, Vector3 b)
        {
            Vector2 fa = Fraction(a), fb = Fraction(b);
            return Vector2.Distance(new Vector2(fa.x * content.layout.width, fa.y * content.layout.height),
                                    new Vector2(fb.x * content.layout.width, fb.y * content.layout.height));
        }

        void Hover(Vector2 panelPosition)
        {
            Vector3 at = PointerWorld(panelPosition);
            var node = NearestDiscoveredNode(at, 12f);
            float fromPlayer = Vector2.Distance(new Vector2(at.x, at.z), new Vector2(PlayerTrue.x, PlayerTrue.z));
            if (node != null)
            {
                var item = host.Data.Items[host.Data.ItemIndex(node.Item)];
                Vector3 p = NodeWorld(node);
                float d = Vector2.Distance(new Vector2(p.x, p.z), new Vector2(PlayerTrue.x, PlayerTrue.z));
                hoverLabel.text = $"{item.Name} · teor {GradeName(node.Grade)}\n{Distance(d)} de você\nBotão direito: marcar destino";
                return;
            }
            var key = SectorAt(at);
            if (!sectors.ContainsKey(key)) { hoverLabel.text = $"Fora da área de operação\n{Distance(fromPlayer)} de você"; return; }
            string state = SectorState(key, out _);
            hoverLabel.text = $"Setor {key.Item1},{key.Item2} · {state}\n{Distance(fromPlayer)} de você";
        }

        // ---------------------------------------------------------------- refresh

        string SectorState((int, int) key, out float progress)
        {
            progress = 0f;
            if (host.World.IsScanned(key.Item1, key.Item2)) return "varrido";
            var q = host.World.Satellite.Queue;
            int i = q.FindIndex(s => s.X == key.Item1 && s.Y == key.Item2);
            if (i == 0)
            {
                progress = host.World.Satellite.Progress / (float)host.Data.Satellite.ScanTicks;
                return $"varrendo ({progress * 100f:0}%) — clique para cancelar";
            }
            if (i > 0) return $"na fila ({i + 1}º) — clique para cancelar";
            return "não varrido — clique para varrer";
        }

        void RefreshSectors()
        {
            foreach (var pair in sectors)
            {
                string state = SectorState(pair.Key, out float progress);
                var e = pair.Value;
                bool scanned = state == "varrido";
                bool scanning = state.StartsWith("varrendo");
                e.EnableInClassList("sector--unscanned", !scanned && !scanning && !state.StartsWith("na fila"));
                e.EnableInClassList("sector--queued", state.StartsWith("na fila"));
                e.EnableInClassList("sector--scanning", scanning);
                var bar = e.Q("progress");
                bar.style.display = scanning ? DisplayStyle.Flex : DisplayStyle.None;
                bar.style.width = Length.Percent(progress * 100f);
            }
        }

        void RefreshNodes()
        {
            foreach (var pair in nodeIcons)
                pair.Value.style.display = host.World.IsDiscovered(pair.Key) ? DisplayStyle.Flex : DisplayStyle.None;
        }

        void RefreshMarkers()
        {
            Place(playerIcon, PlayerTrue);
            playerIcon.style.rotate = new Rotate(new Angle(player.eulerAngles.y, AngleUnit.Degree));
            bool hasTarget = waypoint != null && waypoint.HasTarget;
            targetIcon.style.display = hasTarget ? DisplayStyle.Flex : DisplayStyle.None;
            if (hasTarget) Place(targetIcon, waypoint.Target);
        }

        string SatelliteText()
        {
            var sat = host.World.Satellite;
            int scanned = 0;
            foreach (var key in sectors.Keys) if (host.World.IsScanned(key.Item1, key.Item2)) scanned++;
            string head = $"{scanned} de {sectors.Count} setores varridos.";
            if (sat.Queue.Count == 0) return head + "\nSatélite livre: clique num setor escuro para varrer.";
            int left = host.Data.Satellite.ScanTicks - sat.Progress;
            int seconds = Mathf.CeilToInt(left / (float)Simulation.World.TicksPerSecond);
            var now = sat.Queue[0];
            return head + $"\nVarrendo setor {now.X},{now.Y}: faltam {seconds / 60}:{seconds % 60:00}" +
                   (sat.Queue.Count > 1 ? $"\n{sat.Queue.Count - 1} na fila (máx. {host.Data.Satellite.MaxQueue})" : "");
        }

        static string Distance(float m) => m >= 1000f ? $"{m / 1000f:0.0} km" : $"{m:0} m";

        static string GradeName(Grade g) => g == Grade.High ? "alto" : g == Grade.Low ? "baixo" : "médio";
    }
}
