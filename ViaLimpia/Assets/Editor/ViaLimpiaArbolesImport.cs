using UnityEditor;

/// <summary>
/// Ajustes de importación para los árboles de Blender (Assets/Resources/Arboles/*.fbx):
/// sin animación, sin cámaras ni luces, y sin colisionadores.
/// El color de cada parte va en el nombre del material (Parte_RRGGBB) y lo aplica TreeBuilder.
/// </summary>
public class ViaLimpiaArbolesImport : AssetPostprocessor
{
    private void OnPreprocessModel()
    {
        if (!assetPath.Replace('\\', '/').Contains("/Resources/Arboles/")) return;
        var mi = (ModelImporter)assetImporter;
        mi.animationType = ModelImporterAnimationType.None;
        mi.importAnimation = false;
        mi.importCameras = false;
        mi.importLights = false;
        mi.importBlendShapes = false;
        mi.addCollider = false;
        mi.isReadable = false;
        mi.globalScale = 1f;
        mi.useFileScale = true;
        mi.bakeAxisConversion = true;
        mi.meshCompression = ModelImporterMeshCompression.Low;
        mi.importNormals = ModelImporterNormals.Import;
        mi.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
    }
}
