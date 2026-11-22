using UnityEditor;
using UnityEditor.SceneManagement;

/// <summary>
/// Al pulsar Play en el editor, siempre arranca la escena del juego (MainScene),
/// aunque esté abierta otra escena. Al salir de Play se vuelve a la escena que estaba abierta.
/// </summary>
[InitializeOnLoad]
public static class ViaLimpiaPlayStart
{
    private const string ScenePath = "Assets/Scenes/MainScene.unity";

    static ViaLimpiaPlayStart()
    {
        EditorApplication.delayCall += () =>
        {
            var scene = AssetDatabase.LoadAssetAtPath<SceneAsset>(ScenePath);
            if (scene != null) EditorSceneManager.playModeStartScene = scene;
        };
    }
}
