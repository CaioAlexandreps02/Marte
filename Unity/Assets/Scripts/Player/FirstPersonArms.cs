using UnityEngine;

namespace Marte.Player
{
    // First-person body (D7 revised): the whole astronaut is animated under the camera, with the helmet drawn only as a
    // shadow for the local player. Arms hang naturally, so they are seen when running or looking down. Using the
    // collector raises the right hand into view (IK); opening the tablet raises the left forearm with the wrist tablet
    // (D18) in front of the eyes. The collector and the tablet screen are placeholder primitives attached to the bones.
    // Vehicles (D32): Enter_*/Exit_*/Drive_Idle states of Astronaut.controller (clips from animacoes_astronauta.py); while
    // in a vehicle the body is pinned to the seat (Pin), not to the player.
    // Runs after the vehicle views (RoverView/GarageView place the player and the pin in their LateUpdate/coroutines).
    [DefaultExecutionOrder(100)]
    [RequireComponent(typeof(Animator))]
    public class FirstPersonArms : MonoBehaviour
    {
        [SerializeField] Transform cameraTransform;
        [SerializeField] CharacterController body;
        [Tooltip("Animation playback is sped up above this speed (m/s) instead of sliding the feet.")]
        [SerializeField] float runClipSpeed = 4.4f;
        [SerializeField] Renderer head;
        [Tooltip("How far the body slides back when looking straight down, so the collar clears the view (m).")]
        [SerializeField] float lookDownShift = 0.12f;
        [Tooltip("Centre and outward normal of the tablet plate on the left forearm, in model space (measured in Blender).")]
        [SerializeField] Vector3 tabletPlate = new Vector3(-0.482f, 1.137f, 0.079f);
        [SerializeField] Vector3 tabletPlateNormal = new Vector3(-0.921f, 0.385f, -0.057f);
        [Tooltip("The head tilts down this much (degrees) to look at the raised wrist tablet.")]
        [SerializeField] float tabletLookDown = 30f;
        [Tooltip("Calibration of the vehicle clips: added to the pinned body root, in the seat frame (x right, y up, z forward).")]
        [SerializeField] Vector3 seatCalibration = Vector3.zero;

        static readonly Color SuitWhite = new Color(0.85f, 0.87f, 0.89f);    // D12 #D9DDE2
        static readonly Color SuitGrey = new Color(0.37f, 0.40f, 0.44f);     // #5E6670
        static readonly Color ColdCyan = new Color(0.25f, 0.85f, 1f);        // #40D9FF

        // IK targets in camera space.
        static readonly Vector3 AimHand = new Vector3(0.17f, -0.21f, 0.40f);
        static readonly Vector3 AimElbow = new Vector3(0.45f, -0.5f, 0.05f);
        static readonly Vector3 TabletHand = new Vector3(0.10f, -0.06f, 0.30f);
        static readonly Vector3 TabletElbow = new Vector3(-0.2f, -0.12f, 0.22f);
        // Running arm pump, in the body's look frame (eyes, player yaw, no pitch), for the right arm (x mirrored for the
        // left). The forward end of the stroke peeks into the bottom of the view.
        static readonly Vector3 PumpBack = new Vector3(0.26f, -0.50f, -0.02f);
        static readonly Vector3 PumpFront = new Vector3(0.19f, -0.25f, 0.34f);
        static readonly Vector3 PumpElbow = new Vector3(0.38f, -0.50f, -0.12f);

        Animator animator;
        Transform rightHand, leftHand, leftLowerArm;
        Vector3 plateNormalLocal, forearmAxisLocal;   // in the left lower arm's space
        // Hand frames in bone-local space: z = along the fingers, y = towards the thumb.
        Quaternion rightFrame, leftFrame;
        // Bone rotation = IK goal rotation * offset (constant per avatar); measured while IK is off.
        Quaternion rightOffset = Quaternion.identity, leftOffset = Quaternion.identity;
        Quaternion rightGoalFk, leftGoalFk;
        bool ikPassed, rightMeasured, leftMeasured, rightIk, leftIk, rightPump, leftPump;
        Transform[] rightFingers;
        Quaternion[] rightFingersRest;
        Material emitter;
        Vector3 basePosition;
        Quaternion baseRotation;
        bool pinned;
        Vector3 pinPosition;
        Quaternion pinRotation;
        Vector3 headFollow;   // body offset (player space, horizontal) that keeps the animated head under the camera
        Transform headBone;
        float lookBack;
        float aim, tablet, kick, run;

