using System.Collections.Generic;
using System.IO;
using System.Linq;
using SubwaySurfers.Core;
using SubwaySurfers.Level;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

/// <summary>
/// Configura el proyecto reconstruido de "Vía Limpia" en un solo paso:
/// URP, pools de objetos, lista de basura, ajustes de WebGL y escena de build.
/// Menú: Vía Limpia > Configurar proyecto. También se puede ejecutar en batchmode con
/// -executeMethod ViaLimpiaSetup.RunBatch
/// </summary>
public static class ViaLimpiaSetup
{
    private const string ScenePath = "Assets/Scenes/MainScene.unity";
    private const string PrefabFolder = "Assets/GameObject";
    private const string SettingsFolder = "Assets/Settings";

    [MenuItem("Vía Limpia/Configurar proyecto")]
    public static void SetupAll()
    {
        SetupRenderPipeline();
        SetupPlayerSettings();
        CleanPrefabs();
        SetupScene();
        SetupFX();
        AssetDatabase.SaveAssets();
        Debug.Log("[ViaLimpiaSetup] Proyecto configurado.");
    }

    public static void SetupFXBatch()
    {
        try
        {
            SetupFX();
            AssetDatabase.SaveAssets();
            EditorApplication.Exit(0);
        }
        catch (System.Exception e)
        {
            Debug.LogError("[ViaLimpiaSetup] Error: " + e);
            EditorApplication.Exit(1);
        }
    }

    // ------------------------------------------------------------------
    // Materiales y texturas de las mejoras visuales (Resources/FX)
    // ------------------------------------------------------------------
    [MenuItem("Vía Limpia/Regenerar efectos (FX)")]
    public static void SetupFX()
    {
        const string fx = "Assets/Resources/FX";
        if (!AssetDatabase.IsValidFolder(fx)) AssetDatabase.CreateFolder("Assets/Resources", "FX");

        var dot = SaveTexture(fx + "/PuntoSuave.png", 64, (x, y) =>
        {
            float d = Vector2.Distance(new Vector2(x, y), new Vector2(0.5f, 0.5f)) * 2f;
            float a = Mathf.Clamp01(1f - d);
            return a * a;
        });
        var cloud = SaveTexture(fx + "/Nube.png", 128, (x, y) =>
        {
            // Nube esponjosa: varias "bolitas" suaves.
            Vector2 p = new Vector2(x, y * 2f - 0.35f);
            float a = 0f;
            a = Mathf.Max(a, Blob(p, 0.3f, 0.35f, 0.22f));
            a = Mathf.Max(a, Blob(p, 0.5f, 0.45f, 0.28f));
            a = Mathf.Max(a, Blob(p, 0.7f, 0.35f, 0.2f));
            a = Mathf.Max(a, Blob(p, 0.42f, 0.25f, 0.2f));
            a = Mathf.Max(a, Blob(p, 0.6f, 0.25f, 0.22f));
            return a;
        });

        var fondo = Shader.Find("ViaLimpia/FondoUnlit");
        if (fondo == null) throw new System.Exception("Falta el shader ViaLimpia/FondoUnlit");

        MakeMat(fx + "/Montana", fondo, null, Color.white, 1, 0, true, 1990);
        MakeMat(fx + "/Nube", fondo, cloud, Color.white, 5, 10, false, 2990);
        MakeMat(fx + "/Estrella", fondo, dot, Color.white, 5, 1, false, 2980);
        MakeMat(fx + "/Particula", fondo, dot, Color.white, 5, 1, false, 3100);
        MakeMat(fx + "/ParticulaAlpha", fondo, dot, Color.white, 5, 10, false, 3050);
        MakeMat(fx + "/Bandera", fondo, null, Color.white, 1, 0, true, 2000);
        MakeMat(fx + "/Foco", fondo, null, new Color(1f, 0.96f, 0.85f), 1, 0, true, 2000);

        var lit = Shader.Find("Universal Render Pipeline/Lit");
        var poste = LoadOrCreate(fx + "/Poste.mat", lit);
        poste.SetColor("_BaseColor", new Color(0.2f, 0.21f, 0.24f));
        poste.SetFloat("_Smoothness", 0.4f);
        poste.SetFloat("_Metallic", 0.5f);
        EditorUtility.SetDirty(poste);

        var sky = LoadOrCreate(fx + "/Cielo.mat", Shader.Find("ViaLimpia/CieloGradiente"));
        EditorUtility.SetDirty(sky);

        // Materiales con emisión: activar la palabra clave para que brillen (faros, balizas, monedas).
        foreach (var guid in AssetDatabase.FindAssets("t:Material", new[] { "Assets/Material" }))
        {
            var m = AssetDatabase.LoadAssetAtPath<Material>(AssetDatabase.GUIDToAssetPath(guid));
            if (m == null || !m.HasProperty("_EmissionColor")) continue;
            Color e = m.GetColor("_EmissionColor");
            if (e.maxColorComponent > 0.05f && !m.IsKeywordEnabled("_EMISSION"))
            {
                m.EnableKeyword("_EMISSION");
                m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
                EditorUtility.SetDirty(m);
            }
        }

        // HDR para que el brillo (bloom) se vea en luces y fuegos artificiales.
        var urp = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(SettingsFolder + "/ViaLimpia_URP.asset");
        if (urp != null)
        {
            urp.supportsHDR = true;
            urp.shadowDistance = 70f;
            EditorUtility.SetDirty(urp);
        }
        AssetDatabase.SaveAssets();
        Debug.Log("[ViaLimpiaSetup] Efectos (FX) generados en " + fx);
    }

