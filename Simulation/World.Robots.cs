namespace Marte.Simulation
{
    // Robôs com bateria (D34, Caio 11/12/2026): gastam trabalhando onde foram postos; com a carga em lowPercent vão
    // sozinhos ao poste de recarga (ou garagem) mais perto, recarregam na fração de energia que o poste recebe e voltam.
    // ponytail: andam em linha reta, sem desviar de nada; caminho de verdade quando os robôs tiverem tarefas (D29).
    public sealed partial class World
    {
        void StepRobot(Structure st, RobotDef rd)
        {
            if (st.Robot == RobotMode.Work) { st.HomeX = st.X; st.HomeZ = st.Z; }   // movido pelo jogador = novo posto
            var post = st.RobotTarget >= 0 ? GetStructure(st.RobotTarget) : null;
            if (post == null && st.Robot != RobotMode.Work) { st.Robot = RobotMode.ToHome; st.RobotTarget = -1; }

            switch (st.Robot)
            {
                case RobotMode.Work:
                    st.Charge = System.Math.Max(0, st.Charge - rd.WorkW);
                    if (st.Charge * 100 > rd.Capacity * rd.LowPercent) return;
                    post = NearestCharger(st);
                    if (post == null) return;   // sem poste: trabalha até zerar e para
                    st.Robot = RobotMode.ToCharger; st.RobotTarget = post.Id;
                    return;
                case RobotMode.ToCharger:
                    st.Charge = System.Math.Max(0, st.Charge - rd.WorkW);
                    if (st.Charge > 0 && MoveTowards(st, post!.X, post.Z, rd.SpeedMm, rd.ChargeRangeMm)) st.Robot = RobotMode.Charging;
                    return;
                case RobotMode.Charging:
                    st.Charge = System.Math.Min(rd.Capacity, st.Charge + (long)rd.ChargeW * post!.Power / 1000);
                    if (st.Charge >= rd.Capacity) { st.Robot = RobotMode.ToHome; st.RobotTarget = -1; }
                    return;
                case RobotMode.ToHome:
                    if (MoveTowards(st, st.HomeX, st.HomeZ, rd.SpeedMm, 0)) st.Robot = RobotMode.Work;
                    return;
            }
        }

        /// <summary>Robô sem carga: parado no caminho ou no trabalho.</summary>
        public bool RobotOutOfCharge(Structure st) => Data.Power.RobotById.ContainsKey(st.Def) && st.Charge <= 0;

        Structure? NearestCharger(Structure st)
        {
            Structure? best = null;
            long bestD = long.MaxValue;
            foreach (var p in s.Structures)
            {
                if (p.Def != "charging_post" && p.Def != "garage") continue;
                long dx = p.X - st.X, dz = p.Z - st.Z, d = dx * dx + dz * dz;
                if (d < bestD) { bestD = d; best = p; }
            }
            return best;
        }

        // Anda até speed mm em linha reta; true quando chegou a até `stop` mm do alvo.
        static bool MoveTowards(Structure st, int x, int z, int speed, long stop)
        {
            long dx = x - st.X, dz = z - st.Z, dist = ISqrt(dx * dx + dz * dz);
            if (dist <= stop + speed)
            {
                if (stop == 0) { st.X = x; st.Z = z; }
                else if (dist > stop) { st.X += (int)(dx * (dist - stop) / dist); st.Z += (int)(dz * (dist - stop) / dist); }
                return true;
            }
            st.X += (int)(dx * speed / dist);
            st.Z += (int)(dz * speed / dist);
            return false;
        }

        static long ISqrt(long n)
        {
            if (n <= 0) return 0;
            long r = (long)System.Math.Sqrt(n);   // chute; os laços corrigem para o valor exato (inteiro, D5)
            while (r * r > n) r--;
            while ((r + 1) * (r + 1) <= n) r++;
            return r;
        }
    }
}
