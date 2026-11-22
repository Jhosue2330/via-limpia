using System.Collections;
using SubwaySurfers.Core;
using SubwaySurfers.Level;
using UnityEngine;

namespace ViaLimpia
{
    /// <summary>
    /// Espectáculo al llegar al botadero: cámara lenta, fuegos artificiales, confeti y música más baja.
    /// </summary>
    public class VictoryShow : MonoBehaviour
    {
        private bool _subscribed;
        private Coroutine _slowMo;

        private void Start() => Subscribe();

        private void Subscribe()
        {
            var gm = GameManager.Instance;
            if (gm == null || _subscribed) return;
            gm.OnLevelArrived += OnArrived;
            gm.OnGameStateChanged += OnState;
            _subscribed = true;
        }

        private void OnDestroy()
        {
            var gm = GameManager.Instance;
            if (gm == null || !_subscribed) return;
            gm.OnLevelArrived -= OnArrived;
            gm.OnGameStateChanged -= OnState;
        }

        private void OnState(GameState state)
        {
            if (state == GameState.Playing && GameManager.Instance.StateChangedFrame == Time.frameCount)
                ComboSystem.Instance?.ResetLevel();
            if (state != GameState.Playing && state != GameState.LevelComplete && _slowMo != null)
            {
                StopCoroutine(_slowMo);
                _slowMo = null;
            }
        }

        private void OnArrived()
        {
            var finish = FindFirstObjectByType<FinishZone>();
            Vector3 center = finish != null ? finish.transform.position : Vector3.forward * 4f;
            FXManager.Instance?.Celebrate(center, 7f);
            MusicManager.Instance?.Duck(0.45f, 4f);
            if (_slowMo != null) StopCoroutine(_slowMo);
            _slowMo = StartCoroutine(SlowMotion());
        }

        private IEnumerator SlowMotion()
        {
            // Un instante de cámara lenta, como en las películas.
            Time.timeScale = 0.35f;
            AudioManager.Instance?.Play(SfxType.Whoosh, 0.6f, 0.8f);
            yield return new WaitForSecondsRealtime(0.9f);
            float t = 0f;
            while (t < 0.4f)
            {
                t += Time.unscaledDeltaTime;
                var gm = GameManager.Instance;
                if (gm != null && gm.CurrentState == GameState.Paused) yield break;
                Time.timeScale = Mathf.Lerp(0.35f, 1f, t / 0.4f);
                yield return null;
            }
            Time.timeScale = 1f;
            _slowMo = null;
        }
    }
}