    private static float Blob(Vector2 p, float cx, float cy, float r)
    {
        float d = Vector2.Distance(p, new Vector2(cx, cy)) / r;
        float a = Mathf.Clamp01(1f - d);
        return Mathf.SmoothStep(0f, 1f, a);
    }

    private static Texture2D SaveTexture(string path, int size, System.Func<float, float, float> alpha)
    {
        var tex = new Texture2D(size, size, TextureFormat.RGBA32, false);
        var px = new Color32[size * size];
        for (int y = 0; y < size; y++)
            for (int x = 0; x < size; x++)
            {
                float a = Mathf.Clamp01(alpha((x + 0.5f) / size, (y + 0.5f) / size));
                px[y * size + x] = new Color32(255, 255, 255, (byte)(a * 255));
            }
        tex.SetPixels32(px);
        tex.Apply();
        File.WriteAllBytes(path, tex.EncodeToPNG());
        Object.DestroyImmediate(tex);
        AssetDatabase.ImportAsset(path);
        var imp = (TextureImporter)AssetImporter.GetAtPath(path);
        imp.alphaIsTransparency = true;
        imp.wrapMode = TextureWrapMode.Clamp;
        imp.mipmapEnabled = true;
        imp.SaveAndReimport();
        return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
    }

    private static Material LoadOrCreate(string path, Shader shader)
    {
        var m = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (m == null)
        {
            m = new Material(shader);
            AssetDatabase.CreateAsset(m, path);
        }
        else if (m.shader != shader) m.shader = shader;
        return m;
    }

    private static void MakeMat(string path, Shader shader, Texture tex, Color color, int src, int dst, bool zwrite, int queue)
    {
        var m = LoadOrCreate(path + ".mat", shader);
        m.SetTexture("_MainTex", tex);
        m.SetColor("_Color", color);
        m.SetFloat("_SrcBlend", src);
        m.SetFloat("_DstBlend", dst);
        m.SetFloat("_ZWrite", zwrite ? 1f : 0f);
        m.renderQueue = queue;
        EditorUtility.SetDirty(m);
    }

    public static void RunBatch()
    {
        try
        {
            SetupAll();
            EditorApplication.Exit(0);
        }
        catch (System.Exception e)
        {
            Debug.LogError("[ViaLimpiaSetup] Error: " + e);
            EditorApplication.Exit(1);
        }
    }

    // ------------------------------------------------------------------
    // URP
    // ------------------------------------------------------------------
    private static void SetupRenderPipeline()
    {
        if (!AssetDatabase.IsValidFolder(SettingsFolder)) AssetDatabase.CreateFolder("Assets", "Settings");

        string rendererPath = SettingsFolder + "/ViaLimpia_Renderer.asset";
        string assetPath = SettingsFolder + "/ViaLimpia_URP.asset";

        var asset = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(assetPath);
        if (asset == null)
        {
            var rendererData = ScriptableObject.CreateInstance<UniversalRendererData>();
            AssetDatabase.CreateAsset(rendererData, rendererPath);
            asset = UniversalRenderPipelineAsset.Create(rendererData);
            AssetDatabase.CreateAsset(asset, assetPath);
        }

        asset.renderScale = 1f;
        asset.msaaSampleCount = 2;
        asset.shadowDistance = 60f;
        asset.supportsHDR = false;
        EditorUtility.SetDirty(asset);

        GraphicsSettings.defaultRenderPipeline = asset;
        int current = QualitySettings.GetQualityLevel();
        for (int i = 0; i < QualitySettings.names.Length; i++)
        {
            QualitySettings.SetQualityLevel(i, false);
            QualitySettings.renderPipeline = asset;
        }
        QualitySettings.SetQualityLevel(current, false);
        Debug.Log("[ViaLimpiaSetup] URP asignado: " + assetPath);
    }

    // ------------------------------------------------------------------
    // Ajustes del jugador / WebGL
    // ------------------------------------------------------------------
    private static void SetupPlayerSettings()
    {
        PlayerSettings.companyName = "Meza Miranda";
        PlayerSettings.productName = "Vía Limpia - Huancayo Una Ciudad Limpia";
        PlayerSettings.colorSpace = ColorSpace.Linear;
        PlayerSettings.defaultWebScreenWidth = 960;
        PlayerSettings.defaultWebScreenHeight = 600;
        PlayerSettings.runInBackground = true;
        PlayerSettings.WebGL.compressionFormat = WebGLCompressionFormat.Brotli;
        PlayerSettings.WebGL.decompressionFallback = true;

        // Usar el Input Manager clásico (UnityEngine.Input), como el código del juego.
        var playerSettings = Unsupported.GetSerializedAssetInterfaceSingleton("PlayerSettings");
        if (playerSettings != null)
        {
            var so = new SerializedObject(playerSettings);
            var prop = so.FindProperty("activeInputHandler");
            if (prop != null)
            {
                prop.intValue = 0;
                so.ApplyModifiedPropertiesWithoutUndo();
            }
        }

        EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
    }

