using UnityEditor;

namespace Marte.EditorTools
{
    // Every FBX dropped in the Mixamo folder is imported as a Humanoid animation (its own avatar, no materials), so
    // the clips retarget onto the astronaut (and any future humanoid character).
    public class MixamoAnimationPostprocessor : AssetPostprocessor
    {
        public const string Folder = "Assets/Art/Characters/Animations/Mixamo/";

        void OnPreprocessModel()
        {
            if (!assetPath.StartsWith(Folder)) return;
            var importer = (ModelImporter)assetImporter;
            if (importer.importSettingsMissing == false) return;   // only set defaults on the first import
            importer.animationType = ModelImporterAnimationType.Human;
            importer.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;
            importer.materialImportMode = ModelImporterMaterialImportMode.None;
            importer.importAnimation = true;
        }
    }
}
