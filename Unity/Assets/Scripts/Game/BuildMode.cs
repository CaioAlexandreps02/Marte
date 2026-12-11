using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace Marte.Game
{
    using Marte.Simulation;

    // Build mode (D24 "projetor de construção", first version): started from the PAD's "Colocar planta". A hologram of
    // the chosen model follows the crosshair on the ground, green when the inventory has the cost, red when not.
    // Mouse wheel rotates 15° (hold Alt: 1°). Modular pieces snap their connection points (Socket_A.., D21) to the
    // nearest free point of a built piece; hold Ctrl to place freely. Left click builds (PlaceStructure, pays the
    // cost) and stays in the mode; right click or Esc leaves. Outside the mode, X dismantles the aimed structure, E opens
    // the panel of an aimed machine (D36) and picks up an aimed pile on the ground. Tube ends (Socket_A/B) also snap to the
    // machines' ports (In_N/Out_N, positions from Data/buildings.json so they match what the simulation links).
    public class BuildMode : MonoBehaviour
    {
        [SerializeField] SimulationHost host;
        [SerializeField] Transform cameraTransform;
        [SerializeField] Marte.Player.FirstPersonController controller;
        [SerializeField] BuildModels models;
        [SerializeField] StructureViews structures;
        [SerializeField] float reach = 60f;
        [SerializeField] float snapDistance = 6f;
        [SerializeField] float dismantleReach = 12f;
        [SerializeField] float doorReach = 5f;

        public static bool IsActive { get; private set; }
        /// <summary>Plan being placed (null outside build mode). The suit toolbar (ToolBar, D40) remembers the last one.</summary>
        public BuildingDef Current => def;

        BuildingDef def;
        GameObject ghost;
        readonly List<Transform> ghostSockets = new List<Transform>();
        Material okMaterial, badMaterial;
        float yaw;
        Label label;
        bool ghostOk;

        void Start()
        {
            okMaterial = Hologram(new Color(0.25f, 0.85f, 1f, 0.35f));
            badMaterial = Hologram(new Color(0.9f, 0.28f, 0.3f, 0.35f));
            var doc = FindFirstObjectByType<UIDocument>();
            if (doc != null) label = doc.rootVisualElement.Q<Label>("hud-build");
        }

        /// <summary>Starts placing a catalog entry (called by the PAD after it closes).</summary>
        public void Begin(BuildingDef building)
        {
            End();
            var prefab = models != null ? models.Get(building.Model) : null;
            if (prefab == null) { Debug.LogWarning($"[Marte] No model for '{building.Id}' ({building.Model}). Run Marte/Build/Setup Build Models."); return; }
            def = building;
            ghost = new GameObject("BuildGhost");   // holder: position + yaw; the model keeps its import rotation
            Instantiate(prefab, ghost.transform, false);
            ghost.transform.localScale = Vector3.one * (float)building.Scale;
            foreach (var c in ghost.GetComponentsInChildren<Collider>()) DestroyImmediate(c);
            BuildModels.SyncPorts(ghost, building);
            foreach (var t in ghost.GetComponentsInChildren<Transform>())
                if (BuildModels.IsConnector(t.name) || BuildModels.IsPort(t.name)) ghostSockets.Add(t);
            yaw = cameraTransform.eulerAngles.y;
            IsActive = true;
        }

        public void End()
        {
            if (ghost != null) Destroy(ghost);
            ghost = null;
            def = null;
            ghostSockets.Clear();
            IsActive = false;
            SetLabel("");
        }

        void Update()
        {
            var keyboard = Keyboard.current;
            var mouse = Mouse.current;
            if (keyboard == null || mouse == null || host == null || host.World == null) return;
            bool playing = controller == null || (controller.InputEnabled && controller.enabled);   // not while driving

            if (keyboard.f3Key.wasPressedThisFrame)
            {
                host.Apply(Command.SetFreeBuild(!host.World.FreeBuild));
                flashText = host.World.FreeBuild ? "CONSTRUÇÃO LIVRE ligada (F3) — sem custo e sem pesquisa" : "Construção livre desligada (F3)";
                flashUntil = Time.time + 2.5f;
            }
            if (!IsActive)
            {
                if (playing) UpdateAim(keyboard, mouse);
                return;
            }
            if (!playing) { ghost.SetActive(false); return; }
            if (mouse.rightButton.wasPressedThisFrame || keyboard.escapeKey.wasPressedThisFrame) { End(); return; }

            float wheel = mouse.scroll.ReadValue().y;
            if (wheel != 0f) yaw += Mathf.Sign(wheel) * (keyboard.altKey.isPressed ? 1f : 15f);

            if (!Physics.Raycast(cameraTransform.position, cameraTransform.forward, out var hit, reach, ~0, QueryTriggerInteraction.Ignore))
            {
                ghost.SetActive(false);
                SetLabel($"Construindo: {def.Name} — mire no chão");
                return;
            }
            ghost.SetActive(true);
            ghost.transform.SetPositionAndRotation(hit.point, Quaternion.Euler(0f, yaw, 0f));
            bool snapped = !keyboard.ctrlKey.isPressed && Snap(hit.point);

            string missing = Missing();
            ghostOk = missing == "";
            Paint(ghostOk ? okMaterial : badMaterial);
            SetLabel($"Construindo: {def.Name}{(snapped ? " · encaixado" : "")}{(host.World.FreeBuild ? " · CONSTRUÇÃO LIVRE (F3)" : "")}" +
                     (ghostOk ? "" : $"\n{missing}") + "\n" +
                     "Clique: colocar · Roda: girar (Alt: fino) · Ctrl: sem encaixe · Botão direito/Esc: sair");

            if (mouse.leftButton.wasPressedThisFrame && ghostOk) Place();
        }

        // ---------------------------------------------------------------- placing

        void Place()
        {
            Vector3 t = Marte.World.FloatingOrigin.ToTrueWorld(ghost.transform.position);
            int yawTenths = Mathf.RoundToInt(ghost.transform.eulerAngles.y * 10f);
            host.Apply(Command.PlaceStructure(host.LocalPlayerId, def.Id,
                Mathf.RoundToInt(t.x * 1000f), Mathf.RoundToInt(t.y * 1000f), Mathf.RoundToInt(t.z * 1000f), yawTenths));
        }

        /// <summary>Empty when it can be built; otherwise what is missing ("faltam 30 Concreto, 2 Kit eletrônico").</summary>
        string Missing()
        {
            if (host.World.FreeBuild) return "";        // F3: ignores cost AND research (like the tablet)
            if (def.Locked) return "Requer pesquisa (F3: construção livre)";
            var inv = host.LocalPlayer.Inventory;
            var parts = new List<string>();
            foreach (var c in def.Cost)
            {
                int item = host.Data.ItemIndex(c.Key);
                int lack = c.Value - Inventory.CountOf(inv, item);
                if (lack > 0) parts.Add($"{lack} {host.Data.Items[item].Name}");
            }
            return parts.Count == 0 ? "" : "Faltam " + string.Join(", ", parts) + " (F2: itens de teste · F3: construção livre)";
        }

        // Turn the ghost so one of its connection points faces the nearest connection point of a built piece, then move
        // it so the two points touch. Outward direction of a point = from the piece's origin to the point (horizontal).
        bool Snap(Vector3 aim)
        {
            if (ghostSockets.Count == 0 || structures == null) return false;
            // Closest pair (connection point of the ghost, free-looking connection point of a built piece).
            Transform best = null, bestPiece = null, mine = null;
            float bestDist = snapDistance;
            bool ghostTube = IsTube(def);
            foreach (var piece in structures.Instances)
            {
                if (piece == null || (piece.transform.position - aim).sqrMagnitude > 900f) continue;   // only pieces within 30 m
                var view = piece.GetComponent<StructureView>();
                var st = view != null ? host.World.GetStructure(view.Id) : null;
                bool pieceTube = st != null && IsTube(host.Data.CatalogById[st.Def]);
                foreach (var t in piece.GetComponentsInChildren<Transform>())
                {
                    bool port = BuildModels.IsPort(t.name);
                    if (!port && !BuildModels.IsConnector(t.name)) continue;
                    foreach (var g in ghostSockets)
                    {
                        // Tubes (Caio 11/12) connect ONLY at their own fittings: a tube end takes another tube end or a
                        // machine port (In_N/Out_N) — never a foundation edge, a base module or a machine's side. Base
                        // and foundation sockets only join each other. Ports never snap to each other.
                        bool ghostPort = BuildModels.IsPort(g.name);
                        bool ghostEnd = ghostTube && !ghostPort, targetEnd = pieceTube && !port;
                        if (port && ghostPort) continue;
                        if (port || ghostPort) { if (!(port ? ghostEnd : targetEnd)) continue; }
                        else if (ghostEnd != targetEnd) continue;
                        float d = Vector3.Distance(Flat(t.position), Flat(g.position));
                        if (d < bestDist) { bestDist = d; best = t; bestPiece = piece.transform; mine = g; }
                    }
                }
            }
            if (best == null) return false;

            Vector3 targetOut = Flat(BuildModels.Outward(best, bestPiece));
            Vector3 mineOut = Flat(BuildModels.Outward(mine, ghost.transform));
            if (targetOut.sqrMagnitude < 1e-4f || mineOut.sqrMagnitude < 1e-4f) return false;
            float turn = Vector3.SignedAngle(mineOut, -targetOut, Vector3.up);
            ghost.transform.rotation = Quaternion.AngleAxis(turn, Vector3.up) * ghost.transform.rotation;
            ghost.transform.position += best.position - mine.position;
            return true;
        }

        static Vector3 Flat(Vector3 v) => new Vector3(v.x, 0f, v.z);
        static bool IsTube(BuildingDef d) => d.Machine == MachineKind.Tube || d.Machine == MachineKind.Connector;

        // ---------------------------------------------------------------- dismantling

        // Outside build mode: aiming at a door → right click opens/closes it; aiming at a structure → X dismantles it.
        void UpdateAim(Keyboard keyboard, Mouse mouse)
        {
            if (UnityEngine.Cursor.lockState != CursorLockMode.Locked) { SetLabel(""); return; }
            StructureView aimed = null;
            Door door = null;
            AirlockView panelOf = null;
            bool bench = false;   // D39: the garage's MechanicBench object (garagem.py)
            if (Physics.Raycast(cameraTransform.position, cameraTransform.forward, out var hit, dismantleReach, ~0, QueryTriggerInteraction.Ignore))
            {
                var pile = hit.collider.GetComponentInParent<DropView>();
                if (pile != null)
                {
                    SetLabel($"Pilha no chão: {pile.Summary} — E: pegar");
                    if (keyboard.eKey.wasPressedThisFrame && RoverView.Claimed == null) host.Apply(Command.PickUpDrop(host.LocalPlayerId, pile.Id));
                    return;
                }
                aimed = hit.collider.GetComponentInParent<StructureView>();
                if (hit.distance <= doorReach)
                {
                    bench = hit.collider.transform.name.StartsWith("MechanicBench");
                    door = hit.collider.GetComponent<Door>();
                    var view = hit.collider.GetComponentInParent<AirlockView>();
                    if (view != null && hit.collider.transform == view.Panel) panelOf = view;
                }
            }
            if (aimed == null) { SetLabel(""); return; }
            var st = host.World.GetStructure(aimed.Id);
            if (st == null) { SetLabel(""); return; }
            string name = host.Data.CatalogById[st.Def].Name;
            if (bench && st.Def == "garage")
            {
                SetLabel("Bancada de mecânico — E: vida dos veículos");
                if (keyboard.eKey.wasPressedThisFrame && RoverView.Claimed == null && VehiclePanel.Instance != null)
                    VehiclePanel.Instance.OpenBench(st.Id);
                return;
            }
            if (panelOf != null)
            {
                bool cycling = st.Air == AirlockState.Depressurizing || st.Air == AirlockState.Cleaning || st.Air == AirlockState.Pressurizing;
                SetLabel(cycling ? "Painel da câmara de ar — ciclo em andamento"
                    : $"Painel da câmara de ar — Botão direito: {(st.Air == AirlockState.Pressurized ? "despressurizar (sair)" : "limpar e pressurizar (entrar)")}");
                if (!cycling && mouse.rightButton.wasPressedThisFrame) host.Apply(Command.CycleAirlock(st.Id));
                return;
            }
            if (door != null)
            {
                bool blocked = !door.IsOpen && !door.CanOpen;
                bool outer = door.Index == Command.OuterDoor;
                bool ready = outer ? st.Air == AirlockState.Depressurized : st.Air == AirlockState.Pressurized;
                string which = outer ? "a porta externa" : "a escotilha";
                SetLabel(blocked ? $"{name} — escotilha para fora: encaixe a câmara de ar na base para abrir"
                    : door.IsOpen ? $"{name} — Botão direito: fechar {which}"
                    : ready ? $"{name} — Botão direito: abrir {which}"
                    : $"{name} — Botão direito: ciclar a câmara e abrir {which} ({(outer ? "despressurizar" : "limpar e pressurizar")})");
                if (mouse.rightButton.wasPressedThisFrame) door.Request();
                return;
            }
            bool panel = MachinePanel.CanOpen(host.Data, st.Def);
            SetLabel(panel ? $"{name} — E: painel · X: desmontar (o que estiver dentro cai no chão)" : $"{name} — X: desmontar (o material volta)");
            // E is shared with vehicles (RoverView.Claimed) and the garage: the rover's offer wins.
            if (panel && keyboard.eKey.wasPressedThisFrame && RoverView.Claimed == null && MachinePanel.Instance != null)
                MachinePanel.Instance.Open(st.Id);
            if (keyboard.xKey.wasPressedThisFrame) host.Apply(Command.RemoveStructure(host.LocalPlayerId, st.Id));
        }

        // ---------------------------------------------------------------- helpers

        void Paint(Material material)
        {
            foreach (var r in ghost.GetComponentsInChildren<Renderer>())
            {
                var mats = new Material[r.sharedMaterials.Length];
                for (int i = 0; i < mats.Length; i++) mats[i] = material;
                r.sharedMaterials = mats;
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            }
        }

        string flashText = "";
        float flashUntil;

        void SetLabel(string text)
        {
            if (Time.time < flashUntil) text = text == "" ? flashText : flashText + "\n" + text;
            if (label != null && label.text != text) label.text = text;
        }

        // Transparent URP Unlit material for the hologram.
        public static Material Hologram(Color color)
        {
            var m = new Material(Shader.Find("Universal Render Pipeline/Unlit"));
            m.SetFloat("_Surface", 1f);
            m.SetFloat("_Blend", 0f);
            m.SetFloat("_ZWrite", 0f);
            m.SetFloat("_SrcBlend", (float)UnityEngine.Rendering.BlendMode.SrcAlpha);
            m.SetFloat("_DstBlend", (float)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
            m.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
            m.renderQueue = (int)UnityEngine.Rendering.RenderQueue.Transparent;
            m.SetColor("_BaseColor", color);
            return m;
        }
    }
}
