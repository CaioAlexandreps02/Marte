using System.IO;
using NUnit.Framework;

namespace Marte.Simulation.Tests
{
    // Câmara de ar (D21): nunca as duas portas abertas; ciclo de despressurizar / limpar a poeira + pressurizar.
    public class AirlockTests
    {
        static readonly GameData Data = GameData.Load(Path.Combine(TestContext.CurrentContext.TestDirectory, "Data"));
        static AirlockDef A => Data.Airlock;

        static (World w, int id) NewAirlock()
        {
            var w = new World(Data, new ResourceNode[0]);
            return (w, w.Apply(Command.SpawnStructure("airlock", 0, 0, 0, 0)).EntityId);
        }

        static void Run(World w, int ticks) { for (int i = 0; i < ticks; i++) w.Tick(); }

        [Test]
        public void StartsPressurized_InnerOpensRightAway()
        {
            var (w, id) = NewAirlock();
            var st = w.GetStructure(id)!;
            Assert.That((st.Air, st.OuterOpen, st.InnerOpen), Is.EqualTo((AirlockState.Pressurized, false, false)));
            Assert.That(w.Apply(Command.OperateDoor(id, Command.InnerDoor)).Ok);
            Assert.That(st.InnerOpen);
            w.Apply(Command.OperateDoor(id, Command.InnerDoor));
            Assert.That(st.InnerOpen, Is.False, "pedir de novo fecha");
        }

        [Test]
        public void GoingOut_ClosesInner_Depressurizes_ThenOpensOuter()
        {
            var (w, id) = NewAirlock();
            var st = w.GetStructure(id)!;
            w.Apply(Command.OperateDoor(id, Command.InnerDoor));
            w.Apply(Command.OperateDoor(id, Command.OuterDoor));
            Assert.That((st.InnerOpen, st.OuterOpen, st.Air), Is.EqualTo((false, false, AirlockState.Depressurizing)));
            Run(w, A.DepressurizeTicks - 1);
            Assert.That(st.OuterOpen, Is.False);
            w.Tick();
            Assert.That((st.Air, st.OuterOpen, st.InnerOpen), Is.EqualTo((AirlockState.Depressurized, true, false)));
        }

        [Test]
        public void ComingIn_CleansDust_Pressurizes_ThenOpensInner()
        {
            var (w, id) = NewAirlock();
            var st = w.GetStructure(id)!;
            w.Apply(Command.OperateDoor(id, Command.OuterDoor));
            Run(w, A.DepressurizeTicks);
            w.Apply(Command.OperateDoor(id, Command.InnerDoor));
            Assert.That((st.OuterOpen, st.Air), Is.EqualTo((false, AirlockState.Cleaning)));
            Run(w, A.CleanTicks);
            Assert.That(st.Air, Is.EqualTo(AirlockState.Pressurizing));
            Run(w, A.PressurizeTicks);
            Assert.That((st.Air, st.InnerOpen, st.OuterOpen), Is.EqualTo((AirlockState.Pressurized, true, false)));
        }

        [Test]
        public void NeverBothOpen_EvenWithRequestsMidCycle()
        {
            var (w, id) = NewAirlock();
            var st = w.GetStructure(id)!;
            w.Apply(Command.SetAirlockOccupant(id, w.Apply(Command.AddPlayer()).EntityId, true));   // alguém dentro: não fecha sozinha
            w.Apply(Command.OperateDoor(id, Command.OuterDoor));
            for (int t = 0; t < A.DepressurizeTicks * 4; t++)
            {
                if (t == 20) w.Apply(Command.OperateDoor(id, Command.InnerDoor));   // muda de ideia no meio
                w.Tick();
                Assert.That(st.OuterOpen && st.InnerOpen, Is.False, $"tick {t}");
            }
            Assert.That((st.Air, st.InnerOpen), Is.EqualTo((AirlockState.Pressurized, true)), "cicla de volta e abre a pedida");
        }

        [Test]
        public void SomeoneInside_ClosingTheDoor_StartsTheCycle_AndOpensTheOtherDoor()
        {
            var (w, id) = NewAirlock();
            int p = w.Apply(Command.AddPlayer()).EntityId;
            var st = w.GetStructure(id)!;
            w.Apply(Command.OperateDoor(id, Command.InnerDoor));          // abre do módulo: não cicla
            Run(w, 5);
            Assert.That((st.Air, st.InnerOpen), Is.EqualTo((AirlockState.Pressurized, true)));
            w.Apply(Command.SetAirlockOccupant(id, p, true));             // entra
            w.Apply(Command.OperateDoor(id, Command.InnerDoor));          // fecha atrás de si
            Assert.That(st.Air, Is.EqualTo(AirlockState.Depressurizing), "começa sozinho");
            Run(w, A.DepressurizeTicks);
            Assert.That((st.OuterOpen, st.InnerOpen), Is.EqualTo((true, false)), "abre a porta externa sem pedir");
            // Volta: fecha a externa com alguém dentro → limpa, pressuriza e abre a interna.
            w.Apply(Command.OperateDoor(id, Command.OuterDoor));
            Assert.That(st.Air, Is.EqualTo(AirlockState.Cleaning));
            Run(w, A.CleanTicks + A.PressurizeTicks);
            Assert.That((st.InnerOpen, st.OuterOpen), Is.EqualTo((true, false)));
        }

        [Test]
        public void EmptyForAutoCloseTicks_ClosesTheOpenDoor_ButNotWithSomeoneInside()
        {
            var (w, id) = NewAirlock();
            int p = w.Apply(Command.AddPlayer()).EntityId;
            var st = w.GetStructure(id)!;
            w.Apply(Command.OperateDoor(id, Command.InnerDoor));
            w.Apply(Command.SetAirlockOccupant(id, p, true));
            Run(w, A.AutoCloseTicks * 2);
            Assert.That(st.InnerOpen, "com alguém dentro não fecha");
            w.Apply(Command.SetAirlockOccupant(id, p, false));
            Run(w, A.AutoCloseTicks - 1);
            Assert.That(st.InnerOpen);
            w.Tick();
            Assert.That(st.InnerOpen, Is.False, "vazia por 10 s: fecha");
        }

        [Test]
        public void Panel_CyclesWithBothDoorsClosed_AndSaves()
        {
            var (w, id) = NewAirlock();
            var st = w.GetStructure(id)!;
            w.Apply(Command.OperateDoor(id, Command.InnerDoor));
            Assert.That(w.Apply(Command.CycleAirlock(id)).Ok);
            Assert.That((st.InnerOpen, st.Air), Is.EqualTo((false, AirlockState.Depressurizing)));
            Assert.That(w.Apply(Command.CycleAirlock(id)).Reason, Is.EqualTo("airlock_cycling"));
            Run(w, 10);
            var json = w.Save();
            var loaded = World.Load(Data, json);
            Assert.That(loaded.Save(), Is.EqualTo(json));
            Run(w, A.DepressurizeTicks); Run(loaded, A.DepressurizeTicks);
            Assert.That(loaded.Save(), Is.EqualTo(w.Save()));
            Assert.That(w.Apply(Command.OperateDoor(w.Apply(Command.SpawnStructure("hub_x", 0, 0, 0, 0)).EntityId, 0)).Reason, Is.EqualTo("not_an_airlock"));
        }
    }
}
