using System.Collections.Generic;
using UnityEngine;

namespace SubwaySurfers.Core
{
    public enum SfxType
    {
        Coin,
        Trash,
        Jump,
        Roll,
        LaneChange,
        Crash,
        Stumble,
        PowerUp,
        Smash,
        Horn,
        Button,
        Victory,
        Star,
        Combo,
        Firework,
        Whoosh,
        Land
    }

    /// <summary>
    /// Efectos de sonido generados por código (síntesis), igual que en el juego original.
    /// No necesita archivos de audio.
    /// </summary>
    [RequireComponent(typeof(AudioSource))]
    public class AudioManager : MonoBehaviour
    {
        public static AudioManager Instance { get; private set; }

        private const int SampleRate = 44100;

        [SerializeField, Range(0f, 1f)] private float _masterVolume = 0.7f;

        private readonly Dictionary<SfxType, AudioClip> _clips = new Dictionary<SfxType, AudioClip>();
        private AudioSource _source;
        private System.Random _random = new System.Random(1234);

        private void Awake()
        {
            if (Instance != null && Instance != this) { Destroy(this); return; }
            Instance = this;
            _source = GetComponent<AudioSource>();
            _source.playOnAwake = false;
            _source.spatialBlend = 0f;
            BuildClips();
        }

        public void Play(SfxType type, float volume = 1f, float pitch = 1f)
        {
            if (MusicManager.Instance != null && !MusicManager.Instance.SoundOn) return;
            if (!_clips.TryGetValue(type, out var clip) || clip == null) return;
            // Un AudioSource por tono: así el cambio de pitch no afecta a sonidos que aún suenan.
            var src = GetSource(pitch);
            src.PlayOneShot(clip, volume * _masterVolume * ViaLimpia.GameSettings.SfxVolume);
        }

        private readonly List<AudioSource> _pitchSources = new List<AudioSource>();

        private AudioSource GetSource(float pitch)
        {
            if (Mathf.Approximately(pitch, 1f)) { _source.pitch = 1f; return _source; }
            foreach (var s in _pitchSources)
                if (!s.isPlaying) { s.pitch = pitch; return s; }
            if (_pitchSources.Count >= 8) { _pitchSources[0].pitch = pitch; return _pitchSources[0]; }
            var extra = gameObject.AddComponent<AudioSource>();
            extra.playOnAwake = false;
            extra.spatialBlend = 0f;
            extra.pitch = pitch;
            _pitchSources.Add(extra);
            return extra;
        }

        private void BuildClips()
        {
            BuildSynthClips();
            // Enchufe para Antigravity: si existe Resources/audio/sfx/<Nombre>.ogg (o .wav),
            // reemplaza al sonido sintetizado. Nombres: Coin, Trash, Jump, Roll, LaneChange,
            // Crash, Stumble, PowerUp, Smash, Horn, Button, Victory, Star, Combo, Firework, Whoosh.
            foreach (SfxType t in System.Enum.GetValues(typeof(SfxType)))
            {
                var custom = Resources.Load<AudioClip>("audio/sfx/" + t);
                if (custom != null) _clips[t] = custom;
            }
        }

