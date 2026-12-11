using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace Marte.Game
{
    using Marte.Simulation;

    // Traje (D20): suit silhouette with 6 equipment sockets and status bars. Cargo 1/2 are real simulation state
    // (EquipCargoModule / UnequipCargoModule); the other sockets show the fixed starting gear from Data/suit.json.
    public partial class TabletController
    {
        sealed class Gear
        {
            public string Label, Icon, Name, Effect;
            public int Socket = -1;      // cargo socket index, -1 = fixed equipment
            public bool Left;
            public Vector2 Anchor;       // point on the suit image, in the prototype's SVG units (320 × 505)
            public VisualElement Card;
            public Label Sub;
        }

        sealed class Readout
        {
            public VisualElement Root, Fill;
            public Label Value;
        }

        readonly List<Gear> gear = new List<Gear>();
        VisualElement schematic, suitImage;
        Readout oxygen, energy, cargo;

        void SetupSuit()
        {
            var suit = host.Data.Suit;
            schematic = root.Q("schematic");
            suitImage = root.Q("suit-image");
            gear.Add(new Gear { Label = "Capacete", Icon = "helmet", Name = suit.Helmet, Effect = "Atenua o brilho direto do Sol.", Left = true, Anchor = new Vector2(122, 59) });
            gear.Add(new Gear { Label = "Tanque de O₂", Icon = "tank", Name = suit.Tank, Effect = "Guarda o oxigênio do traje.", Left = true, Anchor = new Vector2(99, 173) });
            gear.Add(new Gear { Label = "Carga 1", Icon = "cargo", Socket = 0, Left = true, Anchor = new Vector2(109, 238) });
            gear.Add(new Gear { Label = "Bateria", Icon = "battery", Name = suit.Battery, Effect = "Alimenta os sistemas do traje.", Anchor = new Vector2(192, 141) });
            gear.Add(new Gear { Label = "Ferramenta", Icon = "laser", Name = suit.Tool, Effect = "Fragmenta a rocha e suga os fragmentos.", Anchor = new Vector2(271, 236) });
            gear.Add(new Gear { Label = "Carga 2", Icon = "cargo", Socket = 1, Anchor = new Vector2(211, 248) });

            foreach (var g in gear)
            {
                if (g.Socket >= host.Data.Player.CargoModuleSockets) continue;
                var card = Element("equipment", root.Q(g.Left ? "gear-left" : "gear-right"));
                var box = Element("gear-icon", card);
                box.pickingMode = PickingMode.Ignore;
                Glyph(g.Icon, box);
                var texts = Element("gear-texts", card);
                texts.pickingMode = PickingMode.Ignore;
                Text(g.Label, "gear-name", texts);
                g.Sub = Text(g.Name, "gear-sub", texts);
                g.Card = card;
                var current = g;
                card.RegisterCallback<PointerEnterEvent>(evt => ShowGearTooltip(current, evt.position));
                card.RegisterCallback<PointerMoveEvent>(evt => MoveTooltip(evt.position));
                card.RegisterCallback<PointerLeaveEvent>(_ => HideTooltip());
                if (g.Socket >= 0)
                {
                    card.AddToClassList("equipment--clickable");
                    card.RegisterCallback<ClickEvent>(_ => ToggleCargoModule(current.Socket));
                }
            }
            schematic.generateVisualContent += DrawWires;
            schematic.RegisterCallback<GeometryChangedEvent>(_ => schematic.MarkDirtyRepaint());

            var body = root.Q("status-body");
            oxygen = AddReadout(body, "air", "O₂");
            energy = AddReadout(body, "energy", "Energia");
            cargo = AddReadout(body, "cargo", "Carga");
            // ponytail: radiation bar (only during solar storms) skipped until storms exist (Fatia 3).
        }

        static Readout AddReadout(VisualElement parent, string icon, string name)
        {
            var r = new Readout { Root = Element("readout", parent) };
            var label = Element("readout-label", r.Root);
            Glyph(icon, label);
            Text(name, "readout-name", label);
            r.Value = Text("", "readout-value", label);
            r.Fill = Element("meter-fill", Element("meter", r.Root));
            return r;
        }

        static void SetReadout(Readout r, string value, float fraction)
        {
            fraction = Mathf.Clamp01(fraction);
            r.Value.text = value;
            r.Fill.style.width = Length.Percent(fraction * 100f);
            r.Root.EnableInClassList("readout--caution", fraction < 0.25f && fraction >= 0.1f);
            r.Root.EnableInClassList("readout--critical", fraction < 0.1f);
        }

        void RefreshSuit()
        {
            var p = host.LocalPlayer;
            int extra = host.Data.Player.CargoModuleSlots;
            foreach (var g in gear)
            {
                if (g.Socket < 0 || g.Card == null) continue;
                bool equipped = g.Socket < p.CargoModules.Length && p.CargoModules[g.Socket];
                g.Name = equipped ? host.Data.Items[host.Data.CargoModuleItem].Name : "vazio";
                g.Effect = equipped ? $"+{extra} espaços no inventário. Clique para tirar (a última fileira precisa estar vazia)."
                                    : $"Aceita um módulo de carga (+{extra} espaços). Clique para encaixar um do inventário.";
                g.Sub.text = equipped ? $"{g.Name} — +{extra} espaços" : $"vazio — +{extra} espaços";
                g.Card.EnableInClassList("equipment--empty", !equipped);
            }

            // ponytail: O₂ is an example value from Data/suit.json until the suit's oxygen is simulated; energy is real.
            var suit = host.Data.Suit;
            SetReadout(oxygen, $"{suit.OxygenMinutes} min", suit.OxygenMaxMinutes > 0 ? (float)suit.OxygenMinutes / suit.OxygenMaxMinutes : 0f);
            float charge = (float)host.World.SuitCharge01(p);
            SetReadout(energy, p.SuitDock >= 0 ? $"{charge * 100:0}% (na estação)" : $"{charge * 100:0}%", charge);
            int used = 0;
            foreach (var s in p.Inventory) if (!s.Empty) used++;
            SetReadout(cargo, $"{used}/{p.Inventory.Length}", (float)used / p.Inventory.Length);
            cargo.Root.RemoveFromClassList("readout--caution");   // a full bag isn't an alert
            cargo.Root.RemoveFromClassList("readout--critical");
            schematic.MarkDirtyRepaint();
        }

        void ShowGearTooltip(Gear g, Vector2 position) => ShowTooltip($"{g.Label} · {g.Name}", g.Effect, position);

        void ToggleCargoModule(int socket)
        {
            var p = host.LocalPlayer;
            var command = p.CargoModules[socket]
                ? Command.UnequipCargoModule(host.LocalPlayerId, socket)
                : Command.EquipCargoModule(host.LocalPlayerId, socket);
            if (Send(command)) HideTooltip();
        }

        // Lines from each card to its point on the suit, drawn under the cards and the image.
        void DrawWires(MeshGenerationContext ctx)
        {
            Rect r = suitImage.contentRect;
            if (r.width <= 0f || r.height <= 0f) return;
            float scale = Mathf.Min(r.width / 320f, r.height / 505f);
            var origin = new Vector2(r.x + (r.width - 320f * scale) / 2f, r.y + (r.height - 505f * scale) / 2f);
            var painter = ctx.painter2D;
            painter.strokeColor = new Color(0.33f, 0.54f, 0.61f, 1f);
            painter.lineWidth = 1f;
            foreach (var g in gear)
            {
                if (g.Card == null) continue;
                Vector2 anchor = suitImage.ChangeCoordinatesTo(schematic, origin + g.Anchor * scale);
                var size = g.Card.layout.size;
                Vector2 edge = g.Card.ChangeCoordinatesTo(schematic, new Vector2(g.Left ? size.x : 0f, size.y / 2f));
                painter.BeginPath();
                painter.MoveTo(edge);
                painter.LineTo(edge + new Vector2(g.Left ? 50f : -50f, 0f));
                painter.LineTo(anchor);
                painter.Stroke();
            }
        }
    }
}
