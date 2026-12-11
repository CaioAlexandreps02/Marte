using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace Marte.Game
{
    using Marte.Simulation;

    // Mapa (D20): relief image (Images/mapa.png = reference km x 0–31, z 0–25, north up, 40 px/km), playable boundary,
    // landmarks from JezeroWorldInfo (same data as the 3D markers), the live player arrow and the satellite's 2×2 km
    // sectors (scan state lives in the simulation: ScanSector, one at a time + queue), the deposits found so far
    // (iron after its sector is scanned, Martian soil always) and the destination (right click → Waypoint on the HUD).
    // Mouse wheel zooms at the cursor, drag pans, click selects.
    public partial class TabletController
    {
        const float MapWidthPx = 1240f, MapHeightPx = 1000f, PxPerKm = 40f;
        const float MaxZoomFactor = 5f;

        [Tooltip("Reference frame (edits, sectors, map image) minus the Unity map frame, in metres: " +
                 "minus metadata.json → referencia.desloc. Today the map starts 3 km east of the reference.")]
        [SerializeField] Vector2 referenceOffsetMeters = new Vector2(3000f, 0f);

        static readonly Dictionary<string, (string glyph, string label)> Cartography = new Dictionary<string, (string, string)>
        {
            ["mesa"] = ("mesa", "Mesa"), ["real"] = ("pin", "Local real"), ["historia"] = ("history", "História"),
            ["recurso"] = ("ore", "Recurso"), ["formacao"] = ("formation", "Formação"), ["mirante"] = ("lookout", "Mirante"),
            ["base"] = ("base", "Base"), ["caverna"] = ("cave", "Caverna (só com o scanner de mão)"),
        };

        sealed class MapMarker
        {
            public VisualElement Element;
            public Vector2Int Sector;
            public bool AlwaysVisible;
            public ResourceNode Node;   // deposit marker: visible when the simulation says it is discovered
        }

        VisualElement mapTarget;

        Marte.World.JezeroWorldInfo worldInfo;
        VisualElement mapViewport, mapContent, mapOverlay, mapPlayer, scanProgress, scanFill, mapLegend;
        Label mapZoom, sectorCount, sectorName, sectorRange, sectorStatus, mapCoords;
        Button scanButton;
        readonly List<MapMarker> mapMarkers = new List<MapMarker>();
        readonly List<Vector2> playableArea = new List<Vector2>();   // content px
        Vector2Int selectedSector;
        float zoom = 1f, minZoom = 1f;
        Vector2 pan;
        bool mapFitted, panMoved, wasScanning, mapHover;
        int panPointer = -1;
        Vector2 panLast;

        void SetupMap()
        {
            var sat = host.Data.Satellite;
            selectedSector = new Vector2Int(sat.BaseSector[0], sat.BaseSector[1]);
            worldInfo = Resources.Load<Marte.World.JezeroWorldInfo>("Terrain/JezeroWorldInfo");
            mapViewport = root.Q("map-viewport");
            mapContent = root.Q("map-content");
            mapOverlay = root.Q("map-overlay");
            mapPlayer = root.Q("map-player");
            mapZoom = root.Q<Label>("map-zoom");
            sectorCount = root.Q<Label>("sector-count");
            sectorName = root.Q<Label>("sector-name");
            sectorRange = root.Q<Label>("sector-range");
            sectorStatus = root.Q<Label>("sector-status");
            scanProgress = root.Q("scan-progress");
            scanFill = root.Q("scan-progress-fill");
            scanButton = root.Q<Button>("scan-sector");
            mapCoords = root.Q<Label>("map-coords");
            mapLegend = root.Q("map-legend");
            mapLegend.style.display = DisplayStyle.None;
            root.Q<Button>("map-legend-toggle").clicked += () =>
                mapLegend.style.display = mapLegend.resolvedStyle.display == DisplayStyle.None ? DisplayStyle.Flex : DisplayStyle.None;
            scanButton.clicked += () =>
            {
                int index = selectedSector.y * host.Data.Satellite.Columns + selectedSector.x;
                bool queued = host.World.ScanningSector == index || IndexOf(host.World.ScanQueue, index) >= 0;
                Send(queued ? Command.CancelScan(selectedSector.x, selectedSector.y) : Command.ScanSector(selectedSector.x, selectedSector.y));
            };

            var legend = root.Q("legend-items");
            foreach (var entry in Cartography.Values)
            {
                var item = Element("legend-item", legend);
                Glyph(entry.glyph, item);
                Text(entry.label, "", item);
            }
            var you = Element("legend-item", legend);
            Glyph("player", you);
            Text("Você", "", you);
            var iron = Element("legend-item legend-deposit legend-deposit--iron", legend);
            Glyph("ore", iron);
            Text("Depósito de ferro (satélite)", "", iron);
            var soil = Element("legend-item legend-deposit legend-deposit--soil", legend);
            Glyph("ore", soil);
            Text("Solo marciano (sempre visível)", "", soil);
            var basalt = Element("legend-item legend-deposit legend-deposit--basalt", legend);
            Glyph("ore", basalt);
            Text("Basalto (sempre visível)", "", basalt);
            var target = Element("legend-item", legend);
            Glyph("pin", target);
            Text("Destino (botão direito)", "", target);

            if (worldInfo == null) Debug.LogWarning("[Marte] Resources/Terrain/JezeroWorldInfo not found: map without landmarks/boundary.");
            else
            {
                if (worldInfo.playableArea != null)
                    foreach (var p in worldInfo.playableArea) playableArea.Add(KmToContent(TrueToReferenceKm(p.x, p.y)));
                if (worldInfo.landmarks != null)
                    foreach (var l in worldInfo.landmarks) AddMapMarker(l, sat);
                foreach (var node in host.World.Nodes) AddDepositMarker(node);
            }
            mapTarget = Element("map-marker map-target", root.Q("map-markers"));
            mapTarget.pickingMode = PickingMode.Ignore;
            Glyph("pin", mapTarget);
            mapTarget.style.display = DisplayStyle.None;

            mapOverlay.generateVisualContent += DrawMapOverlay;
            mapViewport.RegisterCallback<GeometryChangedEvent>(_ => FitMap());
            mapViewport.RegisterCallback<WheelEvent>(OnMapWheel);
            mapViewport.RegisterCallback<PointerDownEvent>(OnMapPointerDown);
            mapViewport.RegisterCallback<PointerMoveEvent>(OnMapPointerMove);
            mapViewport.RegisterCallback<PointerUpEvent>(OnMapPointerUp);
            mapViewport.RegisterCallback<PointerCaptureOutEvent>(_ => panPointer = -1);
            mapViewport.RegisterCallback<PointerEnterEvent>(_ => mapHover = true);
            mapViewport.RegisterCallback<PointerLeaveEvent>(_ => { mapHover = false; ShowPlayerCoords(); });
        }

        void AddMapMarker(Marte.World.Landmark l, SatelliteDef sat)
        {
            // Caves are never seen from orbit (D18: hand scanner, later); the start point is the player arrow.
            if (l.type == "caverna" || !string.IsNullOrEmpty(l.cave) || l.type == "inicio") return;
            Vector2 km = TrueToReferenceKm(l.position.x, l.position.z);
            Vector2 px = KmToContent(km);
            var marker = Element("map-marker marker--" + l.type, root.Q("map-markers"));
            marker.style.left = px.x - 16f;
            marker.style.top = px.y - 16f;
            Glyph(Cartography.TryGetValue(l.type, out var c) ? c.glyph : "pin", marker);
            string title = (l.number > 0 ? l.number + ". " : "") + l.name;
            string body = l.description;
            marker.RegisterCallback<PointerEnterEvent>(evt => { if (panPointer < 0) ShowTooltip(title, body, evt.position); });
            marker.RegisterCallback<PointerLeaveEvent>(_ => HideTooltip());
            mapMarkers.Add(new MapMarker
            {
                Element = marker,
                Sector = new Vector2Int(Mathf.FloorToInt(km.x / sat.SectorKm), Mathf.FloorToInt(km.y / sat.SectorKm)),
                AlwaysVisible = l.type == "base",
            });
        }

        void AddDepositMarker(ResourceNode node)
        {
            Vector3 p = SimGrid.CellCenter(node.X, node.Y);
            Vector2 px = KmToContent(TrueToReferenceKm(p.x, p.z));
            string kind = node.Item == "martian_soil" ? "soil" : node.Item == "basalt" ? "basalt" : "iron";
            var marker = Element("map-marker map-deposit map-deposit--" + kind, root.Q("map-markers"));
            marker.style.left = px.x - 11f;
            marker.style.top = px.y - 11f;
            Glyph("ore", marker);
            var item = host.Data.Items[host.Data.ItemIndex(node.Item)];
            marker.RegisterCallback<PointerEnterEvent>(evt =>
            {
                if (panPointer >= 0) return;
                ShowTooltip($"{item.Name} · teor {GradeName(node.Grade)}", $"{DistanceText(p)} de você\nBotão direito: marcar destino", evt.position);
            });
            marker.RegisterCallback<PointerLeaveEvent>(_ => HideTooltip());
            marker.RegisterCallback<PointerDownEvent>(evt =>
            {
                if (evt.button != 1) return;
                ToggleWaypoint(p);
                evt.StopPropagation();
            });
            mapMarkers.Add(new MapMarker { Element = marker, Node = node });
        }

        static string GradeName(Grade g) => g == Grade.High ? "alto" : g == Grade.Low ? "baixo" : "médio";

        string DistanceText(Vector3 truePosition)
        {
            if (playerController == null) return "";
            Vector3 me = Marte.World.FloatingOrigin.ToTrueWorld(playerController.transform.position);
            float d = new Vector2(truePosition.x - me.x, truePosition.z - me.z).magnitude;
            return d >= 1000f ? $"{d / 1000f:0.0} km" : $"{d:0} m";
        }

        /// <summary>Marks the spot as destination; the same spot again clears it.</summary>
        void ToggleWaypoint(Vector3 truePosition)
        {
            if (waypoint == null) return;
            if (waypoint.HasTarget && new Vector2(waypoint.Target.x - truePosition.x, waypoint.Target.z - truePosition.z).magnitude < 30f)
                waypoint.Clear();
            else waypoint.Set(truePosition);
            RefreshMap();
        }

        // Reference km → true position (inverse of TrueToReferenceKm).
        Vector3 ReferenceKmToTrue(Vector2 km) => worldInfo == null ? Vector3.zero : new Vector3(
            km.x * 1000f - worldInfo.HalfX - referenceOffsetMeters.x, 0f, km.y * 1000f - worldInfo.HalfZ - referenceOffsetMeters.y);

        // ---- Coordinates ----

        Vector2 TrueToReferenceKm(float x, float z) => worldInfo == null ? Vector2.zero : new Vector2(
            (x + worldInfo.HalfX + referenceOffsetMeters.x) / 1000f,
            (z + worldInfo.HalfZ + referenceOffsetMeters.y) / 1000f);

        static Vector2 KmToContent(Vector2 km) => new Vector2(km.x * PxPerKm, MapHeightPx - km.y * PxPerKm);
        static Vector2 ContentToKm(Vector2 c) => new Vector2(c.x / PxPerKm, (MapHeightPx - c.y) / PxPerKm);
        Vector2 ViewportToContent(Vector2 local) => (local - pan) / zoom;

        static string Km(float v) => v.ToString("0.##").Replace('.', ',');

        void ShowCoords(Vector2 km) => mapCoords.text = $"X {Km(km.x)} km · Z {Km(km.y)} km";

        void ShowPlayerCoords()
        {
            if (playerController == null || worldInfo == null) return;
            Vector3 t = Marte.World.FloatingOrigin.ToTrueWorld(playerController.transform.position);
            ShowCoords(TrueToReferenceKm(t.x, t.z));
        }

        // ---- State ----

        void RefreshMap()
        {
            var world = host.World;
            var sat = host.Data.Satellite;
            int x = selectedSector.x, z = selectedSector.y;
            int index = z * sat.Columns + x;
            bool known = world.IsSectorScanned(x, z);
            bool running = world.ScanningSector == index;
            bool busy = world.ScanningSector >= 0;
            int queuePos = IndexOf(world.ScanQueue, index);
            bool queueFull = world.ScanQueue.Count >= sat.MaxQueue;

            sectorCount.text = $"{world.ScannedSectorCount}/{sat.Columns * sat.Rows} setores varridos";
            sectorName.text = $"Setor {(char)('A' + x)}{z + 1}";
            float east = Mathf.Min((x + 1) * sat.SectorKm, MapWidthPx / PxPerKm), north = Mathf.Min((z + 1) * sat.SectorKm, MapHeightPx / PxPerKm);
            sectorRange.text = $"X {x * sat.SectorKm}–{Km(east)} · Z {z * sat.SectorKm}–{Km(north)} km";
            sectorStatus.text = known ? "Varredura concluída" : running ? "Varredura em andamento…"
                : queuePos >= 0 ? $"Na fila do satélite ({queuePos + 1}º)"
                : busy ? (queueFull ? "Fila do satélite cheia" : "Satélite ocupado: entra na fila") : "Aguardando varredura";
            scanProgress.style.display = running ? DisplayStyle.Flex : DisplayStyle.None;
            scanFill.style.width = Length.Percent(running ? 100f * world.ScanProgress / sat.ScanTicks : 0f);
            bool cancel = running || queuePos >= 0;
            scanButton.Q<Label>().text = cancel ? "Cancelar varredura" : busy ? "Pôr na fila" : "Varrer setor";
            scanButton.SetEnabled(!known && (cancel || !busy || !queueFull));

            foreach (var m in mapMarkers)
            {
                bool visible = m.Node != null ? world.IsDiscovered(m.Node)
                    : m.AlwaysVisible || world.IsSectorScanned(m.Sector.x, m.Sector.y);
                m.Element.style.display = visible ? DisplayStyle.Flex : DisplayStyle.None;
            }
            bool hasTarget = waypoint != null && waypoint.HasTarget;
            mapTarget.style.display = hasTarget ? DisplayStyle.Flex : DisplayStyle.None;
            if (hasTarget)
            {
                Vector2 t = KmToContent(TrueToReferenceKm(waypoint.Target.x, waypoint.Target.z));
                mapTarget.style.left = t.x - 16f;
                mapTarget.style.top = t.y - 16f;
            }
            mapOverlay.MarkDirtyRepaint();
            wasScanning = busy;
        }

        void TickMap()
        {
            if (host.World.ScanningSector >= 0 || wasScanning) RefreshMap();
        }

        static int IndexOf(IReadOnlyList<int> list, int value)
        {
            for (int i = 0; i < list.Count; i++) if (list[i] == value) return i;
            return -1;
        }

        void UpdatePlayerOnMap()
        {
            if (playerController == null || worldInfo == null) return;
            Vector3 t = Marte.World.FloatingOrigin.ToTrueWorld(playerController.transform.position);
            Vector2 px = KmToContent(TrueToReferenceKm(t.x, t.z));
            mapPlayer.style.left = px.x - 15f;
            mapPlayer.style.top = px.y - 15f;
            mapPlayer.style.rotate = new Rotate(new Angle(playerController.transform.eulerAngles.y, AngleUnit.Degree));
            if (!mapHover) ShowCoords(TrueToReferenceKm(t.x, t.z));
        }

        // ---- View: fit, zoom, pan ----

        void FitMap()
        {
            var size = mapViewport.contentRect.size;
            if (size.x <= 0f || size.y <= 0f) return;
            float fit = Mathf.Min(size.x / MapWidthPx, size.y / MapHeightPx);
            if (!mapFitted)
            {
                zoom = fit;
                pan = new Vector2((size.x - MapWidthPx * fit) / 2f, (size.y - MapHeightPx * fit) / 2f);
                mapFitted = true;
            }
            else zoom *= fit / minZoom;   // keep the same relative zoom when the viewport is resized
            minZoom = fit;
            ApplyMapTransform();
        }

        void ApplyMapTransform()
        {
            zoom = Mathf.Clamp(zoom, minZoom, minZoom * MaxZoomFactor);
            var view = mapViewport.contentRect.size;
            pan.x = ClampPan(pan.x, MapWidthPx * zoom, view.x);
            pan.y = ClampPan(pan.y, MapHeightPx * zoom, view.y);
            mapContent.style.translate = new Translate(pan.x, pan.y);
            mapContent.style.scale = new Scale(new Vector3(zoom, zoom, 1f));
            var counter = new Scale(new Vector3(1f / zoom, 1f / zoom, 1f));   // markers keep their screen size
            foreach (var m in mapMarkers) m.Element.style.scale = counter;
            mapPlayer.style.scale = counter;
            if (mapTarget != null) mapTarget.style.scale = counter;
            mapZoom.text = Km(zoom / minZoom) + "×";
            mapOverlay.MarkDirtyRepaint();
        }

        static float ClampPan(float t, float size, float view) =>
            size + 110f <= view ? (view - size) / 2f : Mathf.Clamp(t, view - size - 55f, 55f);

        void OnMapWheel(WheelEvent evt)
        {
            Vector2 m = mapViewport.WorldToLocal(evt.mousePosition);
            Vector2 c = ViewportToContent(m);
            zoom = Mathf.Clamp(zoom * (evt.delta.y < 0f ? 1.23f : 1f / 1.23f), minZoom, minZoom * MaxZoomFactor);
            pan = m - c * zoom;
            ApplyMapTransform();
            HideTooltip();
            evt.StopPropagation();
        }

        void OnMapPointerDown(PointerDownEvent evt)
        {
            if (evt.button == 1)
            {
                ToggleWaypoint(ReferenceKmToTrue(ContentToKm(ViewportToContent(mapViewport.WorldToLocal(evt.position)))));
                return;
            }
            if (evt.button != 0) return;
            panPointer = evt.pointerId;
            panLast = evt.position;
            panMoved = false;
            mapViewport.CapturePointer(evt.pointerId);
        }

        void OnMapPointerMove(PointerMoveEvent evt)
        {
            Vector2 local = mapViewport.WorldToLocal(evt.position);
            ShowCoords(ContentToKm(ViewportToContent(local)));
            if (evt.pointerId != panPointer) return;
            Vector2 delta = (Vector2)evt.position - panLast;
            if (!panMoved && delta.sqrMagnitude < 16f) return;
            panMoved = true;
            HideTooltip();
            pan += delta;
            panLast = evt.position;
            ApplyMapTransform();
        }

        void OnMapPointerUp(PointerUpEvent evt)
        {
            if (evt.pointerId != panPointer) return;
            panPointer = -1;
            if (mapViewport.HasPointerCapture(evt.pointerId)) mapViewport.ReleasePointer(evt.pointerId);
            if (panMoved) return;
            var sat = host.Data.Satellite;
            Vector2 km = ContentToKm(ViewportToContent(mapViewport.WorldToLocal(evt.position)));
            int x = Mathf.FloorToInt(km.x / sat.SectorKm), z = Mathf.FloorToInt(km.y / sat.SectorKm);
            if (x < 0 || x >= sat.Columns || z < 0 || z >= sat.Rows) return;
            selectedSector = new Vector2Int(x, z);
            RefreshMap();
        }

        // ---- Drawing (content px; strokes divided by zoom so they keep their screen width) ----

        void DrawMapOverlay(MeshGenerationContext ctx)
        {
            var world = host.World;
            var sat = host.Data.Satellite;
            var p = ctx.painter2D;
            float s = sat.SectorKm * PxPerKm;
            float pulse = 0.25f + 0.2f * Mathf.Sin(Time.realtimeSinceStartup * 6f);

            for (int z = 0; z < sat.Rows; z++)
                for (int x = 0; x < sat.Columns; x++)
                {
                    bool selected = x == selectedSector.x && z == selectedSector.y;
                    p.fillColor = world.ScanningSector == z * sat.Columns + x ? new Color(0.3f, 0.85f, 0.98f, pulse)
                        : IndexOf(world.ScanQueue, z * sat.Columns + x) >= 0 ? new Color(1f, 0.76f, 0.28f, 0.22f)
                        : !world.IsSectorScanned(x, z) ? new Color(0.03f, 0.06f, 0.09f, 0.55f)
                        : new Color(0.25f, 0.85f, 1f, selected ? 0.17f : 0.07f);
                    p.BeginPath();
                    AddRect(p, SectorRect(x, z, s));
                    p.Fill();
                }

            // Outside the playable area: darker (rect minus polygon).
            if (playableArea.Count >= 3)
            {
                p.fillColor = new Color(0.03f, 0.06f, 0.09f, 0.37f);
                p.BeginPath();
                AddRect(p, new Rect(0f, 0f, MapWidthPx, MapHeightPx));
                p.MoveTo(playableArea[0]);
                for (int i = 1; i < playableArea.Count; i++) p.LineTo(playableArea[i]);
                p.ClosePath();
                p.Fill(FillRule.OddEven);
            }

            p.strokeColor = new Color(0.76f, 0.92f, 0.96f, 0.3f);
            p.lineWidth = 0.8f / zoom;
            for (int x = 0; x <= sat.Columns; x++)
            {
                float px = Mathf.Min(x * s, MapWidthPx);
                p.BeginPath(); p.MoveTo(new Vector2(px, 0f)); p.LineTo(new Vector2(px, MapHeightPx)); p.Stroke();
            }
            for (int z = 0; z <= sat.Rows; z++)
            {
                float py = Mathf.Max(MapHeightPx - z * s, 0f);
                p.BeginPath(); p.MoveTo(new Vector2(0f, py)); p.LineTo(new Vector2(MapWidthPx, py)); p.Stroke();
            }

            if (playableArea.Count >= 3)
            {
                p.strokeColor = new Color(0.63f, 0.91f, 0.96f, 0.86f);
                p.lineWidth = 1.5f / zoom;
                DashedLoop(p, playableArea, 6f / zoom, 5f / zoom);
            }

            p.strokeColor = new Color(0.69f, 0.97f, 1f, 1f);
            p.lineWidth = 2f / zoom;
            p.BeginPath();
            AddRect(p, SectorRect(selectedSector.x, selectedSector.y, s));
            p.Stroke();
        }

        static Rect SectorRect(int x, int z, float s)
        {
            float left = x * s, top = Mathf.Max(MapHeightPx - (z + 1) * s, 0f);
            float right = Mathf.Min(left + s, MapWidthPx), bottom = MapHeightPx - z * s;
            return Rect.MinMaxRect(left, top, right, bottom);
        }

        static void AddRect(Painter2D p, Rect r)
        {
            p.MoveTo(new Vector2(r.xMin, r.yMin));
            p.LineTo(new Vector2(r.xMax, r.yMin));
            p.LineTo(new Vector2(r.xMax, r.yMax));
            p.LineTo(new Vector2(r.xMin, r.yMax));
            p.ClosePath();
        }

        static void DashedLoop(Painter2D p, List<Vector2> points, float on, float off)
        {
            bool draw = true;
            float left = on;
            for (int i = 0; i < points.Count; i++)
            {
                Vector2 a = points[i], b = points[(i + 1) % points.Count];
                float length = Vector2.Distance(a, b), t = 0f;
                if (length <= 0f) continue;
                Vector2 dir = (b - a) / length;
                while (t < length)
                {
                    float step = Mathf.Min(left, length - t);
                    if (draw) { p.BeginPath(); p.MoveTo(a + dir * t); p.LineTo(a + dir * (t + step)); p.Stroke(); }
                    t += step;
                    left -= step;
                    if (left <= 0f) { draw = !draw; left = draw ? on : off; }
                }
            }
        }
    }
}