        /// <summary>Beam origin of the hand tool (world space).</summary>
        public Transform ToolTip { get; private set; }
        /// <summary>Laser put away (D41): empty hand.</summary>
        public bool ToolHidden { set { if (toolRoot != null) toolRoot.gameObject.SetActive(!value); } }
        Transform toolRoot;
        /// <summary>0 = arm down, 1 = tablet in front of the eyes. The tablet UI opens once this is high enough.</summary>
        public float TabletRaise => tablet;
        public bool Aiming { get; set; }
        public bool ShowTablet { get; set; }
        /// <summary>Small recoil jitter while the laser is firing.</summary>
        public bool Firing { get; set; }
        /// <summary>When >= 0, drives the locomotion animation instead of the real speed (tests, cutscenes).</summary>
        public float SpeedOverride { get; set; } = -1f;
        /// <summary>In a vehicle seat: Drive_Idle (the fallback when no Enter clip played). PlayEnter/PlayExit set it.</summary>
        public bool Seated
        {
            get => seated;
            set { seated = value; if (animator != null) animator.SetBool("Seated", value); }
        }
        bool seated;
        /// <summary>Draw the helmet normally (third-person vehicle camera); otherwise it only casts a shadow.</summary>
        public bool ShowHead { get; set; }

        /// <summary>Vehicle clip family: 0 = open (rover_open: Enter_Open/Exit_Open), 1 = cab (the rest, incl. rover_miner).</summary>
        public float PlayEnter(int kind) => Play("Enter", kind, true);
        public float PlayExit(int kind) => Play("Exit", kind, false);

        // Returns the clip length (s) so the caller moves the body in step with it.
        float Play(string trigger, int kind, bool seat)
        {
            if (animator == null) animator = GetComponent<Animator>();
            animator.SetInteger("VehicleKind", kind);
            animator.ResetTrigger(seat ? "Exit" : "Enter");
            animator.SetTrigger(trigger);
            Seated = seat;
            return ClipLength($"{trigger}_{(kind == 0 ? "Open" : "Cab")}");
        }

        float ClipLength(string name)
        {
            var controller = animator.runtimeAnimatorController;
            if (controller != null)
                foreach (var clip in controller.animationClips)
                    if (clip.name == name) return clip.length;
            return 1.5f;   // clips not imported yet (Marte → Characters → Import Vehicle Animations)
        }

        /// <summary>Pins the body root to a world pose for this frame (vehicle clips: root = seated hips, see
        /// animacoes_astronauta.py). Call every frame while in a vehicle; Unpin returns the body to the player.</summary>
        public void Pin(Vector3 position, Quaternion rotation)
        {
            pinned = true;
            pinPosition = position;
            pinRotation = rotation;
        }

        public void Unpin()
        {
            pinned = false;
            transform.localRotation = baseRotation;
            transform.localPosition = basePosition;
            headFollow = Vector3.zero;
        }

        void Start()
        {
            animator = GetComponent<Animator>();
            basePosition = transform.localPosition;
            baseRotation = transform.localRotation;
            headBone = animator.GetBoneTransform(HumanBodyBones.Head);
            animator.applyRootMotion = false;
            animator.cullingMode = AnimatorCullingMode.AlwaysAnimate;
            if (head != null) head.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.ShadowsOnly;

            rightHand = animator.GetBoneTransform(HumanBodyBones.RightHand);
            leftHand = animator.GetBoneTransform(HumanBodyBones.LeftHand);
            leftLowerArm = animator.GetBoneTransform(HumanBodyBones.LeftLowerArm);
            rightFrame = HandFrame(rightHand, "Index1.R", "Thumb2.R");
            leftFrame = HandFrame(leftHand, "Index1.L", "Thumb2.L");
            rightFingers = new[] { FindDeep(rightHand, "Index1.R"), FindDeep(rightHand, "Index2.R") };
            rightFingersRest = new[] { rightFingers[0].localRotation, rightFingers[1].localRotation };
            BuildTool();
            BuildTabletScreen();
        }

