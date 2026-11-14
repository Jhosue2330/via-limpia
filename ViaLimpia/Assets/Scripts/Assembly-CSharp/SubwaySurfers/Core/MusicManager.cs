using System.Collections;
using UnityEngine;

namespace SubwaySurfers.Core
{
    /// <summary>
    /// Música de menú y de juego (Resources/audio/SonidoMenu y SonidoJuego) con fundido cruzado.
    /// </summary>
    public class MusicManager : MonoBehaviour
    {
        public static MusicManager Instance { get; private set; }

        private const string KeySoundOn = "VL_SoundOn";

        [SerializeField] private string _menuClipPath = "audio/SonidoMenu";
        [SerializeField] private string _gameClipPath = "audio/SonidoJuego";
        [SerializeField, Range(0f, 1f)] private float _musicVolume = 0.45f;
        [SerializeField] private float _fadeTime = 0.8f;

        private AudioSource _menuSource;
        private AudioSource _gameSource;
        private Coroutine _fade;
        private bool _subscribed;

        public bool SoundOn
        {
            get => PlayerPrefs.GetInt(KeySoundOn, 1) == 1;
            set
            {
                PlayerPrefs.SetInt(KeySoundOn, value ? 1 : 0);
                PlayerPrefs.Save();
                AudioListener.volume = value ? 1f : 0f;
            }
        }

        private void Awake()
        {
            if (Instance != null && Instance != this) { Destroy(this); return; }
            Instance = this;
            _menuSource = CreateSource("MusicaMenu", _menuClipPath);
            _gameSource = CreateSource("MusicaJuego", _gameClipPath);
            AudioListener.volume = SoundOn ? 1f : 0f;
        }

        private void OnEnable() => TrySubscribe();

        private void Start()
        {
            TrySubscribe();
            OnStateChanged(GameManager.Instance != null ? GameManager.Instance.CurrentState : GameState.MainMenu);
        }

        private void OnDisable()
        {
            if (_subscribed && GameManager.Instance != null) GameManager.Instance.OnGameStateChanged -= OnStateChanged;
            _subscribed = false;
        }

        private void TrySubscribe()
        {
            if (_subscribed || GameManager.Instance == null) return;
            GameManager.Instance.OnGameStateChanged += OnStateChanged;
            _subscribed = true;
        }

        private AudioSource CreateSource(string name, string path)
        {
            var go = new GameObject(name);
            go.transform.SetParent(transform, false);
            var src = go.AddComponent<AudioSource>();
            src.clip = Resources.Load<AudioClip>(path);
            src.loop = true;
            src.playOnAwake = false;
            src.volume = 0f;
            src.spatialBlend = 0f;
            if (src.clip == null) Debug.LogWarning("[MusicManager] No se encontró la música: Resources/" + path);
            return src;
        }

        private void OnStateChanged(GameState state)
        {
            bool menu = state == GameState.MainMenu;
            if (menu) FadeTo(_musicVolume, 0f);
            else if (state == GameState.Playing) FadeTo(0f, _musicVolume);
            else if (state == GameState.Paused) FadeTo(0f, _musicVolume * 0.35f);
            else FadeTo(0f, _musicVolume * 0.6f);
        }

        public void FadeTo(float mainVolume, float otherVolume)
        {
            if (_fade != null) StopCoroutine(_fade);
            _fade = StartCoroutine(FadeRoutine(mainVolume, otherVolume));
        }

        private IEnumerator FadeRoutine(float mainTarget, float otherTarget)
        {
            if (mainTarget > 0f && !_menuSource.isPlaying && _menuSource.clip != null) _menuSource.Play();
            if (otherTarget > 0f && !_gameSource.isPlaying && _gameSource.clip != null) _gameSource.Play();

            float mainStart = _menuSource.volume;
            float otherStart = _gameSource.volume;
            float t = 0f;
            while (t < _fadeTime)
            {
                t += Time.unscaledDeltaTime;
                float k = Mathf.Clamp01(t / _fadeTime);
                _menuSource.volume = Mathf.Lerp(mainStart, mainTarget, k);
                _gameSource.volume = Mathf.Lerp(otherStart, otherTarget, k);
                yield return null;
            }
            if (mainTarget <= 0f) _menuSource.Pause();
            if (otherTarget <= 0f) _gameSource.Pause();
            _fade = null;
        }
    }
}
