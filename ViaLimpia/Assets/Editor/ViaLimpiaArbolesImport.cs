using UnityEditor;

/// <summary>
/// Ajustes de importación para los modelos de Blender (Resources/Arboles y Resources/Catedral):
/// sin animación, sin cámaras ni luces, y sin colisionadores.
/// El color de cada parte va en el nombre del material (Parte_RRGGBB) y lo aplica TreeBuilder.
/// </summary>
public class ViaLimpiaArbolesImport : AssetPostprocessor
{
    private void OnPreprocessModel()
    {
        if (!IsBlenderModel(assetPath)) return;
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

    /// <summary>Textura horneada de la catedral: con mipmaps, filtro anisotrópico y buena calidad.</summary>
    private void OnPreprocessTexture()
    {
        if (!assetPath.Replace('\\', '/').Contains("/Resources/Catedral/")) return;
        var ti = (TextureImporter)assetImporter;
        ti.textureType = TextureImporterType.Default;
        ti.sRGBTexture = true;
        ti.mipmapEnabled = true;
        ti.anisoLevel = 4;
        ti.wrapMode = UnityEngine.TextureWrapMode.Clamp;
        ti.maxTextureSize = 4096;
        ti.textureCompression = TextureImporterCompression.CompressedHQ;
    }

    private static bool IsBlenderModel(string path)
    {
        path = path.Replace('\\', '/');
        return path.Contains("/Resources/Arboles/") || path.Contains("/Resources/Catedral/");
    }
}
