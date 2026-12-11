using System.IO;
using System.Linq;
using NUnit.Framework;

namespace Marte.Simulation.Tests
{
    public class InventoryTests
    {
        static readonly GameData Data = GameData.Load(Path.Combine(TestContext.CurrentContext.TestDirectory, "Data"));
        static readonly int Ore = Data.ItemIndex("iron_ore");
        static readonly int Soil = Data.ItemIndex("martian_soil");
        static int Stack(int item) => Data.Items[item].Stack;
        static int SlotCount => Data.Player.InventorySlots;

        static (World w, int player) NewPlayer()
        {
            var w = new World(Data, new ResourceNode[0]);
            var r = w.Apply(Command.AddPlayer());
            Assert.That(r.Ok, r.Reason);
            return (w, r.EntityId);
        }

        static Slot[] Inv(World w, int player) => w.GetPlayer(player)!.Inventory;

        [Test]
        public void AddPlayer_StartsWithEmptySlotsFromData()
        {
            var (w, p) = NewPlayer();
            Assert.That(Inv(w, p).Length, Is.EqualTo(SlotCount));
            Assert.That(Inv(w, p).All(s => s.Empty));
        }

        [Test]
        public void Give_FillsStacksThenEmptySlots()
        {
            var (w, p) = NewPlayer();
            int amount = Stack(Ore) * 2 + 3;
            w.Apply(Command.GiveItems(p, Ore, amount));
            var inv = Inv(w, p);
            Assert.That(inv[0].Count, Is.EqualTo(Stack(Ore)));
            Assert.That(inv[1].Count, Is.EqualTo(Stack(Ore)));
            Assert.That(inv[2].Count, Is.EqualTo(3));

            w.Apply(Command.GiveItems(p, Ore, 1));            // completa a pilha incompleta antes de abrir espaço novo
            Assert.That(inv[2].Count, Is.EqualTo(4));
            Assert.That(inv[3].Empty);
        }

        [Test]
        public void Give_WhenFull_ReportsOnlyWhatFit()
        {
            var (w, p) = NewPlayer();
            int capacity = SlotCount * Stack(Ore);
            var r = w.Apply(Command.GiveItems(p, Ore, capacity + 10));
            Assert.That(r.Items![Ore], Is.EqualTo(capacity));
            Assert.That(Inventory.CountOf(Inv(w, p), Ore), Is.EqualTo(capacity));
        }

        [Test]
        public void MoveSlot_MergesSameItemAndSwapsDifferent()
        {
            var (w, p) = NewPlayer();
            w.Apply(Command.GiveItems(p, Ore, Stack(Ore) + 5));  // [0] = pilha cheia, [1] = 5
            w.Apply(Command.GiveItems(p, Soil, 7));          // [2] = 7 solo marciano
            var inv = Inv(w, p);

            w.Apply(Command.MoveSlot(p, 1, 0));                   // [0] já está cheia: nada muda
            Assert.That((inv[0].Count, inv[1].Count), Is.EqualTo((Stack(Ore), 5)));

            w.Apply(Command.MoveSlot(p, 1, 2));                   // itens diferentes: troca
            Assert.That((inv[1].Item, inv[1].Count, inv[2].Item, inv[2].Count), Is.EqualTo((Soil, 7, Ore, 5)));

            w.Apply(Command.MoveSlot(p, 2, 5));                   // para espaço vazio: move
            Assert.That(inv[2].Empty);
            Assert.That((inv[5].Item, inv[5].Count), Is.EqualTo((Ore, 5)));
        }

        [Test]
        public void Remove_TakesFromLastSlotsFirst()
        {
            var (w, p) = NewPlayer();
            w.Apply(Command.GiveItems(p, Ore, Stack(Ore) + 5));
            var inv = Inv(w, p);
            Assert.That(Inventory.Remove(inv, Ore, 7), Is.EqualTo(7));
            Assert.That(inv[1].Empty);
            Assert.That(inv[0].Count, Is.EqualTo(Stack(Ore) - 2));
            Assert.That(Inventory.Remove(inv, Ore, 1000), Is.EqualTo(Stack(Ore) - 2));
        }

        [Test]
        public void PlayerCommands_AreValidated()
        {
            var (w, p) = NewPlayer();
            Assert.That(w.Apply(Command.MoveSlot(999, 0, 1)).Reason, Is.EqualTo("unknown_player"));
            Assert.That(w.Apply(Command.MoveSlot(p, 0, SlotCount)).Reason, Is.EqualTo("invalid_slot"));
            Assert.That(w.Apply(Command.GiveItems(p, Data.Items.Count, 1)).Reason, Is.EqualTo("invalid_item"));
            Assert.That(w.Apply(Command.GiveItems(p, Ore, 0)).Reason, Is.EqualTo("invalid_item"));
        }

        [Test]
        public void SetHotbarSlot_ValidatesSlotAndItem_AndGoesInTheSave()
        {
            var (w, p) = NewPlayer();
            Assert.That(w.GetPlayer(p)!.Hotbar, Is.EqualTo(Enumerable.Repeat(-1, Player.HotbarSlots)), "começa vazia");
            Assert.That(w.Apply(Command.SetHotbarSlot(p, 0, Ore)).Ok);
            Assert.That(w.Apply(Command.SetHotbarSlot(p, 7, Soil)).Ok, "o item não precisa estar no inventário");
            Assert.That(w.Apply(Command.SetHotbarSlot(p, -1, Ore)).Reason, Is.EqualTo("invalid_slot"));
            Assert.That(w.Apply(Command.SetHotbarSlot(p, Player.HotbarSlots, Ore)).Reason, Is.EqualTo("invalid_slot"));
            Assert.That(w.Apply(Command.SetHotbarSlot(p, 1, Data.Items.Count)).Reason, Is.EqualTo("invalid_item"));
            Assert.That(w.Apply(Command.SetHotbarSlot(p, 1, -2)).Reason, Is.EqualTo("invalid_item"));
            Assert.That(w.Apply(Command.SetHotbarSlot(999, 1, Ore)).Reason, Is.EqualTo("unknown_player"));
            var loaded = World.Load(Data, w.Save());
            var bar = loaded.GetPlayer(p)!.Hotbar;
            Assert.That(bar[0], Is.EqualTo(Ore));
            Assert.That(bar[7], Is.EqualTo(Soil));
            Assert.That(bar.Skip(1).Take(6), Is.All.EqualTo(-1));
            Assert.That(loaded.Apply(Command.SetHotbarSlot(p, 0, -1)).Ok, "-1 tira da barra");
            Assert.That(loaded.GetPlayer(p)!.Hotbar[0], Is.EqualTo(-1));
        }

        [Test]
        public void Save_RoundTripsPlayersAndInventory()
        {
            var (w, p) = NewPlayer();
            w.Apply(Command.GiveItems(p, Ore, 12));
            w.Apply(Command.GiveItems(p, Soil, 3));
            var json = w.Save();
            var loaded = World.Load(Data, json);
            Assert.That(loaded.Save(), Is.EqualTo(json));
            Assert.That(Inventory.CountOf(loaded.GetPlayer(p)!.Inventory, Ore), Is.EqualTo(12));
        }
    }
}
