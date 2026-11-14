using System.Collections;
using System.Reflection;
using SubwaySurfers.Core;
using SubwaySurfers.Level;
using SubwaySurfers.Player;
using SubwaySurfers.PowerUps;
using SubwaySurfers.UI;
using UnityEngine;

namespace ViaLimpia.Testing
{
    /// <summary>
    /// Prueba automática: juega el tutorial, un nivel normal con power-ups y una partida con choque.
    /// Solo se crea desde el menú del editor "Vía Limpia > Prueba automática" (no afecta al juego).
    /// </summary>
    public class AutoTestDriver : MonoBehaviour
    {
        public static bool Done;
        public static int Errors;
        public static int Failures;

        private void Awake()
        {
            Done = false;
            Errors = 0;
            Failures = 0;
            Application.logMessageReceived += OnLog;
        }

        private void OnDestroy() => Application.logMessageReceived -= OnLog;

        private static void OnLog(string condition, string stackTrace, LogType type)
        {
            if (type == LogType.Exception || type == LogType.Error)
            {
                if (condition.StartsWith("[AUTOTEST]")) return;
                Errors++;
            }
        }

        private static void Log(string msg) => Debug.Log("[AUTOTEST] " + msg);

        private static void Check(bool ok, string what)
        {
            if (ok) Log("OK   " + what);
            else { Failures++; Debug.LogWarning("[AUTOTEST] FALLA " + what); }
        }

        private static void SetGodMode(bool on)
        {
            var p = PlayerController.Instance;
            if (p == null) return;
            var f = typeof(PlayerController).GetField("_godMode", BindingFlags.NonPublic | BindingFlags.Instance);
            f?.SetValue(p, on);
        }

