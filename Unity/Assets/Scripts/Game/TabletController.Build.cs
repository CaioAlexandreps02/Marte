using System.Collections.Generic;
using System.Linq;
using UnityEngine.UIElements;

namespace Marte.Game
{
    using Marte.Simulation;

    // Construção (D20): categories and cards from Data/buildings.json (file order), each with a picture of the model
    // (Resources/BuildThumbs/<model>.png, rendered in Blender). Costs turn amber when the inventory doesn't have enough.
    // Clicking a card closes the PAD and starts BuildMode with it right away (Caio 11/12, D24). Fabricador queue:
    // TabletController.Fabricator.cs.
    public partial class TabletController
    {
        VisualElement buildCategories, buildingGrid;
        Label catalogHeading;
        readonly Dictionary<string, Button> categoryButtons = new Dictionary<string, Button>();
        string buildCategory;

        void SetupBuild()
        {
            buildCategories = root.Q("build-categories");
            buildingGrid = root.Q("building-grid");
            catalogHeading = root.Q<Label>("catalog-heading");
            SetupFabricator();

            foreach (var category in host.Data.Catalog.Select(b => b.Category).Distinct())
            {
                var button = new Button(() => SelectCategory(category));
                button.AddToClassList("control");
                button.AddToClassList("build-category");
                Text(category, "control-text", button);
                buildCategories.Add(button);
                categoryButtons[category] = button;
            }
            SelectCategory(host.Data.Catalog.Count > 0 ? host.Data.Catalog[0].Category : "");
        }

        void SelectCategory(string category)
        {
            buildCategory = category;
            foreach (var pair in categoryButtons) pair.Value.EnableInClassList("build-category--active", pair.Key == category);
            RefreshBuild();
        }

        void RefreshBuild()
        {
            catalogHeading.text = buildCategory;
            buildingGrid.Clear();
            var inventory = host.LocalPlayer.Inventory;
            foreach (var b in host.Data.Catalog.Where(b => b.Category == buildCategory))
            {
                var card = Element("building", buildingGrid);
                bool analyzed = host.World.Unlocked(b.Id);   // D41: some pieces need their material analyzed first
                card.EnableInClassList("building--locked", b.Locked || !analyzed);
                var thumb = b.Model == "" ? null : UnityEngine.Resources.Load<UnityEngine.Texture2D>("BuildThumbs/" + b.Model);
                if (thumb != null) Element("building-thumb", card).style.backgroundImage = new StyleBackground(thumb);
                else Glyph(b.Icon, card);
                Text(b.Name, "building-name", card);
                var costs = Element("costs", card);
                costs.pickingMode = PickingMode.Ignore;
                foreach (var cost in b.Cost)
                {
                    int item = host.Data.ItemIndex(cost.Key);
                    var row = Element("cost", costs);
                    row.pickingMode = PickingMode.Ignore;
                    row.EnableInClassList("cost--missing", Inventory.CountOf(inventory, item) < cost.Value);
                    Element("item-icon item--" + cost.Key, row).pickingMode = PickingMode.Ignore;
                    Text("×" + cost.Value, "cost-text", row);
                }
                if (b.Locked) Text("requer pesquisa", "building-locked", card);
                else if (!analyzed) Text("analise " + host.Data.Items[host.Data.ItemIndex(host.Data.Collection.UnlockedBy[b.Id])].Name.ToLowerInvariant(), "building-locked", card);
                var building = b;
                card.RegisterCallback<ClickEvent>(_ => StartBuilding(building));
            }
        }

        void StartBuilding(BuildingDef building)
        {
            if (building.Locked && !host.World.FreeBuild) { ShowToast("Requer pesquisa (F3 = construção livre)"); return; }
            if (!host.World.Unlocked(building.Id) && !host.World.FreeBuild)
            { ShowToast("Analise o material com o laser (botão direito) para liberar"); return; }
            if (building.Model == "") { ShowToast("Ainda sem modelo 3D"); return; }
            if (buildMode == null) { ShowToast("Modo construção indisponível"); return; }
            SetOpen(false);
            buildMode.Begin(building);
        }
    }
}
