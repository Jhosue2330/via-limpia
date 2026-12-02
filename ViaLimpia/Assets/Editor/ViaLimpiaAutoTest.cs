using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using ViaLimpia.Testing;

/// <summary>
/// Ejecuta la prueba automática en Play Mode.
/// Menú: Vía Limpia > Prueba automática. En batchmode: -executeMethod ViaLimpiaAutoTest.RunBatch
/// </summary>
public static class ViaLimpiaAutoTest
{
    private static bool s_batch;
    private static bool s_capture;
    private static bool s_quick;
    private static bool s_park;
    private static double s_start;

    public static void QuickBatch()
    {
        s_batch = true;
        s_quick = true;
        CaptureDriver.OutputFolder = System.IO.Path.GetFullPath("../referencias/diagnostico");
        System.IO.Directory.CreateDirectory(CaptureDriver.OutputFolder);
        Run();
    }

    [MenuItem("Vía Limpia/Capturas del parque")]
    public static void Parque()
    {
        s_park = true;
        CaptureDriver.OutputFolder = System.IO.Path.GetFullPath("../referencias/parque");
        System.IO.Directory.CreateDirectory(CaptureDriver.OutputFolder);
        Run();
    }

    public static void ParqueBatch()
    {
        s_batch = true;
        Parque();
    }

    private static bool s_trailer;
    private static bool s_perf;

    public static void PerfBatch()
    {
        s_batch = true;
        s_perf = true;
        Run();
    }

    public static void TrailerBatch()
    {
        s_batch = true;
        s_trailer = true;
        CaptureDriver.OutputFolder = System.IO.Path.GetFullPath("../trailer/frames");
        Run();
    }

    [MenuItem("Vía Limpia/Capturas")]
    public static void Capture()
    {
        s_capture = true;
        CaptureDriver.OutputFolder = System.IO.Path.GetFullPath("../referencias/mejorado");
        Run();
    }

    public static void CaptureBatch()
    {
        s_batch = true;
        Capture();
    }

    [MenuItem("Vía Limpia/Prueba automática")]
    public static void Run()
    {
        EditorSettings.enterPlayModeOptionsEnabled = true;
        EditorSettings.enterPlayModeOptions = EnterPlayModeOptions.DisableDomainReload;
        EditorSceneManager.OpenScene("Assets/Scenes/MainScene.unity", OpenSceneMode.Single);
        EditorApplication.playModeStateChanged -= OnPlayModeChanged;
        EditorApplication.playModeStateChanged += OnPlayModeChanged;
        EditorApplication.update -= Poll;
        EditorApplication.update += Poll;
        s_start = EditorApplication.timeSinceStartup;
        AutoTestDriver.Done = false;
        EditorApplication.EnterPlaymode();
    }

    public static void RunBatch()
    {
        s_batch = true;
        Run();
    }

    private static void OnPlayModeChanged(PlayModeStateChange state)
    {
        if (state != PlayModeStateChange.EnteredPlayMode) return;
        if (s_perf) new GameObject("Perf").AddComponent<PerfDriver>();
        else if (s_trailer) new GameObject("Trailer").AddComponent<TrailerDriver>();
        else if (s_park) new GameObject("CapturasParque").AddComponent<ParkCaptureDriver>();
        else if (s_quick) new GameObject("Diagnostico").AddComponent<QuickCaptureDriver>();
        else if (s_capture) new GameObject("Capturas").AddComponent<CaptureDriver>();
        else new GameObject("AutoTest").AddComponent<AutoTestDriver>();
    }

    private static void Poll()
    {
        bool timeout = EditorApplication.timeSinceStartup - s_start > (s_trailer ? 3000 : 600);
        if (!AutoTestDriver.Done && !timeout) return;
        EditorApplication.update -= Poll;
        EditorApplication.playModeStateChanged -= OnPlayModeChanged;
        int code = (AutoTestDriver.Errors > 0 || AutoTestDriver.Failures > 0 || timeout) ? 1 : 0;
        Debug.Log("[AUTOTEST] FIN codigo=" + code + (timeout ? " (tiempo agotado)" : ""));
        EditorApplication.ExitPlaymode();
        EditorSettings.enterPlayModeOptionsEnabled = false;
        if (s_batch) EditorApplication.Exit(code);
    }
}
