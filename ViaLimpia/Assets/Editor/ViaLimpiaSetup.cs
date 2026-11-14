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
        AssetDatabase.SaveAssets();
        Debug.Log("[ViaLimpiaSetup] Proyecto configurado.");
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