        private void BuildSynthClips()
        {
            _clips[SfxType.Coin] = Notes("coin", new[] { 988f, 1319f }, new[] { 0.05f, 0.12f }, 0.35f);
            _clips[SfxType.Trash] = Notes("trash", new[] { 660f, 880f, 1175f }, new[] { 0.04f, 0.04f, 0.1f }, 0.3f);
            _clips[SfxType.Jump] = Sweep("jump", 300f, 700f, 0.18f, 0.35f, 0f);
            _clips[SfxType.Roll] = Sweep("roll", 500f, 180f, 0.2f, 0.3f, 0.25f);
            _clips[SfxType.LaneChange] = Sweep("lane", 400f, 550f, 0.08f, 0.2f, 0.4f);
            _clips[SfxType.Crash] = Sweep("crash", 220f, 50f, 0.5f, 0.6f, 0.8f);
            _clips[SfxType.Stumble] = Sweep("stumble", 260f, 120f, 0.22f, 0.45f, 0.5f);
            _clips[SfxType.PowerUp] = Notes("powerup", new[] { 523f, 659f, 784f, 1047f }, new[] { 0.07f, 0.07f, 0.07f, 0.18f }, 0.35f);
            _clips[SfxType.Smash] = Sweep("smash", 180f, 60f, 0.35f, 0.6f, 0.9f);
            _clips[SfxType.Horn] = Chord("horn", new[] { 311f, 370f }, 0.7f, 0.35f);
            _clips[SfxType.Button] = Notes("button", new[] { 880f }, new[] { 0.05f }, 0.25f);
            _clips[SfxType.Victory] = Notes("victory", new[] { 523f, 659f, 784f, 659f, 784f, 1047f }, new[] { 0.12f, 0.12f, 0.12f, 0.1f, 0.1f, 0.4f }, 0.4f);
            _clips[SfxType.Star] = Notes("star", new[] { 1175f, 1568f }, new[] { 0.06f, 0.2f }, 0.35f);
            _clips[SfxType.Combo] = Notes("combo", new[] { 784f, 1047f, 1319f }, new[] { 0.05f, 0.05f, 0.14f }, 0.3f);
            _clips[SfxType.Firework] = Sweep("firework", 900f, 120f, 0.7f, 0.5f, 0.85f);
            _clips[SfxType.Whoosh] = Sweep("whoosh", 200f, 900f, 0.35f, 0.25f, 0.95f);
            _clips[SfxType.Land] = Sweep("land", 140f, 60f, 0.12f, 0.35f, 0.7f);
        }

        // ---------------- Síntesis ----------------
        private AudioClip CreateClip(string name, float[] data)
        {
            var clip = AudioClip.Create(name, data.Length, 1, SampleRate, false);
            clip.SetData(data, 0);
            return clip;
        }

        private AudioClip Notes(string name, float[] freqs, float[] durations, float volume)
        {
            float total = 0f;
            foreach (var d in durations) total += d;
            var data = new float[Mathf.CeilToInt(total * SampleRate)];
            int offset = 0;
            for (int n = 0; n < freqs.Length; n++)
            {
                int len = Mathf.CeilToInt(durations[n] * SampleRate);
                for (int i = 0; i < len && offset + i < data.Length; i++)
                {
                    float t = i / (float)SampleRate;
                    float env = Mathf.Clamp01(1f - i / (float)len) * Mathf.Clamp01(i / 200f);
                    float s = Mathf.Sin(2f * Mathf.PI * freqs[n] * t) + 0.3f * Mathf.Sin(4f * Mathf.PI * freqs[n] * t);
                    data[offset + i] = s * env * volume;
                }
                offset += len;
            }
            return CreateClip(name, data);
        }

        private AudioClip Sweep(string name, float fromFreq, float toFreq, float duration, float volume, float noiseAmount)
        {
            int len = Mathf.CeilToInt(duration * SampleRate);
            var data = new float[len];
            float phase = 0f;
            for (int i = 0; i < len; i++)
            {
                float k = i / (float)len;
                float f = Mathf.Lerp(fromFreq, toFreq, k);
                phase += 2f * Mathf.PI * f / SampleRate;
                float env = (1f - k) * Mathf.Clamp01(i / 150f);
                float tone = Mathf.Sin(phase);
                float noise = (float)(_random.NextDouble() * 2.0 - 1.0);
                data[i] = Mathf.Lerp(tone, noise, noiseAmount) * env * volume;
            }
            return CreateClip(name, data);
        }

        private AudioClip Chord(string name, float[] freqs, float duration, float volume)
        {
            int len = Mathf.CeilToInt(duration * SampleRate);
            var data = new float[len];
            for (int i = 0; i < len; i++)
            {
                float t = i / (float)SampleRate;
                float env = Mathf.Clamp01(i / 800f) * Mathf.Clamp01((len - i) / 2000f);
                float s = 0f;
                foreach (var f in freqs)
                {
                    // Onda cuadrada suave (tipo bocina).
                    s += Mathf.Sign(Mathf.Sin(2f * Mathf.PI * f * t)) * 0.5f + Mathf.Sin(2f * Mathf.PI * f * t) * 0.5f;
                }
                data[i] = s / freqs.Length * env * volume;
            }
            return CreateClip(name, data);
        }
    }
}
