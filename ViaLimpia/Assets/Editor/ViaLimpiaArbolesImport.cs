using UnityEditor;

/// <summary>
/// Ajustes de importación para los modelos de Blender (Resources/Arboles, Resources/Catedral y Resources/Parque):
/// sin animación, sin cámaras ni luces, y sin colisionadores.
/// Los materiales los cambia el juego por los suyos (TreeBuilder, ParkCity y ParkModel).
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
        mi.preserveHierarchy = true;   // un hijo por malla, aunque el FBX tenga una sola
        mi.meshCompression = ModelImporterMeshCompression.Low;
        mi.importNormals = ModelImporterNormals.Import;
        mi.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
    }

    /// <summary>Texturas horneadas: con mipmaps, filtro anisotrópico y compresión crunch (descarga liviana en WebGL).</summary>
    private void OnPreprocessTexture()
    {
        string path = assetPath.Replace('\\', '/');
        if (path.Contains("/Resources/ui/vivero/"))
        {
            // Imágenes de la tienda: nítidas y sin deformar.
            var ui = (TextureImporter)assetImporter;
            ui.mipmapEnabled = false;
            ui.npotScale = TextureImporterNPOTScale.None;
            ui.wrapMode = UnityEngine.TextureWrapMode.Clamp;
            ui.textureCompression = TextureImporterCompression.CompressedHQ;
            return;
        }
        bool cathedral = path.Contains("/Resources/Catedral/");
        bool park = path.Contains("/Resources/Parque/");
        if (!cathedral && !park) return;
        var ti = (TextureImporter)assetImporter;
        ti.textureType = TextureImporterType.Default;
        ti.sRGBTexture = true;
        ti.mipmapEnabled = true;
        ti.anisoLevel = 4;
        ti.wrapMode = UnityEngine.TextureWrapMode.Clamp;
        ti.maxTextureSize = 4096;
        ti.textureCompression = TextureImporterCompression.CompressedHQ;
        if (park)
        {
            // Lo lejano (edificios del fondo, suelo de la ciudad y cerros) no necesita 4096.
            string f = System.IO.Path.GetFileNameWithoutExtension(path);
            if (f == "edificios" || f == "ciudad" || f == "fondo") ti.maxTextureSize = 2048;
            ti.textureCompression = TextureImporterCompression.Compressed;
            ti.crunchedCompression = true;
            ti.compressionQuality = 70;
        }
    }

    private static bool IsBlenderModel(string path)
    {
        path = path.Replace('\\', '/');
        return path.Contains("/Resources/Arboles/") || path.Contains("/Resources/Catedral/") || path.Contains("/Resources/Parque/");
    }
}
