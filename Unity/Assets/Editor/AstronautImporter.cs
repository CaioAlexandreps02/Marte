using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace Marte.EditorTools
{
    // Sets up the player astronaut exported from Blender (arte/personagem/astronauta.blend): Humanoid rig with an
    // explicit bone map, texture import settings and the URP Lit material.
    public static class AstronautImporter
    {
        public const string Folder = "Assets/Art/Characters/Astronaut";
        public const string ModelPath = Folder + "/Astronaut.fbx";
        public const string MaterialPath = Folder + "/Astronaut.mat";

        // Unity human bone name -> bone name in the Blender rig.
        static readonly Dictionary<string, string> BoneMap = new Dictionary<string, string>
        {
            { "Hips", "Hips" }, { "Spine", "Spine" }, { "Chest", "Chest" }, { "UpperChest", "UpperChest" },
            { "Neck", "Neck" }, { "Head", "Head" },
            { "LeftShoulder", "Shoulder.L" }, { "LeftUpperArm", "UpperArm.L" }, { "LeftLowerArm", "LowerArm.L" }, { "LeftHand", "Hand.L" },
            { "RightShoulder", "Shoulder.R" }, { "RightUpperArm", "UpperArm.R" }, { "RightLowerArm", "LowerArm.R" }, { "RightHand", "Hand.R" },
            { "LeftUpperLeg", "UpperLeg.L" }, { "LeftLowerLeg", "LowerLeg.L" }, { "LeftFoot", "Foot.L" }, { "LeftToes", "Toes.L" },
            { "RightUpperLeg", "UpperLeg.R" }, { "RightLowerLeg", "LowerLeg.R" }, { "RightFoot", "Foot.R" }, { "RightToes", "Toes.R" },
            // Fingers left unmapped on purpose: the mitten glove keeps its modelled shape (Mixamo finger curls bend
            // these bones the wrong way).
        };

        public const string AnimFolder = "Assets/Art/Characters/Animations";
        public const string ControllerPath = AnimFolder + "/Astronaut.controller";
        const string IdlePosePath = AnimFolder + "/Astronaut_IdlePose.anim";
        const string IdleSource = MixamoAnimationPostprocessor.Folder + "Start Walking.fbx";   // first frame = standing
        const string WalkClip = MixamoAnimationPostprocessor.Folder + "Walking.fbx";
        const string RunClip = MixamoAnimationPostprocessor.Folder + "Running.fbx";
        // Vehicle clips made in Blender (ferramentas/blender/animacoes_astronauta.py): same rig, animation only.
        public const string VehicleClipsPath = AnimFolder + "/Astronaut_Vehicle.fbx";
        const string DriveIdle = "Drive_Idle";
        static readonly string[] Kinds = { "Open", "Cab" };   // VehicleKind 0, 1 (RoverView.SeatKind)

        [MenuItem("Marte/Characters/Setup Astronaut")]
        public static void Setup()
        {
            SetupTextures();
            SetupModel();
            SetupMaterialRemap(SetupMaterial());
            BuildAnimator(SetupVehicleClips());
            var avatar = AssetDatabase.LoadAllAssetsAtPath(ModelPath).OfType<Avatar>().FirstOrDefault();
            Debug.Log($"[Marte] Astronaut ready. Avatar valid: {avatar != null && avatar.isValid}, human: {avatar != null && avatar.isHuman}");
        }

        /// <summary>Re-imports the Blender vehicle clips and rebuilds the controller (after re-exporting the FBX).</summary>
        [MenuItem("Marte/Characters/Import Vehicle Animations")]
        public static void ImportVehicleAnimations()
        {
            var clips = SetupVehicleClips();
            BuildAnimator(clips);
            Debug.Log($"[Marte] Vehicle clips: {string.Join(", ", clips.Select(c => $"{c.Key} {c.Value.length:0.00}s"))}");
        }

        /// <summary>Locomotion: 1D blend on "Speed" (m/s) idle → walk → run, with the IK pass on for the arms (FirstPersonArms).
        /// Vehicles (D32): trigger Enter + int VehicleKind → Enter_Open/Enter_Cab → Drive_Idle (loop); trigger Exit →
        /// Exit_* → Locomotion. Bool Seated is the fallback both ways (seated without an Enter clip, or cancelled).</summary>
        static void BuildAnimator(Dictionary<string, AnimationClip> vehicle)
        {
            var walk = LoopClip(WalkClip);
            var run = LoopClip(RunClip);
            var idle = IdlePose();

            AssetDatabase.DeleteAsset(ControllerPath);
            var controller = UnityEditor.Animations.AnimatorController.CreateAnimatorControllerAtPath(ControllerPath);
            controller.AddParameter("Speed", AnimatorControllerParameterType.Float);
            controller.CreateBlendTreeInController("Locomotion", out var tree);
            tree.blendType = UnityEditor.Animations.BlendTreeType.Simple1D;
            tree.blendParameter = "Speed";
            tree.useAutomaticThresholds = false;
            tree.AddChild(idle, 0f);
            float walkSpeed = TravelSpeed(walk), runSpeed = TravelSpeed(run);
            tree.AddChild(walk, walkSpeed);
            tree.AddChild(run, runSpeed);
            controller.AddParameter("Seated", AnimatorControllerParameterType.Bool);
            controller.AddParameter("VehicleKind", AnimatorControllerParameterType.Int);
            controller.AddParameter("Enter", AnimatorControllerParameterType.Trigger);
            controller.AddParameter("Exit", AnimatorControllerParameterType.Trigger);
            var layers = controller.layers;
            layers[0].iKPass = true;
            controller.layers = layers;
            if (vehicle.ContainsKey(DriveIdle)) AddVehicleStates(controller.layers[0].stateMachine, vehicle);
            AssetDatabase.SaveAssets();
            Debug.Log($"[Marte] Animator: walk {walkSpeed:0.00} m/s, run {runSpeed:0.00} m/s");
        }

        static void AddVehicleStates(UnityEditor.Animations.AnimatorStateMachine sm, Dictionary<string, AnimationClip> clips)
        {
            var locomotion = sm.defaultState;
            var drive = sm.AddState(DriveIdle);
            drive.motion = clips[DriveIdle];
            var exits = new List<UnityEditor.Animations.AnimatorState>();
            for (int kind = 0; kind < Kinds.Length; kind++)
            {
                if (!clips.TryGetValue("Enter_" + Kinds[kind], out var enterClip) || !clips.TryGetValue("Exit_" + Kinds[kind], out var exitClip)) continue;
                var enter = sm.AddState(enterClip.name);
                enter.motion = enterClip;
                var go = locomotion.AddTransition(enter);
                go.hasExitTime = false;
                go.duration = 0.15f;
                go.AddCondition(UnityEditor.Animations.AnimatorConditionMode.If, 0f, "Enter");
                go.AddCondition(UnityEditor.Animations.AnimatorConditionMode.Equals, kind, "VehicleKind");
                var sit = enter.AddTransition(drive);   // the Enter clip ends exactly on Drive_Idle's first frame
                sit.hasExitTime = true;
                sit.exitTime = 1f;
                sit.duration = 0f;

                var exit = sm.AddState(exitClip.name);
                exit.motion = exitClip;
                var leave = drive.AddTransition(exit);
                leave.hasExitTime = false;
                leave.duration = 0.1f;
                leave.AddCondition(UnityEditor.Animations.AnimatorConditionMode.If, 0f, "Exit");
                leave.AddCondition(UnityEditor.Animations.AnimatorConditionMode.Equals, kind, "VehicleKind");
                exits.Add(exit);
            }
            foreach (var exit in exits)
            {
                var stand = exit.AddTransition(locomotion);
                stand.hasExitTime = true;
                stand.exitTime = 1f;
                stand.duration = 0.15f;
            }
            // Fallbacks, after the clip transitions (Unity takes the first that matches).
            var seat = locomotion.AddTransition(drive);
            seat.hasExitTime = false;
            seat.duration = 0.3f;
            seat.AddCondition(UnityEditor.Animations.AnimatorConditionMode.If, 0f, "Seated");
            var up = drive.AddTransition(locomotion);
            up.hasExitTime = false;
            up.duration = 0.3f;
            up.AddCondition(UnityEditor.Animations.AnimatorConditionMode.IfNot, 0f, "Seated");
        }

        // Humanoid import of the animation-only FBX, with its own avatar from the same bone map (the rig is the
        // astronaut's, so the clips retarget 1:1). Root motion all baked into the pose, based on the original root:
        // the hips move relative to the body root exactly as in Blender (seated hips at the root).
        static Dictionary<string, AnimationClip> SetupVehicleClips()
        {
            var result = new Dictionary<string, AnimationClip>();
            AssetDatabase.ImportAsset(VehicleClipsPath);
            if (!(AssetImporter.GetAtPath(VehicleClipsPath) is ModelImporter importer))
            {
                Debug.LogWarning($"[Marte] {VehicleClipsPath} missing: run ferramentas/blender/animacoes_astronauta.py -- --fbx");
                return result;
            }
            importer.globalScale = 1f;
            importer.useFileScale = true;
            importer.bakeAxisConversion = true;
            importer.materialImportMode = ModelImporterMaterialImportMode.None;
            importer.importAnimation = true;
            importer.animationType = ModelImporterAnimationType.Human;
            importer.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;
            importer.SaveAndReimport();
            var description = importer.humanDescription;
            description.human = HumanBones();
            importer.humanDescription = description;
            importer.SaveAndReimport();

            var clips = importer.defaultClipAnimations;
            foreach (var c in clips)
            {
                c.name = c.takeName.Substring(c.takeName.LastIndexOf('|') + 1);   // Blender names takes "AstronautRig|Drive_Idle"
                c.loopTime = c.name == DriveIdle;
                c.lockRootRotation = c.lockRootHeightY = c.lockRootPositionXZ = true;
                c.keepOriginalOrientation = c.keepOriginalPositionY = c.keepOriginalPositionXZ = true;
                c.heightFromFeet = false;
            }
            importer.clipAnimations = clips;
            importer.SaveAndReimport();
            foreach (var clip in AssetDatabase.LoadAllAssetsAtPath(VehicleClipsPath).OfType<AnimationClip>())
                if (!clip.name.StartsWith("__preview")) result[clip.name] = clip;
            return result;
        }

        static HumanBone[] HumanBones() => BoneMap.Select(pair => new HumanBone
        {
            humanName = pair.Key,
            boneName = pair.Value,
            limit = new HumanLimit { useDefaultValues = true },
        }).ToArray();

        // Ground speed of the original clip, from its root curves (the in-place bake hides it from averageSpeed).
        static float TravelSpeed(AnimationClip clip)
        {
            float Delta(string property)
            {
                var binding = AnimationUtility.GetCurveBindings(clip).FirstOrDefault(b => b.propertyName == property);
                var curve = binding.propertyName == null ? null : AnimationUtility.GetEditorCurve(clip, binding);
                return curve == null ? 0f : curve.Evaluate(clip.length) - curve.Evaluate(0f);
            }
            return new Vector2(Delta("RootT.x"), Delta("RootT.z")).magnitude / clip.length;
        }

        // In-place loop: the forward travel goes to the root (ignored, applyRootMotion is off: the CharacterController
        // moves the player); rotation and the vertical bob stay in the pose.
        static AnimationClip LoopClip(string path)
        {
            var importer = (ModelImporter)AssetImporter.GetAtPath(path);
            var clips = importer.defaultClipAnimations;
            foreach (var c in clips)
            {
                c.loopTime = true;
                c.lockRootRotation = true;
                c.lockRootHeightY = true;
                c.lockRootPositionXZ = false;
                c.keepOriginalOrientation = true;
                c.keepOriginalPositionY = true;
            }
            importer.clipAnimations = clips;
            importer.SaveAndReimport();
            return AssetDatabase.LoadAllAssetsAtPath(path).OfType<AnimationClip>().First(c => !c.name.StartsWith("__preview"));
        }

        // Standing pose: the first frame of a Mixamo clip held still (until a real idle animation is downloaded).
        static AnimationClip IdlePose()
        {
            var source = AssetDatabase.LoadAllAssetsAtPath(IdleSource).OfType<AnimationClip>().First(c => !c.name.StartsWith("__preview"));
            var clip = new AnimationClip { name = "Astronaut_IdlePose" };
            foreach (var binding in AnimationUtility.GetCurveBindings(source))
            {
                float value = AnimationUtility.GetEditorCurve(source, binding).Evaluate(0f);
                if (binding.propertyName.StartsWith("RootT.x") || binding.propertyName.StartsWith("RootT.z")) value = 0f;
                AnimationUtility.SetEditorCurve(clip, binding, AnimationCurve.Constant(0f, 1f, value));
            }
            var settings = AnimationUtility.GetAnimationClipSettings(clip);
            settings.loopTime = true;
            AnimationUtility.SetAnimationClipSettings(clip, settings);
            AssetDatabase.DeleteAsset(IdlePosePath);
            AssetDatabase.CreateAsset(clip, IdlePosePath);
            return clip;
        }

        static void SetupMaterialRemap(Material material)
        {

            var importer = (ModelImporter)AssetImporter.GetAtPath(ModelPath);
            importer.SearchAndRemapMaterials(ModelImporterMaterialName.BasedOnMaterialName, ModelImporterMaterialSearch.Local);
            foreach (var id in importer.GetExternalObjectMap().Keys.Where(k => k.type == typeof(Material)).ToList())
                importer.RemoveRemap(id);
            var embedded = AssetDatabase.LoadAllAssetsAtPath(ModelPath).OfType<Material>().Select(m => m.name).Distinct();
            foreach (var name in embedded)
                importer.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), name), material);
            importer.SaveAndReimport();
        }

        static void SetupTextures()
        {
            Texture(Folder + "/Astronaut_BaseColor.png", TextureImporterType.Default, true);
            Texture(Folder + "/Astronaut_Normal.png", TextureImporterType.NormalMap, false);
            Texture(Folder + "/Astronaut_MetallicSmoothness.png", TextureImporterType.Default, false);
        }

        static void Texture(string path, TextureImporterType type, bool srgb)
        {
            AssetDatabase.ImportAsset(path);
            var t = (TextureImporter)AssetImporter.GetAtPath(path);
            t.textureType = type;
            t.sRGBTexture = srgb;
            t.maxTextureSize = 2048;
            t.SaveAndReimport();
        }

        static void SetupModel()
        {
            AssetDatabase.ImportAsset(ModelPath);
            var importer = (ModelImporter)AssetImporter.GetAtPath(ModelPath);
            importer.globalScale = 1f;
            importer.useFileScale = true;
            importer.importAnimation = false;
            importer.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;
            importer.animationType = ModelImporterAnimationType.Human;
            importer.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;
            importer.SaveAndReimport();

            // Unity fills the skeleton on the first import; replace its guessed bone map with ours.
            var description = importer.humanDescription;
            description.human = HumanBones();
            importer.humanDescription = description;
            importer.SaveAndReimport();
        }

        static Material SetupMaterial()
        {
            var material = AssetDatabase.LoadAssetAtPath<Material>(MaterialPath);
            if (material == null)
            {
                material = new Material(Shader.Find("Universal Render Pipeline/Lit"));
                AssetDatabase.CreateAsset(material, MaterialPath);
            }
            material.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>(Folder + "/Astronaut_BaseColor.png"));
            material.SetTexture("_BumpMap", AssetDatabase.LoadAssetAtPath<Texture2D>(Folder + "/Astronaut_Normal.png"));
            material.SetTexture("_MetallicGlossMap", AssetDatabase.LoadAssetAtPath<Texture2D>(Folder + "/Astronaut_MetallicSmoothness.png"));
            material.SetFloat("_Smoothness", 1f);   // scales the smoothness stored in the metallic map's alpha
            material.EnableKeyword("_NORMALMAP");
            material.EnableKeyword("_METALLICSPECGLOSSMAP");
            EditorUtility.SetDirty(material);
            AssetDatabase.SaveAssets();
            return material;
        }
    }
}