        // Finger bones are not part of the humanoid avatar (mitten glove), so they are found by name.
        static Quaternion HandFrame(Transform hand, string finger, string thumb)
        {
            Vector3 f = hand.InverseTransformDirection(FindDeep(hand, finger).position - hand.position);
            Vector3 t = hand.InverseTransformDirection(FindDeep(hand, thumb).position - hand.position);
            return Quaternion.LookRotation(f, Vector3.ProjectOnPlane(t, f));
        }

        static Transform FindDeep(Transform root, string name)
        {
            foreach (var t in root.GetComponentsInChildren<Transform>())
                if (t.name == name) return t;
            return root;
        }

        void Update()
        {
            float dt = Time.deltaTime;
            aim = Mathf.MoveTowards(aim, Aiming ? 1f : 0f, dt * 5f);
            tablet = Mathf.MoveTowards(tablet, ShowTablet ? 1f : 0f, dt * 3.5f);
            kick = Firing ? Mathf.PerlinNoise(Time.time * 25f, 0.3f) - 0.5f : Mathf.MoveTowards(kick, 0f, dt * 4f);

            float speed = SpeedOverride >= 0f ? SpeedOverride
                : body != null ? new Vector2(body.velocity.x, body.velocity.z).magnitude : 0f;
            animator.SetFloat("Speed", speed, 0.1f, dt);
            run = Mathf.MoveTowards(run, Mathf.InverseLerp(1.5f, runClipSpeed, speed), dt * 3f);
            cameraTransform.localRotation = Quaternion.Euler(tabletLookDown * Smooth(tablet), 0f, 0f);
            float down = Mathf.Max(0f, -cameraTransform.parent.forward.y);    // sine of the look-down angle
            lookBack = lookDownShift * down;
            if (!pinned) transform.localPosition = basePosition + headFollow + Vector3.back * lookBack;
            animator.speed = pinned ? 1f : Mathf.Clamp(speed / runClipSpeed, 1f, 2f);

            if (emitter != null)
                emitter.SetColor("_EmissionColor", ColdCyan * (Firing ? 3f + 2f * Mathf.Sin(Time.time * 40f) : 1.5f));
        }

        void OnAnimatorIK(int layer)
        {
            rightGoalFk = animator.GetIKRotation(AvatarIKGoal.RightHand);
            leftGoalFk = animator.GetIKRotation(AvatarIKGoal.LeftHand);
            ikPassed = true;

            float wr = Smooth(aim), wl = Smooth(tablet);
            rightIk = wr > 0f && rightMeasured;
            leftIk = wl > 0f && leftMeasured;
            if (rightIk)
            {
                Vector3 hand = CamPoint(AimHand + new Vector3(kick * 0.006f, kick * 0.004f, -Mathf.Abs(kick) * 0.01f));
                Vector3 target = cameraTransform.position + cameraTransform.forward * 20f;   // converge on the crosshair
                var bone = Quaternion.LookRotation(target - hand, cameraTransform.up) * Quaternion.Inverse(rightFrame);
                Goal(AvatarIKGoal.RightHand, AvatarIKHint.RightElbow, hand, bone * Quaternion.Inverse(rightOffset), CamPoint(AimElbow), wr);
            }
            if (leftIk)
            {
                // Fingers to the right, thumb down: the back of the forearm (with the tablet) faces the eyes.
                var bone = Quaternion.LookRotation(cameraTransform.right, -cameraTransform.up) * Quaternion.Inverse(leftFrame);
                Goal(AvatarIKGoal.LeftHand, AvatarIKHint.LeftElbow, CamPoint(TabletHand), bone * Quaternion.Inverse(leftOffset), CamPoint(TabletElbow), wl);
            }
            PumpArms();
        }

        // Animations lean the torso (running leans it well forward), which would put the camera behind/inside the
        // head and collar. Shift the whole body horizontally so the head stays under the eyes (applied next frame).
        void FollowHead()
        {
            if (headBone == null || transform.parent == null) return;
            Vector3 eyes = transform.parent.InverseTransformPoint(cameraTransform.parent.position);
            Vector3 head = transform.parent.InverseTransformPoint(headBone.position);
            Vector3 error = new Vector3(eyes.x - head.x, 0f, eyes.z - head.z - 0.07f - lookBack);   // head 7 cm behind the eyes (more when looking down)
            headFollow = Vector3.ClampMagnitude(headFollow + error * 0.5f, 0.8f);
        }

