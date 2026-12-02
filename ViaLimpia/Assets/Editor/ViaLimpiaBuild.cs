using System.IO;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;

/// <summary>
/// Genera el build WebGL para Unity Play (960x600, Brotli), como el original.
/// Menú: Vía Limpia > Build WebGL. En batchmode: -executeMethod ViaLimpiaBuild.BuildWebGLBatch
/// Salida: ViaLimpia/Build/WebGL
/// </summary>
public static class ViaLimpiaBuild
{
    // VL_PAGES=1: build para alojar en sitios que no envían Content-Encoding (GitHub Pages): descomprime en JS.
    private static bool Pages => System.Environment.GetEnvironmentVariable("VL_PAGES") == "1";
    private static string OutputPath => Pages ? "Build/WebGL_Pages" : "Build/WebGL";

    [MenuItem("Vía Limpia/Build WebGL")]
    public static void BuildWebGL()
    {
        Build();
    }

    public static void BuildWebGLBatch()
    {
        bool ok = Build();
        EditorApplication.Exit(ok ? 0 : 1);
    }

    private static bool Build()
    {
        PlayerSettings.defaultWebScreenWidth = 960;
        PlayerSettings.defaultWebScreenHeight = 600;
        PlayerSettings.runInBackground = true;
        PlayerSettings.WebGL.compressionFormat = WebGLCompressionFormat.Brotli;
        PlayerSettings.WebGL.decompressionFallback = Pages;
        PlayerSettings.WebGL.dataCaching = true;
        PlayerSettings.WebGL.exceptionSupport = WebGLExceptionSupport.ExplicitlyThrownExceptionsOnly;

        if (Directory.Exists(OutputPath)) Directory.Delete(OutputPath, true);

        var options = new BuildPlayerOptions
        {
            scenes = new[] { "Assets/Scenes/MainScene.unity" },
            locationPathName = OutputPath,
            target = BuildTarget.WebGL,
            options = BuildOptions.None
        };

        BuildReport report = BuildPipeline.BuildPlayer(options);
        var summary = report.summary;
        Debug.Log("[ViaLimpiaBuild] Resultado: " + summary.result +
                  " · tamaño: " + (summary.totalSize / (1024f * 1024f)).ToString("F1") + " MB" +
                  " · errores: " + summary.totalErrors +
                  " · tiempo: " + summary.totalTime);
        return summary.result == BuildResult.Succeeded;
    }
}
