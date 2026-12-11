using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace Marte.Game
{
    using Marte.Simulation;

    // Driving a vehicle (D32): every wheeled vehicle in Data/vehicles.json. On foot next to the driver's side: [E] plays
    // the astronaut's Enter clip (open rover / cab, animacoes_astronauta.py) and pins the hips to the Driver empty;
    // [E] again (slow) plays Exit and leaves the player standing beside it. The garage uses the same Board(). Arcade physics on a Rigidbody: one raycast spring per wheel, Mars gravity applied only
    // to the rover (0.38 g, the global Physics.gravity is untouched), tyre grip limited by load (light drift).
    // Third-person camera behind and above (mouse orbits, swings back when accelerating), V = first person in the seat.
    // The simulation owns the battery (Data/vehicles.json): SetVehicleMotor while accelerating, MoveStructure every
    // few seconds and when parking, so charging at a charging_post and the saved position live there (D5).
    // Parked = kinematic (stays exactly where the simulation has it, and the garage can move it).
    // D39: hard hits send DamageVehicle (health 0 = no drive, fixed at the garage's mechanic bench); on foot behind the
    // rear, [E] opens the trunk (VehiclePanel).
    public class RoverView : MonoBehaviour
    {
        // ---- tuning (presentation only; battery and top speed come from Data/vehicles.json)
        const float MarsGravity = 3.73f;        // 0.38 g
        const float Mass = 800f;                // kg
        const float RestLength = 0.3f;          // suspension compression at rest (m); full travel = 2×
        const float DampingRatio = 0.35f;
        const float DriveAccel = 2.5f;          // m/s² at full throttle
        const float BrakeAccel = 5f;            // m/s²
        const float Grip = 0.9f;                // tyre friction coefficient (force ≤ Grip × load)
        const float LateralStiffness = 0.6f;    // share of the sideways slip removed per physics step (lower = more drift)
        const float RollingResistance = 0.15f;  // coasting slowdown (1/s)
        const float MaxSteer = 28f, MinSteer = 10f, SteerRate = 90f;   // deg; MinSteer at top speed; deg/s
        const float ReverseFactor = 0.4f;       // reverse top speed = 40 % of forward
        const float EnterRange = 3f, ExitMaxSpeed = 1.5f, ApproachSeconds = 0.4f;
        const float TrunkRange = 2.2f, TrunkClearance = 0.6f;   // D39: on foot behind the rear → [E] Porta-malas
        const float CrashCooldown = 0.5f;                       // one crash = one damage, not one per contact
        public const string BrokenText = "Veículo danificado — leve à garagem";
        const float SeatEye = 0.75f;            // eye above the Driver empty (seat)
        const float CamDistance = 7.5f, CamHeight = 1.8f, CamYawSmooth = 0.25f, MouseSensitivity = 0.1f, RecenterDelay = 1.2f;
        // Astronaut vehicle clips (ferramentas/blender/animacoes_astronauta.py — keep in sync): seated, the hips are at
        // the clip origin, HipAboveSeat above the Driver empty (= seat surface). Standing, they start/end at OpenStand /
        // CabStand (seat frame: x right, y up, z forward): on the driver's side (left), feet on the ground of the clip's
        // reference vehicle (Driver 1.05 m / 1.75 m high). Other vehicles get the difference slid in during the clip.
        // Every Driver empty is on the left (+X in Blender); a right-hand driver would need the clips mirrored.
        const float HipAboveSeat = 0.12f, StandHipHeight = 0.93f, BesideClearance = 0.35f;
        static readonly Vector3 OpenStand = new Vector3(-1.2f, -(1.05f + HipAboveSeat) + StandHipHeight, 0f);
        static readonly Vector3 CabStand = new Vector3(-1.3f, -(1.75f + HipAboveSeat) + StandHipHeight, 0f);

        /// <summary>Clip family (FirstPersonArms.PlayEnter): 0 = open rover style, 1 = climb into a cab.</summary>
        public static int SeatKind(string def) => def == "rover_open" ? 0 : 1;   // minerador: cabine alta (Cab)
        const float SyncSeconds = 2f, SettleSeconds = 3f;

        /// <summary>A rover offering "[E] Dirigir" or being driven: the garage yields the E key and the HUD.</summary>
        public static RoverView Claimed { get; private set; }

        class Wheel
        {
            public Transform T;
            public Quaternion Rest;
            public Vector3 HubLocal;       // rest hub position (rover space)
            public Vector3 Axle, SteerAxis; // in the wheel's parent space
            public float Radius, Len = RestLength, Spin;
            public bool Front, Grounded;
            public ParticleSystem Dust;
        }

        enum State { Parked, Climbing, Driving, Settling, Riding }   // Riding = seated while the garage moves it

        SimulationHost host;
        StructureView view;
        VehicleDef def;
        Marte.Player.FirstPersonController fpc;
        CharacterController cc;
        Transform cam, driver;
        Rigidbody rb;
        BoxCollider body;
        Light headlight;
        Label hud;
        readonly List<Wheel> wheels = new List<Wheel>();
        Vector3 fwdLocal, driverLocal;
        float halfWidth, halfLength, spring, damper, maxSpeed, camDistance = CamDistance, lastCrash;

        State state;
        float throttle, steerInput, steer, settleTime, syncTime, lastMouse;
        bool handbrake, motorSent, firstPerson;
        Marte.Player.FirstPersonArms arms;   // the astronaut body: sits in the seat while driving
        Vector3 camRestPos, eyeOffset;
        Quaternion camRestRot;
        float orbitYaw, orbitPitch = 14f, camYaw, camYawVel, fpYaw, fpPitch;
        static readonly RaycastHit[] hits = new RaycastHit[16];

        Vector3 Forward => transform.TransformDirection(fwdLocal);
        Vector3 Right => Vector3.Cross(transform.up, Forward);
        float SpeedForward => Vector3.Dot(rb.linearVelocity, Forward);

        void Start()
        {
            host = FindFirstObjectByType<SimulationHost>();
            view = GetComponent<StructureView>();
            if (host == null || view == null || !host.Data.Vehicles.TryGetValue(view.Def, out def)) { enabled = false; return; }
            fpc = FindFirstObjectByType<Marte.Player.FirstPersonController>();
            if (fpc != null) cc = fpc.GetComponent<CharacterController>();
            if (fpc != null) arms = fpc.GetComponentInChildren<Marte.Player.FirstPersonArms>(true);
            cam = Camera.main != null ? Camera.main.transform : null;
            maxSpeed = def.MaxSpeedKmh / 3.6f;

            var parts = new Dictionary<string, Transform>();
            foreach (var t in GetComponentsInChildren<Transform>(true)) parts[t.name] = t;

            // Forward = rear axle → front axle (model front is −Y in Blender; measured, not assumed — see RobotView).
            Vector3 front = Vector3.zero, rear = Vector3.zero;
            int nf = 0, nr = 0;
            foreach (var pair in parts)
            {
                if (pair.Key.StartsWith("Wheel_F")) { front += pair.Value.position; nf++; }
                else if (pair.Key.StartsWith("Wheel_R")) { rear += pair.Value.position; nr++; }
            }
            if (nf == 0 || nr == 0) { enabled = false; return; }
            Vector3 forward = Vector3.ProjectOnPlane(front / nf - rear / nr, Vector3.up).normalized;
            fwdLocal = transform.InverseTransformDirection(forward);
            Vector3 right = Vector3.Cross(Vector3.up, forward);

            foreach (var pair in parts)
            {
                if (!pair.Key.StartsWith("Wheel_")) continue;
                var t = pair.Value;
                float radius = t.TryGetComponent<Renderer>(out var r) ? r.bounds.extents.y : 0.5f;
                wheels.Add(new Wheel
                {
                    T = t, Rest = t.localRotation, HubLocal = transform.InverseTransformPoint(t.position),
                    Axle = t.parent.InverseTransformDirection(right).normalized,
                    SteerAxis = t.parent.InverseTransformDirection(Vector3.up).normalized,
                    Radius = Mathf.Max(0.05f, radius), Front = pair.Key.StartsWith("Wheel_F"),
                });
            }

            driver = parts.TryGetValue("Driver", out var d) ? d : parts.TryGetValue("Seat_1", out var s1) ? s1 : null;
            driverLocal = driver != null ? transform.InverseTransformPoint(driver.position) : Vector3.up * 1.2f;

            BuildPhysics();
            BuildLights(parts);
            foreach (var w in wheels)
                if (!w.Front)
                {
                    w.Dust = AirlockView.Soft(transform, w.HubLocal, new Color(0.62f, 0.4f, 0.26f, 0.45f), 0f, 0.3f, 0.9f, 2.2f, false);
                    var main = w.Dust.main;
                    main.startSpeed = new ParticleSystem.MinMaxCurve(0.2f, 1.2f);
                    main.gravityModifier = 0.05f;   // Mars dust hangs in the air
                    var shape = w.Dust.shape;
                    shape.radius = 0.3f;
                }

            var doc = FindFirstObjectByType<UIDocument>();
            if (doc != null) hud = doc.rootVisualElement.Q<Label>("hud-vehicle");
        }

        // The structure view gave every mesh a (concave) MeshCollider; a moving Rigidbody needs convex shapes, so the
        // body becomes one box from the wheel hubs up (the wheels themselves are the raycasts).
        void BuildPhysics()
        {
            foreach (var mc in GetComponentsInChildren<MeshCollider>()) Destroy(mc);
            var b = new Bounds();
            bool first = true;
            foreach (var mf in GetComponentsInChildren<MeshFilter>())
            {
                if (mf.sharedMesh == null) continue;
                var mb = mf.sharedMesh.bounds;
                for (int i = 0; i < 8; i++)
                {
                    var corner = mb.center + Vector3.Scale(mb.extents, new Vector3((i & 1) == 0 ? -1 : 1, (i & 2) == 0 ? -1 : 1, (i & 4) == 0 ? -1 : 1));
                    var p = transform.InverseTransformPoint(mf.transform.TransformPoint(corner));
                    if (first) { b = new Bounds(p, Vector3.zero); first = false; }
                    else b.Encapsulate(p);
                }
            }
            float hubY = 0f;
            foreach (var w in wheels) hubY += w.HubLocal.y / wheels.Count;
            var min = b.min;
            min.y = hubY;
            b.SetMinMax(min, b.max);
            body = gameObject.AddComponent<BoxCollider>();
            body.center = b.center;
            body.size = b.size;
            Vector3 rightLocal = transform.InverseTransformDirection(Vector3.Cross(Vector3.up, Forward));
            halfWidth = Mathf.Abs(rightLocal.x) * b.extents.x + Mathf.Abs(rightLocal.z) * b.extents.z;
            halfWidth *= transform.lossyScale.x;
            halfLength = (Mathf.Abs(fwdLocal.x) * b.extents.x + Mathf.Abs(fwdLocal.z) * b.extents.z) * transform.lossyScale.x;
            camDistance = Mathf.Max(CamDistance, b.size.magnitude * transform.lossyScale.x);   // big vehicles: farther back

            rb = gameObject.AddComponent<Rigidbody>();
            rb.mass = Mass;
            rb.useGravity = false;   // Mars gravity applied in FixedUpdate
            rb.isKinematic = true;
            rb.interpolation = RigidbodyInterpolation.Interpolate;
            rb.collisionDetectionMode = CollisionDetectionMode.ContinuousSpeculative;
            rb.angularDamping = 0.5f;
            rb.centerOfMass = new Vector3(b.center.x, hubY - 0.1f, b.center.z);   // low: hard to roll over

            int n = Mathf.Max(1, wheels.Count);
            spring = Mass * MarsGravity / (n * RestLength);
            damper = 2f * DampingRatio * Mathf.Sqrt(spring * Mass / n);
        }

        void BuildLights(Dictionary<string, Transform> parts)
        {
            Vector3 at = transform.position + Forward * 2f + Vector3.up * 1.2f;
            if (parts.TryGetValue("Headlights", out var h) && h.TryGetComponent<Renderer>(out var r)) at = r.bounds.center;
            var go = new GameObject("Headlight");
            go.transform.SetParent(transform, false);
            go.transform.SetPositionAndRotation(at, Quaternion.LookRotation(Forward, Vector3.up) * Quaternion.Euler(8f, 0f, 0f));
            headlight = go.AddComponent<Light>();
            headlight.type = LightType.Spot;
            headlight.range = 45f;
            headlight.spotAngle = 75f;
            headlight.intensity = 4f;
            headlight.color = new Color(1f, 0.97f, 0.9f);
            headlight.shadows = LightShadows.None;
            headlight.enabled = false;
        }

        void OnDestroy()
        {
            if (Claimed == this) Claimed = null;
            if (state == State.Driving || state == State.Climbing || state == State.Riding) RestorePlayer();
        }

        // ---------------------------------------------------------------- input / HUD

        void Update()
        {
            if (fpc == null) return;
            var keyboard = Keyboard.current;
            switch (state)
            {
                case State.Parked:
                case State.Settling:
                    UpdatePrompt(keyboard);
                    break;
                case State.Driving:
                    if (keyboard != null) ReadDriving(keyboard);
                    break;
            }
            if (state == State.Settling && (settleTime += Time.deltaTime) >= SettleSeconds) Park();
            if (!rb.isKinematic) AnimateWheels();
        }

        void UpdatePrompt(Keyboard keyboard)
        {
            bool free = fpc.enabled && fpc.InputEnabled && !BuildMode.IsActive;
            Vector3 door = Beside() - Vector3.up * 1.75f;   // standing spot by the driver's side
            bool near = free && Vector3.Distance(fpc.transform.position, door) < EnterRange;
            // D39: the trunk is offered behind the rear, the drive prompt by the driver's door — position separates the E.
            bool nearTrunk = free && !near && FlatDistance(fpc.transform.position, Rear()) < TrunkRange;
            var st = host.World.GetStructure(view.Id);
            bool broken = st != null && st.Health <= 0;
            if (near && (Claimed == null || Claimed == this))
            {
                Claimed = this;
                SetHud(broken ? $"[E] Entrar no {Name} · {BrokenText}" : $"[E] Dirigir o {Name}");
                if (keyboard != null && keyboard.eKey.wasPressedThisFrame) StartCoroutine(Enter());
            }
            else if (nearTrunk && (Claimed == null || Claimed == this) && VehiclePanel.Instance != null)
            {
                Claimed = this;
                SetHud($"[E] Porta-malas do {Name}");
                if (keyboard != null && keyboard.eKey.wasPressedThisFrame) VehiclePanel.Instance.OpenTrunk(view.Id);
            }
            else if (Claimed == this)
            {
                Claimed = null;
                SetHud("");
            }
        }

        string Name => host.Data.CatalogById.TryGetValue(view.Def, out var b) ? b.Name : "veículo";

        // Ground spot just behind the rear bumper (the body box from BuildPhysics).
        Vector3 Rear() => transform.TransformPoint(body.center) - Forward * (halfLength + TrunkClearance);

        static float FlatDistance(Vector3 a, Vector3 b) => Vector2.Distance(new Vector2(a.x, a.z), new Vector2(b.x, b.z));

        // D39: a hit harder than crashMinKmh (speed along the contact normal) costs health, numbers in Data/vehicles.json.
        void OnCollisionEnter(Collision c)
        {
            if (rb == null || rb.isKinematic || def.CrashDamagePerKmh <= 0 || Time.time - lastCrash < CrashCooldown) return;
            if (c.contactCount == 0 || (fpc != null && c.collider.transform.IsChildOf(fpc.transform))) return;
            float kmh = Mathf.Abs(Vector3.Dot(c.relativeVelocity, c.GetContact(0).normal)) * 3.6f;
            if (kmh <= def.CrashMinKmh) return;
            lastCrash = Time.time;
            host.Apply(Command.DamageVehicle(view.Id, Mathf.RoundToInt((kmh - def.CrashMinKmh) * def.CrashDamagePerKmh)));
        }

        void ReadDriving(Keyboard keyboard)
        {
            var st = host.World.GetStructure(view.Id);
            if (st == null) { RestorePlayer(); state = State.Parked; return; }   // dismantled under us
            int charge = host.World.ChargePercent(st);
            bool playing = fpc.InputEnabled;   // PAD closed

            throttle = playing ? (keyboard.wKey.isPressed ? 1f : 0f) - (keyboard.sKey.isPressed ? 1f : 0f) : 0f;
            steerInput = playing ? (keyboard.dKey.isPressed ? 1f : 0f) - (keyboard.aKey.isPressed ? 1f : 0f) : 0f;
            handbrake = playing && keyboard.spaceKey.isPressed;
            float limit = Mathf.Lerp(MaxSteer, MinSteer, Mathf.Abs(SpeedForward) / maxSpeed);
            steer = Mathf.MoveTowards(steer, steerInput * limit, SteerRate * Time.deltaTime);

            // Motor on = accelerating with charge left (braking with S while rolling forward does not count).
            bool motor = st.Charge > 0 && st.Health > 0 && throttle != 0f && !handbrake && !Braking();
            if (motor != motorSent) { host.Apply(Command.SetVehicleMotor(view.Id, motor)); motorSent = motor; }
            if ((syncTime += Time.deltaTime) >= SyncSeconds) { syncTime = 0f; SendPose(); }

            if (playing)
            {
                if (keyboard.lKey.wasPressedThisFrame) headlight.enabled = !headlight.enabled;
                if (keyboard.vKey.wasPressedThisFrame) { firstPerson = !firstPerson; fpYaw = fpPitch = 0f; }
                if (keyboard.rKey.wasPressedThisFrame) Unflip();
                if (keyboard.eKey.wasPressedThisFrame && Mathf.Abs(SpeedForward) < ExitMaxSpeed) StartCoroutine(Exit());
            }

            string battery = st.Health <= 0 ? BrokenText
                : st.Charge <= 0 ? "SEM BATERIA: leve a um poste de recarga" : $"Bateria {charge}% · Vida {st.Health / 10}%";
            string speed = $"{Mathf.Abs(SpeedForward) * 3.6f:0} km/h";
            string exit = Mathf.Abs(SpeedForward) < ExitMaxSpeed ? "E sair" : "pare para sair";
            SetHud($"{Name} · {battery} · {speed}\n{exit} · V câmera · L faróis · R desvirar · Espaço freio de mão");
        }

        bool Braking() => throttle != 0f && Mathf.Abs(SpeedForward) > 0.5f && Mathf.Sign(throttle) != Mathf.Sign(SpeedForward);

        void SetHud(string text)
        {
            if (hud != null) hud.text = text;
        }

        // ---------------------------------------------------------------- physics

        void FixedUpdate()
        {
            if (rb == null || rb.isKinematic) return;
            rb.AddForce(Vector3.down * MarsGravity, ForceMode.Acceleration);

            Vector3 up = transform.up, fwd = Forward;
            float dt = Time.fixedDeltaTime, share = Mass / wheels.Count, speed = SpeedForward;
            var st = host.World.GetStructure(view.Id);
            bool charged = st != null && st.Charge > 0 && st.Health > 0;   // broken (D39) = no drive force
            bool driving = state == State.Driving;
            float maxLen = RestLength * 2f;

            foreach (var w in wheels)
            {
                Vector3 anchor = transform.TransformPoint(w.HubLocal) + up * RestLength;
                w.Grounded = Cast(anchor, -up, maxLen + w.Radius, out var hit);
                if (!w.Grounded) { w.Len = maxLen; continue; }
                w.Len = Mathf.Clamp(hit.distance - w.Radius, 0f, maxLen);

                Vector3 v = rb.GetPointVelocity(hit.point);
                float load = Mathf.Max(0f, spring * (maxLen - w.Len) - damper * Vector3.Dot(v, up));
                rb.AddForceAtPosition(up * load, anchor);

                Vector3 wf = w.Front ? Quaternion.AngleAxis(steer, up) * fwd : fwd;
                wf = Vector3.ProjectOnPlane(wf, hit.normal).normalized;
                Vector3 wr = Vector3.Cross(hit.normal, wf);
                float vLong = Vector3.Dot(v, wf), vLat = Vector3.Dot(v, wr);

                float fLong;
                if (!driving || handbrake) fLong = -vLong * share / dt;                     // locked wheels
                else if (Braking()) fLong = -Mathf.Sign(vLong) * BrakeAccel * share;
                else if (throttle != 0f && charged)
                {
                    float top = throttle > 0f ? maxSpeed : maxSpeed * ReverseFactor;
                    bool overTop = Mathf.Sign(speed) == Mathf.Sign(throttle) && Mathf.Abs(speed) >= top;
                    fLong = overTop ? 0f : throttle * DriveAccel * share;
                }
                else fLong = -vLong * RollingResistance * share;

                Vector3 tyre = wf * fLong - wr * (vLat * LateralStiffness * share / dt);
                float max = Grip * load;
                if (tyre.magnitude > max) tyre = tyre.normalized * max;   // traction circle → slides when pushed
                rb.AddForceAtPosition(tyre, hit.point);
            }
        }

        bool Cast(Vector3 from, Vector3 dir, float distance, out RaycastHit best)
        {
            best = default;
            float bestDist = float.MaxValue;
            int n = Physics.RaycastNonAlloc(from, dir, hits, distance, ~0, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < n; i++)
            {
                var c = hits[i].collider;
                if (c == body || c.transform.IsChildOf(transform) || c.transform.IsChildOf(fpc.transform)) continue;
                if (hits[i].distance < bestDist) { bestDist = hits[i].distance; best = hits[i]; }
            }
            return bestDist < float.MaxValue;
        }

        void AnimateWheels()
        {
            Vector3 up = transform.up;
            float speed = SpeedForward, dt = Time.deltaTime;
            bool rearLocked = handbrake || state != State.Driving;
            foreach (var w in wheels)
            {
                Vector3 anchor = transform.TransformPoint(w.HubLocal) + up * RestLength;
                Vector3 hub = anchor - up * w.Len;
                w.T.position = hub;
                if (!(rearLocked && !w.Front)) w.Spin = (w.Spin + speed / w.Radius * Mathf.Rad2Deg * dt) % 360f;
                w.T.localRotation = Quaternion.AngleAxis(w.Front ? steer : 0f, w.SteerAxis) * Quaternion.AngleAxis(w.Spin, w.Axle) * w.Rest;
                if (w.Dust != null)
                {
                    w.Dust.transform.position = hub - up * w.Radius * 0.8f;
                    bool on = w.Grounded && Mathf.Abs(speed) > 2f;
                    var emission = w.Dust.emission;
                    emission.rateOverTime = Mathf.Abs(speed) * 4f;
                    AirlockView.Emit(w.Dust, on);
                }
            }
        }

        // R: back on the wheels, same heading, a bit above the ground.
        void Unflip()
        {
            if (rb.linearVelocity.magnitude > 3f) return;
            float yaw = Mathf.Atan2(Forward.x, Forward.z) * Mathf.Rad2Deg - Mathf.Atan2(fwdLocal.x, fwdLocal.z) * Mathf.Rad2Deg;
            rb.position += Vector3.up * 1.5f;
            rb.rotation = Quaternion.Euler(0f, yaw, 0f);
            rb.linearVelocity = Vector3.zero;
            rb.angularVelocity = Vector3.zero;
        }

        // ---------------------------------------------------------------- simulation

        // Holder local space = true map position (StructureViews root); local yaw = heading, as StructureViews.Build sets it.
        void SendPose() => view.SendPose(host);

        void Park()
        {
            foreach (var w in wheels) if (w.Dust != null) AirlockView.Emit(w.Dust, false);
            rb.isKinematic = true;
            state = State.Parked;
            SendPose();
        }

        // ---------------------------------------------------------------- enter / exit

        IEnumerator Enter()
        {
            SetHud("");
            yield return Board(true);
            rb.isKinematic = false;
            rb.linearVelocity = Vector3.zero;
            steer = 0f;
            syncTime = 0f;
            state = State.Driving;
        }

        IEnumerator Exit()
        {
            handbrake = true;
            throttle = 0f;
            if (motorSent) { host.Apply(Command.SetVehicleMotor(view.Id, false)); motorSent = false; }
            SetHud("");
            yield return Board(false);
            settleTime = 0f;
            state = State.Settling;   // physics keeps running (wheels locked) until it comes to rest, then parks
        }

        /// <summary>Animated climb into the driver's seat (into) or out beside it, with the third-person camera. Into:
        /// ends seated (the caller keeps the player there: Driving, or HoldSeat from the garage). Out: ends with the
        /// player standing beside the vehicle and in control again.</summary>
        public IEnumerator Board(bool into)
        {
            state = State.Climbing;
            fpc.enabled = false;
            if (cc != null) cc.enabled = false;
            if (into && cam != null)
            {
                camRestPos = cam.localPosition;
                camRestRot = cam.localRotation;
                eyeOffset = Quaternion.Inverse(fpc.transform.rotation) * (cam.position - fpc.transform.position);
            }
            else if (into) eyeOffset = Vector3.up * 1.75f;
            camYaw = Mathf.Atan2(Forward.x, Forward.z) * Mathf.Rad2Deg;
            orbitYaw = 0f;
            firstPerson = false;
            if (arms != null) arms.ShowHead = true;   // third person from here on
            if (into) yield return Climb(Eye(), Beside, ApproachSeconds, 0f);   // walk up to the door

            int kind = SeatKind(view.Def);
            float seconds = arms != null ? (into ? arms.PlayEnter(kind) : arms.PlayExit(kind)) : 1.2f;
            // Difference between where the clip stands and where this vehicle's door is, in vehicle space.
            Vector3 stand = transform.InverseTransformPoint(Beside() - Vector3.up * (1.75f - StandHipHeight));
            Vector3 slide = stand - transform.InverseTransformPoint(SeatHip() + SeatRotation() * (kind == 0 ? OpenStand : CabStand));
            Vector3 from = Eye();
            for (float t = 0f; t < seconds; t += Time.deltaTime)
            {
                float k = Mathf.SmoothStep(0f, 1f, t / seconds);   // 0 standing … 1 seated (into)
                float away = into ? 1f - k : k;
                // ponytail: the slide is spread over the whole clip (smoothstep), so on vehicles far from the clip's
                // reference size the hands/feet drift off the handles; per-vehicle clips (or IK onto sockets) if it shows.
                PinBody(transform.TransformVector(slide) * away);
                PlaceEye(Vector3.Lerp(from, into ? SeatEyePos() : Beside(), k), Quaternion.LookRotation(Vector3.ProjectOnPlane(Forward, Vector3.up).normalized, Vector3.up));
                yield return null;
            }
            if (into)
            {
                PinBody(Vector3.zero);
                state = State.Riding;   // Enter switches to Driving; the garage keeps it (HoldSeat)
                yield break;
            }
            RestorePlayer();
            state = State.Parked;       // Exit switches to Settling
        }

        /// <summary>Garage ride: keeps the player seated (first person from the seat, body on the Driver).</summary>
        public void HoldSeat()
        {
            if (fpc == null) return;
            PlaceEye(SeatEyePos(), Quaternion.LookRotation(Forward, transform.up));
            if (cam != null) { cam.localPosition = camRestPos; cam.localRotation = camRestRot; }
            if (arms != null) arms.ShowHead = false;
            PinBody(Vector3.zero);
        }

        void PinBody(Vector3 offset)
        {
            if (arms != null) arms.Pin(SeatHip() + offset, SeatRotation());
        }

        Vector3 SeatHip() => transform.TransformPoint(driverLocal) + transform.up * HipAboveSeat;

        Quaternion SeatRotation() => Quaternion.LookRotation(Forward, transform.up);

        void RestorePlayer()
        {
            if (arms != null)
            {
                arms.Unpin();
                arms.Seated = false;
                arms.ShowHead = false;
            }
            if (Claimed == this) Claimed = null;
            SetHud("");
            if (motorSent && host != null && host.World.GetStructure(view.Id) != null) host.Apply(Command.SetVehicleMotor(view.Id, false));
            motorSent = false;
            if (fpc == null) return;
            // Standing beside the door, facing the vehicle (where the Exit clip ends).
            Vector3 seat = transform.TransformPoint(driverLocal);
            Vector3 inward = Vector3.ProjectOnPlane(seat - Beside(), Vector3.up);
            if (inward.sqrMagnitude < 1e-4f) inward = Vector3.forward;
            fpc.transform.rotation = Quaternion.LookRotation(inward.normalized, Vector3.up);   // FPC needs an upright body
            fpc.transform.position = Beside() - fpc.transform.rotation * eyeOffset;
            if (cam != null) { cam.localPosition = camRestPos; cam.localRotation = camRestRot; }
            if (cc != null) cc.enabled = true;
            fpc.enabled = true;
        }

        // The player's eye (not the camera: it orbits outside while boarding).
        Vector3 Eye() => fpc.transform.position + fpc.transform.rotation * eyeOffset;

        Vector3 SeatEyePos() => transform.TransformPoint(driverLocal) + transform.up * SeatEye;

        // Standing eye height next to the driver's side (just clear of the widest part, wheels included).
        Vector3 Beside()
        {
            Vector3 seat = transform.TransformPoint(driverLocal);
            float side = Mathf.Sign(Vector3.Dot(seat - transform.position, Right));
            if (side == 0f) side = -1f;
            Vector3 p = transform.position + Forward * Vector3.Dot(seat - transform.position, Forward) + Right * side * (halfWidth + BesideClearance);
            return new Vector3(p.x, transform.position.y + 1.75f, p.z);
        }

        // Moves the player's eye from `from` to target() with a little hop, turning to face the driver's door.
        IEnumerator Climb(Vector3 from, Func<Vector3> target, float seconds, float hop)
        {
            Quaternion r0 = fpc.transform.rotation;
            for (float t = 0f; t < seconds; t += Time.deltaTime)
            {
                float k = Mathf.SmoothStep(0f, 1f, t / seconds);
                PlaceEye(Vector3.Lerp(from, target(), k) + Vector3.up * Mathf.Sin(k * Mathf.PI) * hop, Quaternion.Slerp(r0, FacingDoor(), k));
                yield return null;
            }
            PlaceEye(target(), FacingDoor());
        }

        Quaternion FacingDoor()
        {
            Vector3 inward = Vector3.ProjectOnPlane(transform.TransformPoint(driverLocal) - Beside(), Vector3.up);
            return inward.sqrMagnitude > 1e-4f ? Quaternion.LookRotation(inward.normalized, Vector3.up) : fpc.transform.rotation;
        }

        void PlaceEye(Vector3 eye, Quaternion rotation)
        {
            fpc.transform.rotation = rotation;
            fpc.transform.position = eye - rotation * eyeOffset;
        }

        // ---------------------------------------------------------------- camera

        void LateUpdate()
        {
            if (fpc == null) return;
            if (state == State.Climbing) { if (cam != null) Orbit(Vector2.zero); return; }   // watch the Enter/Exit clip from outside
            if (state != State.Driving) return;
            // The body rides in the seat, tilting with the rover.
            PlaceEye(SeatEyePos(), Quaternion.LookRotation(Forward, transform.up));
            PinBody(Vector3.zero);
            if (cam == null) return;

            var mouse = Mouse.current;
            Vector2 look = mouse != null && fpc.InputEnabled && UnityEngine.Cursor.lockState == CursorLockMode.Locked
                ? mouse.delta.ReadValue() * MouseSensitivity : Vector2.zero;
            if (look.sqrMagnitude > 0.01f) lastMouse = Time.time;

            if (arms != null) arms.ShowHead = !firstPerson;
            if (firstPerson)
            {
                fpYaw = Mathf.Clamp(fpYaw + look.x, -110f, 110f);
                fpPitch = Mathf.Clamp(fpPitch - look.y, -60f, 60f);
                cam.position = SeatEyePos() + Forward * 0.15f;
                cam.rotation = Quaternion.LookRotation(Forward, transform.up) * Quaternion.Euler(fpPitch, fpYaw, 0f);
                return;
            }

            Orbit(look);
        }

        // Third-person camera behind and above; mouse orbits, swings back behind when accelerating.
        void Orbit(Vector2 look)
        {
            orbitYaw += look.x;
            orbitPitch = Mathf.Clamp(orbitPitch - look.y, -10f, 60f);
            if (throttle > 0f && SpeedForward > 1f && Time.time - lastMouse > RecenterDelay)
                orbitYaw = Mathf.MoveTowardsAngle(orbitYaw, 0f, 120f * Time.deltaTime);   // swings back behind
            float heading = Mathf.Atan2(Forward.x, Forward.z) * Mathf.Rad2Deg;
            camYaw = Mathf.SmoothDampAngle(camYaw, heading + orbitYaw, ref camYawVel, CamYawSmooth);

            // Follows the position exactly (no lag, survives FloatingOrigin shifts); smooths only the angle.
            Vector3 target = transform.position + Vector3.up * CamHeight;
            Vector3 back = Quaternion.Euler(orbitPitch, camYaw, 0f) * Vector3.back;
            float dist = camDistance;
            if (Cast(target, back, camDistance, out var hit)) dist = Mathf.Max(1f, hit.distance - 0.3f);   // don't go into the ground
            cam.position = target + back * dist;
            cam.rotation = Quaternion.LookRotation(target - cam.position, Vector3.up);
        }
    }
}