        // Running: the hands pump along an arc in front of the chest, in step with the feet (left hand forward when the
        // right foot is forward). Position-only IK, so the hands keep the animation's rotation.
        void PumpArms()
        {
            rightPump = run > 0f && !rightIk;
            leftPump = run > 0f && !leftIk;
            if (!rightPump && !leftPump) return;
            // Looking down you already see the real arms swing: fade the pump out between level and 25° down.
            float level = 1f - Mathf.Clamp01(Mathf.Max(0f, -cameraTransform.parent.forward.y) / Mathf.Sin(25f * Mathf.Deg2Rad));
            if (level <= 0f) { rightPump = leftPump = false; return; }
            float stride = Vector3.Dot(animator.GetIKPosition(AvatarIKGoal.RightFoot) - animator.GetIKPosition(AvatarIKGoal.LeftFoot), transform.forward);
            float u = Mathf.Clamp(stride / 0.7f, -1f, 1f);
            if (rightPump) Pump(AvatarIKGoal.RightHand, AvatarIKHint.RightElbow, 1f, -u, run * level * (1f - Smooth(aim)));
            if (leftPump) Pump(AvatarIKGoal.LeftHand, AvatarIKHint.LeftElbow, -1f, u, run * level * (1f - Smooth(tablet)));
        }

        void Pump(AvatarIKGoal goal, AvatarIKHint hint, float side, float forward, float weight)
        {
            float f = Smooth((forward + 1f) * 0.5f);
            Vector3 hand = Vector3.Lerp(PumpBack, PumpFront, f);
            Vector3 mirror = new Vector3(side, 1f, 1f);
            animator.SetIKPositionWeight(goal, weight);
            animator.SetIKPosition(goal, LookPoint(Vector3.Scale(hand, mirror)));
            animator.SetIKHintPositionWeight(hint, weight);
            animator.SetIKHintPosition(hint, LookPoint(Vector3.Scale(PumpElbow, mirror)));
        }

        Vector3 LookPoint(Vector3 local) => cameraTransform.position + transform.rotation * local;

        void LateUpdate()
        {
            // With a hand's IK off, its bone is exactly the FK pose, so bone = goal * offset gives the constant offset.
            // Measured before the procedural touches below change the arm bones.
            if (ikPassed && !rightIk && !rightPump)
            {
                rightOffset = Quaternion.Inverse(rightGoalFk) * rightHand.rotation;
                rightMeasured = true;
            }
            if (ikPassed && !leftIk && !leftPump)
            {
                leftOffset = Quaternion.Inverse(leftGoalFk) * leftHand.rotation;
                leftMeasured = true;
            }
            CurlRightFingers();
            TurnTabletToEyes();
            if (head != null)
                head.shadowCastingMode = ShowHead ? UnityEngine.Rendering.ShadowCastingMode.On : UnityEngine.Rendering.ShadowCastingMode.ShadowsOnly;
            // Moving the root after the animation moves the posed bones with it (same frame).
            if (pinned) transform.SetPositionAndRotation(pinPosition + pinRotation * seatCalibration, pinRotation);
            else FollowHead();
        }

        // Twist the left forearm about its own axis so the tablet plate faces the eyes (the hand turns with it).
        void TurnTabletToEyes()
        {
            float w = Smooth(tablet);
            if (w <= 0f) return;
            Vector3 axis = leftLowerArm.TransformDirection(forearmAxisLocal);
            Vector3 normal = Vector3.ProjectOnPlane(leftLowerArm.TransformDirection(plateNormalLocal), axis);
            Vector3 toEyes = Vector3.ProjectOnPlane(cameraTransform.position - leftLowerArm.position, axis);
            float angle = Vector3.SignedAngle(normal, toEyes, axis) * w;
            leftLowerArm.rotation = Quaternion.AngleAxis(angle, axis) * leftLowerArm.rotation;
        }

        // The finger bones are outside the avatar, so the grip on the collector is posed here: fingers curled towards
        // the palm around the handle (x = back of the hand in the hand frame).
        void CurlRightFingers()
        {
            float[] curl = { 75f, 70f };
            for (int i = 0; i < rightFingers.Length; i++)
            {
                var bone = rightFingers[i];
                bone.localRotation = rightFingersRest[i];
                Vector3 along = rightHand.rotation * rightFrame * Vector3.forward;
                Vector3 palm = -(rightHand.rotation * rightFrame * Vector3.right);
                bone.rotation = Quaternion.AngleAxis(curl[i], Vector3.Cross(along, palm)) * bone.rotation;
            }
        }

