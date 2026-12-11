using System.Collections.Generic;
using System.Linq;
using UnityEngine.UIElements;

namespace Marte.Game
{
    using Marte.Simulation;

    // Construção (D20): categories and cards from Data/buildings.json (file order). Costs turn amber when the inventory
    // doesn't have enough. "Colocar planta" closes the PAD and starts BuildMode with the chosen model (D24); the
    // Fabricador panel is static (UXML).
    public partial class TabletController
    {
        VisualElement buildCategories, buildingGrid, buildDetail;
        Label catalogHeading, buildDescription;
        Button placePlan;
        readonly Dictionary<string, Button> categoryButtons = new Dictionary<string, Button>();
        string buildCategory;
        BuildingDef selectedBuilding;

        void SetupBuild()
        {
            buildCategories = root.Q("build-categories");
            buildingGrid = root.Q("building-grid");
            buildDetail = root.Q("build-detail");
            catalogHeading = root.Q<Label>("catalog-heading");
            buildDescription = root.Q<Label>("build-description");
            placePlan = root.Q<Button>("place-plan");
            placePlan.clicked += () =>
            {
                if (selectedBuilding == null) return;
                if (selectedBuilding.Model == "") { ShowToast("Ainda sem modelo 3D"); return; }
                if (buildMode == null) { ShowToast("Modo construção indisponível"); return; }
                var building = selectedBuilding;
                SetOpen(false);
                buildMode.Begin(building);
            };
            root.Q<Button>("print-new").clicked += () => ShowToast("Em breve — pedidos ao Fabricador (D19)");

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
            selectedBuilding = null;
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
                card.EnableInClassList("building--locked", b.Locked);
                card.EnableInClassList("building--selected", b == selectedBuilding);
                Glyph(b.Icon, card);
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
                var building = b;
                card.RegisterCallback<ClickEvent>(_ => { selectedBuilding = building; RefreshBuild(); });
            }

            buildDetail.EnableInClassList("build-detail--visible", selectedBuilding != null);
            if (selectedBuilding == null) return;
            buildDescription.text = selectedBuilding.Locked ? selectedBuilding.Description
                : selectedBuilding.Description + " Você ou seus robôs podem concluir a construção.";
            placePlan.SetEnabled(!selectedBuilding.Locked && selectedBuilding.Model != "");
        }
    }
}