    // ------------------------------------------------------------------
    // Prefabs: quitar scripts faltantes (restos de paquetes)
    // ------------------------------------------------------------------
    private static void CleanPrefabs()
    {
        foreach (var guid in AssetDatabase.FindAssets("t:Prefab", new[] { PrefabFolder }))
        {
            string path = AssetDatabase.GUIDToAssetPath(guid);
            var root = PrefabUtility.LoadPrefabContents(path);
            int removed = 0;
            foreach (var t in root.GetComponentsInChildren<Transform>(true))
                removed += GameObjectUtility.RemoveMonoBehavioursWithMissingScript(t.gameObject);
            if (removed > 0)
            {
                PrefabUtility.SaveAsPrefabAsset(root, path);
                Debug.Log("[ViaLimpiaSetup] " + path + ": " + removed + " scripts faltantes quitados");
            }
            PrefabUtility.UnloadPrefabContents(root);
        }
    }

    // ------------------------------------------------------------------
    // Escena
    // ------------------------------------------------------------------
    private static void SetupScene()
    {
        var scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);

        int removed = 0;
        foreach (var root in scene.GetRootGameObjects())
            foreach (var t in root.GetComponentsInChildren<Transform>(true))
                removed += GameObjectUtility.RemoveMonoBehavioursWithMissingScript(t.gameObject);
        Debug.Log("[ViaLimpiaSetup] Escena: " + removed + " scripts faltantes quitados");

        var prefabs = AssetDatabase.FindAssets("t:Prefab", new[] { PrefabFolder })
            .Select(AssetDatabase.GUIDToAssetPath)
            .Select(p => AssetDatabase.LoadAssetAtPath<GameObject>(p))
            .Where(p => p != null)
            .OrderBy(p => p.name)
            .ToList();

        // Pools.
        var pooler = Object.FindFirstObjectByType<ObjectPooler>();
        if (pooler == null) throw new System.Exception("No hay ObjectPooler en la escena");
        pooler.Pools.Clear();
        var trashTags = new List<string>();
        foreach (var prefab in prefabs)
        {
            int size = PoolSize(prefab.name);
            pooler.Pools.Add(new ObjectPooler.PoolItem { tag = prefab.name, prefab = prefab, size = size, expandable = true });
            if (prefab.name.StartsWith("Trash_")) trashTags.Add(prefab.name);
        }
        EditorUtility.SetDirty(pooler);
        Debug.Log("[ViaLimpiaSetup] Pools: " + string.Join(", ", prefabs.Select(p => p.name)));

        // Basura del LevelSpawner.
        var spawner = Object.FindFirstObjectByType<LevelSpawner>();
        if (spawner != null)
        {
            var so = new SerializedObject(spawner);
            var arr = so.FindProperty("_coinTags");
            arr.arraySize = trashTags.Count;
            for (int i = 0; i < trashTags.Count; i++) arr.GetArrayElementAtIndex(i).stringValue = trashTags[i];
            var finish = so.FindProperty("_finishZone");
            if (finish != null) finish.objectReferenceValue = Object.FindFirstObjectByType<FinishZone>(FindObjectsInactive.Include);
            so.ApplyModifiedPropertiesWithoutUndo();
        }

        // Cámaras URP.
        foreach (var cam in Object.FindObjectsByType<Camera>(FindObjectsInactive.Include, FindObjectsSortMode.None))
        {
            if (cam.GetComponent<UniversalAdditionalCameraData>() == null)
                cam.gameObject.AddComponent<UniversalAdditionalCameraData>();
            if (cam.transform.parent != null && cam.transform.parent.name == "Piru")
                cam.enabled = false; // cámara sobrante dentro del modelo
        }

        // Luces sobrantes dentro del modelo de Piru.
        foreach (var light in Object.FindObjectsByType<Light>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            if (light.transform.parent != null && light.transform.parent.name == "Piru") light.enabled = false;

        // Animators de Piru sin root motion.
        foreach (var anim in Object.FindObjectsByType<Animator>(FindObjectsInactive.Include, FindObjectsSortMode.None))
        {
            anim.applyRootMotion = false;
            anim.cullingMode = AnimatorCullingMode.AlwaysAnimate;
        }

        EditorSceneManager.MarkSceneDirty(scene);
        EditorSceneManager.SaveScene(scene);
    }

    private static int PoolSize(string name)
    {
        if (name == "LevelChunk") return 6;
        if (name.Contains("Barrier")) return 8;
        if (name == "StaticTrain" || name == "TrainWagon") return 6;
        if (name == "MovingTrain") return 3;
        if (name.StartsWith("PU_")) return 2;
        if (name == "Coin") return 20;
        if (name.StartsWith("Trash_")) return 10;
        return 4;
    }
}