        void Goal(AvatarIKGoal goal, AvatarIKHint hint, Vector3 position, Quaternion rotation, Vector3 elbow, float weight)
        {
            animator.SetIKPositionWeight(goal, weight);
            animator.SetIKRotationWeight(goal, weight);
            animator.SetIKPosition(goal, position);
            animator.SetIKRotation(goal, rotation);
            animator.SetIKHintPositionWeight(hint, weight);
            animator.SetIKHintPosition(hint, elbow);
        }

        Vector3 CamPoint(Vector3 local) => cameraTransform.TransformPoint(local);

        static float Smooth(float t) => t * t * (3f - 2f * t);

        // Laser collector (D18) held along the fingers of the right hand.
        void BuildTool()
        {
            var tool = toolRoot = new GameObject("CollectorTool").transform;
            tool.SetParent(rightHand, false);
            // Hand frame: z = fingers (forward when aiming), y = thumb (up), x = back of the hand. Pistol-like grip: the
            // handle sits in the curled fingers, the body rests on top of the hand.
            tool.localRotation = rightFrame;
            tool.localPosition = Vector3.zero;
            Part(tool, PrimitiveType.Cube, new Vector3(0f, 0.075f, 0.08f), new Vector3(0.045f, 0.05f, 0.22f), Quaternion.identity, SuitWhite);          // body
            Part(tool, PrimitiveType.Cube, new Vector3(0f, 0.03f, 0.075f), new Vector3(0.028f, 0.08f, 0.035f), Quaternion.identity, SuitGrey);          // handle
            Part(tool, PrimitiveType.Cylinder, new Vector3(0f, 0.08f, 0.2f), new Vector3(0.03f, 0.03f, 0.03f), Quaternion.Euler(90f, 0f, 0f), SuitGrey);  // barrel
            emitter = Part(tool, PrimitiveType.Sphere, new Vector3(0f, 0.08f, 0.23f), Vector3.one * 0.022f, Quaternion.identity, ColdCyan, true);     // emitter
            ToolTip = new GameObject("ToolTip").transform;
            ToolTip.SetParent(tool, false);
            ToolTip.localPosition = new Vector3(0f, 0.08f, 0.24f);
        }

        // Glowing screen on the plate of the left forearm (the plate is part of the model). Runs in Start, while the
        // skeleton is still in the bind pose the plate was measured in.
        void BuildTabletScreen()
        {
            Vector3 normal = transform.TransformDirection(tabletPlateNormal).normalized;
            Vector3 along = (leftHand.position - leftLowerArm.position).normalized;
            plateNormalLocal = leftLowerArm.InverseTransformDirection(normal);
            forearmAxisLocal = leftLowerArm.InverseTransformDirection(along);
            var screen = new GameObject("TabletScreen").transform;
            screen.SetParent(leftLowerArm, false);
            screen.position = transform.TransformPoint(tabletPlate) + normal * 0.01f;
            screen.rotation = Quaternion.LookRotation(Vector3.ProjectOnPlane(along, normal), normal);
            Part(screen, PrimitiveType.Cube, Vector3.zero, new Vector3(0.045f, 0.003f, 0.07f), Quaternion.identity, new Color(0.1f, 0.3f, 0.45f), true);
        }

        static Material Part(Transform parent, PrimitiveType type, Vector3 pos, Vector3 scale, Quaternion rot, Color color, bool glow = false)
        {
            var go = GameObject.CreatePrimitive(type);
            Destroy(go.GetComponent<Collider>());
            go.transform.SetParent(parent, false);
            go.transform.localPosition = pos;
            go.transform.localRotation = rot;
            go.transform.localScale = scale;
            var mr = go.GetComponent<MeshRenderer>();
            mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            mr.receiveShadows = false;
            var mat = mr.material;
            mat.SetColor("_BaseColor", color);
            mat.SetFloat("_Smoothness", 0.35f);
            if (glow)
            {
                mat.EnableKeyword("_EMISSION");
                mat.SetColor("_EmissionColor", color * 1.5f);
            }
            return mat;
        }
    }
}