        private IEnumerator Start()
        {
            yield return null;
            yield return null;
            var gm = GameManager.Instance;
            Check(gm != null, "GameManager existe");
            Check(UIManager.Instance != null, "UIManager existe");
            Check(LevelSpawner.Instance != null, "LevelSpawner existe");
            Check(PlayerController.Instance != null, "PlayerController existe");
            Check(PowerUpManager.Instance != null, "PowerUpManager existe");
            Check(ObjectPooler.Instance != null && ObjectPooler.Instance.HasPool("LevelChunk"), "Pool de tramos");
            Check(MenuStage.Instance != null && MenuStage.Instance.Texture != null, "MenuStage con RenderTexture");
            if (gm == null) { Done = true; yield break; }
            Check(gm.CurrentState == GameState.MainMenu, "Arranca en el menú");

            PlayerPrefs.DeleteAll();
            gm.LoadPlayerProfile();

            // 1) Tutorial completo hasta el botadero.
            SetGodMode(true);
            gm.StartLevel(1);
            yield return null;
            Check(gm.CurrentState == GameState.Playing, "Nivel 1 en juego");
            Check(gm.IsTutorialLevel, "Nivel 1 es tutorial");
            int freezes = 0;
            float t = 0f;
            var spawner = LevelSpawner.Instance;
            while (gm.CurrentState == GameState.Playing && t < 120f)
            {
                if (spawner.IsTutorialFrozen)
                {
                    freezes++;
                    Log("Tutorial pausado: " + spawner.CurrentHint.Title + " [" + spawner.CurrentHint.Keys + "]");
                    var step = spawner.CurrentHint.Step;
                    var player = PlayerController.Instance;
                    if (step == TutorialStep.Lane) player.ChangeLane(-1);
                    else if (step == TutorialStep.Jump) player.Jump();
                    else if (step == TutorialStep.Roll) player.Roll();
                }
                t += Time.unscaledDeltaTime;
                yield return null;
            }
            Check(freezes >= 3, "Tutorial mostró 3 pasos (" + freezes + ")");
            Log("Nivel 1: estado=" + gm.CurrentState + " t=" + t.ToString("F1") + "s basura=" + gm.TrashCollected + "/" + spawner.TrashSpawned +
                " puntaje=" + gm.CurrentScore + " distancia=" + gm.Distance.ToString("F0"));
            t = 0f;
            while (gm.CurrentState != GameState.LevelComplete && t < 15f) { t += Time.unscaledDeltaTime; yield return null; }
            Check(gm.CurrentState == GameState.LevelComplete, "Llegó al botadero y mostró victoria");
            Check(gm.LastStars >= 1, "Estrellas calculadas (" + gm.LastStars + ")");
            Check(spawner.HasArrived, "LevelSpawner marcó llegada");

            // 2) Nivel 5 con power-ups.
            gm.StartLevel(5);
            yield return new WaitForSeconds(2f);
            var power = PowerUpManager.Instance;
            power.Activate(PowerUpType.CoinMagnet);
            power.Activate(PowerUpType.ScoreMultiplier);
            power.Activate(PowerUpType.SuperSneakers);
            Check(power.IsMagnetActive && power.IsMultiplierActive && power.IsSneakersActive, "Imán, x2 y zapatillas activos");
            Check(gm.CurrentMultiplier == 2, "Multiplicador x2 (" + gm.CurrentMultiplier + ")");
            power.Activate(PowerUpType.Jetpack);
            yield return new WaitForSeconds(3f);
            Check(PlayerController.Instance.CurrentHeight > 5f, "Jetpack vuela (altura " + PlayerController.Instance.CurrentHeight.ToString("F1") + ")");
            yield return new WaitForSeconds(7f);
            Check(!power.IsJetpackActive, "Jetpack terminó");
            int boardsBefore = gm.Hoverboards;
            bool board = power.TryActivateHoverboard();
            Check(board && power.HasShield && gm.Hoverboards == boardsBefore - 1, "Tabla activada como escudo");
            t = 0f;
            while (gm.CurrentState == GameState.Playing && t < 120f) { t += Time.unscaledDeltaTime; yield return null; }
            Log("Nivel 5: estado=" + gm.CurrentState + " basura=" + gm.TrashCollected + "/" + spawner.TrashSpawned + " t=" + t.ToString("F1") + "s");
            t = 0f;
            while (gm.CurrentState != GameState.LevelComplete && t < 15f) { t += Time.unscaledDeltaTime; yield return null; }
            Check(gm.CurrentState == GameState.LevelComplete, "Nivel 5 completado");

            // 3) Sin protección: debe chocar en algún momento.
            SetGodMode(false);
            gm.StartLevel(10);
            t = 0f;
            while (gm.CurrentState == GameState.Playing && t < 90f) { t += Time.unscaledDeltaTime; yield return null; }
            Check(gm.CurrentState == GameState.GameOver, "Choque provoca fin de partida (" + gm.CurrentState + ", " + t.ToString("F1") + "s)");
            yield return new WaitForSecondsRealtime(1.5f);

            // 4) Menú, mapa y ventanas.
            gm.GoToMap();
            yield return null;
            Check(gm.CurrentState == GameState.MainMenu, "Volvió al menú");
            UIManager.Instance.OpenMap();
            yield return null;
            UIManager.Instance.CloseMap();
            // Dejar el avance en un estado conocido: solo hasta el nivel 2 desbloqueado.
            gm.ResetProgress();
            PlayerPrefs.SetInt("VL_MaxLevel", 2);
            gm.PlayLevelFromMenu(3);
            yield return null;
            Check(gm.CurrentState == GameState.MainMenu, "Nivel bloqueado (3) no se puede jugar");
            gm.PlayLevelFromMenu(2);
            yield return null;
            Check(gm.CurrentState == GameState.Playing && gm.CurrentLevel == 2, "Nivel 2 desde el mapa (desbloqueado)");
            gm.PauseGame();
            Check(gm.CurrentState == GameState.Paused && Time.timeScale == 0f, "Pausa");
            gm.ResumeGame();
            gm.GoToMainMenu();

            Log("Errores en consola: " + Errors + " · Fallas: " + Failures);
            Done = true;
        }
    }
}
