using System.Collections;
using System.Collections.Generic;
using SubwaySurfers.Core;
using SubwaySurfers.Level;
using SubwaySurfers.Pickups;
using SubwaySurfers.Player;
using SubwaySurfers.PowerUps;
using UnityEngine;

namespace ViaLimpia
{
    /// <summary>
    /// Efectos de partículas creados por código: brillo al recoger basura, polvo al correr,
    /// aterrizajes, jetpack, imán, escudo, líneas de velocidad, choque, fuegos artificiales,
    /// confeti 3D y ambiente (motas de luz de día, luciérnagas de noche).
    /// </summary>
    public class FXManager : MonoBehaviour
    {
        public static FXManager Instance { get; private set; }

        private Material _add, _alpha;
        private ParticleSystem _sparkle, _ring, _dust, _puff, _jetFlame, _magnet, _shield, _speed, _crash, _confetti, _ambient;
        private readonly List<ParticleSystem> _fireworks = new List<ParticleSystem>();
        private readonly Queue<TextMesh> _popups = new Queue<TextMesh>();
        private Font _font;
        private PlayerController _player;
        private Camera _cam;
        private bool _subscribed;

        private static readonly Color[] FireColors =
        {
            new Color(1f, 0.85f, 0.2f), new Color(0.2f, 0.9f, 0.4f), new Color(1f, 0.3f, 0.3f),
            new Color(0.3f, 0.6f, 1f), new Color(1f, 0.45f, 0.9f), new Color(1f, 0.6f, 0.15f)
        };

        private void Awake()
        {
            Instance = this;
            _add = Resources.Load<Material>("FX/Particula");
            _alpha = Resources.Load<Material>("FX/ParticulaAlpha");
            _font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            if (_add == null || _alpha == null) { Debug.LogWarning("[FX] Faltan materiales en Resources/FX"); enabled = false; return; }

            _sparkle = Make("Brillo", _add, 0.5f, 6f, 0.28f, 0f, 60, ParticleSystemShapeType.Sphere, 0.3f);
            _ring = Make("Anillo", _add, 0.35f, 0f, 1.4f, 0f, 4, ParticleSystemShapeType.Sphere, 0.01f);
            SetSizeCurve(_ring, AnimationCurve.EaseInOut(0f, 0.3f, 1f, 1.6f));
            _dust = Make("Polvo", _alpha, 0.7f, 1.2f, 0.55f, -0.1f, 120, ParticleSystemShapeType.Circle, 0.25f);
            _puff = Make("Aterrizaje", _alpha, 0.55f, 3.2f, 0.7f, 0f, 60, ParticleSystemShapeType.Circle, 0.35f);
            _jetFlame = Make("LlamaJetpack", _add, 0.35f, 7f, 0.45f, 0f, 200, ParticleSystemShapeType.Cone, 0.08f);
            _magnet = Make("Iman", _add, 0.8f, 0.4f, 0.22f, 0f, 120, ParticleSystemShapeType.Circle, 1.6f);
            _shield = Make("Escudo", _add, 0.6f, 0.6f, 0.2f, -0.2f, 120, ParticleSystemShapeType.Sphere, 1.0f);
            _speed = Make("Velocidad", _add, 0.45f, 0f, 0.08f, 0f, 200, ParticleSystemShapeType.Box, 1f);
            _crash = Make("Choque", _add, 0.8f, 7f, 0.35f, 0.6f, 80, ParticleSystemShapeType.Sphere, 0.4f);
            // Confeti: papelitos de color sólido (sin textura suave).
            var paper = new Material(_alpha);
            paper.SetTexture("_MainTex", Texture2D.whiteTexture);
            _confetti = Make("Confeti", paper, 3.5f, 5f, 0.13f, 0.3f, 500, ParticleSystemShapeType.Box, 1f);
            var csh = _confetti.shape; csh.scale = new Vector3(7f, 1f, 4f);
            _ambient = Make("Ambiente", _add, 6f, 0.3f, 0.12f, -0.01f, 160, ParticleSystemShapeType.Box, 1f);

            Configure();
            for (int i = 0; i < 5; i++) _fireworks.Add(MakeFirework(i));
        }

        private void Start()
        {
            _player = PlayerController.Instance;
            _cam = Camera.main;
            if (_player != null)
            {
                _dust.transform.SetParent(_player.transform, false);
                _dust.transform.localPosition = new Vector3(0f, 0.05f, -0.2f);
                _jetFlame.transform.SetParent(_player.transform, false);
                _jetFlame.transform.localPosition = new Vector3(0f, 0.75f, -0.45f);
                _jetFlame.transform.localRotation = Quaternion.Euler(90f, 0f, 0f);
                _magnet.transform.SetParent(_player.transform, false);
                _magnet.transform.localPosition = new Vector3(0f, 0.9f, 0f);
                _magnet.transform.localRotation = Quaternion.Euler(90f, 0f, 0f);
                _shield.transform.SetParent(_player.transform, false);
                _shield.transform.localPosition = new Vector3(0f, 0.9f, 0f);
            }
            if (_cam != null)
            {
                _speed.transform.SetParent(_cam.transform, false);
                _speed.transform.localPosition = new Vector3(0f, 0f, 14f);
                _ambient.transform.SetParent(_cam.transform, false);
                _ambient.transform.localPosition = new Vector3(0f, 1f, 18f);
            }

            PlayerController.Jumped += OnJumped;
            PlayerController.Landed += OnLanded;
            PlayerController.Crashed += OnCrashed;
            Coin.Collected += OnCollected;
            var power = PowerUpManager.Instance;
            if (power != null) power.OnPowerUpActivated += OnPowerUp;
            _subscribed = true;
        }

        private void OnDestroy()
        {
            if (!_subscribed) return;
            PlayerController.Jumped -= OnJumped;
            PlayerController.Landed -= OnLanded;
            PlayerController.Crashed -= OnCrashed;
            Coin.Collected -= OnCollected;
            if (PowerUpManager.Instance != null) PowerUpManager.Instance.OnPowerUpActivated -= OnPowerUp;
        }

        // ------------------------------------------------------------------
        private ParticleSystem Make(string name, Material mat, float lifetime, float speed, float size, float gravity,
                                    int max, ParticleSystemShapeType shape, float radius)
        {
            var go = new GameObject("FX_" + name);
            go.transform.SetParent(transform, false);
            var ps = go.AddComponent<ParticleSystem>();
            ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            var main = ps.main;
            main.playOnAwake = false;
            main.loop = false;
            main.duration = 1f;
            main.startLifetime = new ParticleSystem.MinMaxCurve(lifetime * 0.6f, lifetime);
            main.startSpeed = new ParticleSystem.MinMaxCurve(speed * 0.5f, speed);
            main.startSize = new ParticleSystem.MinMaxCurve(size * 0.6f, size);
            main.gravityModifier = gravity;
            main.maxParticles = max;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.scalingMode = ParticleSystemScalingMode.Hierarchy;
            var emission = ps.emission;
            emission.rateOverTime = 0f;
            var sh = ps.shape;
            sh.shapeType = shape;
            sh.radius = radius;
            var col = ps.colorOverLifetime;
            col.enabled = true;
            var g = new Gradient();
            g.SetKeys(new[] { new GradientColorKey(Color.white, 0f), new GradientColorKey(Color.white, 1f) },
                      new[] { new GradientAlphaKey(1f, 0f), new GradientAlphaKey(0.8f, 0.6f), new GradientAlphaKey(0f, 1f) });
            col.color = g;
            var r = go.GetComponent<ParticleSystemRenderer>();
            r.sharedMaterial = mat;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            r.receiveShadows = false;
            return ps;
        }

        private static void SetSizeCurve(ParticleSystem ps, AnimationCurve curve)
        {
            var s = ps.sizeOverLifetime;
            s.enabled = true;
            s.size = new ParticleSystem.MinMaxCurve(1f, curve);
        }

        private void Configure()
        {
            SetSizeCurve(_sparkle, AnimationCurve.EaseInOut(0f, 1f, 1f, 0f));
            SetSizeCurve(_puff, AnimationCurve.EaseInOut(0f, 0.5f, 1f, 1.6f));
            SetSizeCurve(_dust, AnimationCurve.EaseInOut(0f, 0.6f, 1f, 1.4f));
            SetSizeCurve(_jetFlame, AnimationCurve.EaseInOut(0f, 1f, 1f, 0.1f));

            var dustMain = _dust.main;
            dustMain.startColor = new Color(0.7f, 0.6f, 0.48f, 0.45f);
            dustMain.loop = true;
            var puffMain = _puff.main;
            puffMain.startColor = new Color(0.8f, 0.72f, 0.6f, 0.6f);

            var jm = _jetFlame.main;
            jm.loop = true;
            jm.startColor = new ParticleSystem.MinMaxGradient(new Color(1f, 0.85f, 0.3f), new Color(1f, 0.35f, 0.05f));
            jm.simulationSpace = ParticleSystemSimulationSpace.Local;
            var jsh = _jetFlame.shape; jsh.angle = 12f;

            var mm = _magnet.main; mm.loop = true; mm.startColor = new Color(1f, 0.35f, 0.35f, 0.9f);
            mm.simulationSpace = ParticleSystemSimulationSpace.Local;
            var msh = _magnet.shape; msh.radiusThickness = 0f;
            var sm = _shield.main; sm.loop = true; sm.startColor = new Color(0.3f, 1f, 0.85f, 0.9f);
            sm.simulationSpace = ParticleSystemSimulationSpace.Local;
            var ssh = _shield.shape; ssh.radiusThickness = 0f;

            // Líneas de velocidad: partículas estiradas que vienen hacia la cámara.
            var spm = _speed.main; spm.loop = true; spm.startSpeed = 0f; spm.startColor = new Color(1f, 1f, 1f, 0.5f);
            spm.simulationSpace = ParticleSystemSimulationSpace.Local;
            var vel = _speed.velocityOverLifetime; vel.enabled = true; vel.space = ParticleSystemSimulationSpace.Local;
            vel.x = new ParticleSystem.MinMaxCurve(0f); vel.y = new ParticleSystem.MinMaxCurve(0f); vel.z = new ParticleSystem.MinMaxCurve(-60f);
            var spsh = _speed.shape; spsh.scale = new Vector3(16f, 9f, 1f);
            var spr = _speed.GetComponent<ParticleSystemRenderer>();
            spr.renderMode = ParticleSystemRenderMode.Stretch; spr.velocityScale = 0.06f; spr.lengthScale = 2f;

            var cm = _crash.main; cm.startColor = new ParticleSystem.MinMaxGradient(new Color(1f, 0.9f, 0.3f), Color.white);

            var cf = _confetti.main;
            cf.startColor = new ParticleSystem.MinMaxGradient(new Color(1f, 0.2f, 0.3f), new Color(0.2f, 0.8f, 1f));
            cf.startColor = new ParticleSystem.MinMaxGradient(Grad(FireColors)) { mode = ParticleSystemGradientMode.RandomColor };
            cf.startRotation = new ParticleSystem.MinMaxCurve(0f, 6.28f);
            var rot = _confetti.rotationOverLifetime; rot.enabled = true; rot.z = new ParticleSystem.MinMaxCurve(-6f, 6f);
            var cfr = _confetti.GetComponent<ParticleSystemRenderer>(); cfr.renderMode = ParticleSystemRenderMode.Billboard;
            var noise = _confetti.noise; noise.enabled = true; noise.strength = 1.2f; noise.frequency = 0.6f;

            var am = _ambient.main; am.loop = true; am.startSpeed = 0.2f;
            am.simulationSpace = ParticleSystemSimulationSpace.World;
            var ash = _ambient.shape; ash.scale = new Vector3(26f, 10f, 30f);
            var an = _ambient.noise; an.enabled = true; an.strength = 0.4f; an.frequency = 0.3f;
            var ae = _ambient.emission; ae.rateOverTime = 14f;
            _ambient.Play();
        }

        private static Gradient Grad(Color[] colors)
        {
            var g = new Gradient();
            var keys = new GradientColorKey[Mathf.Min(colors.Length, 8)];
            for (int i = 0; i < keys.Length; i++) keys[i] = new GradientColorKey(colors[i], i / (float)(keys.Length - 1));
            g.SetKeys(keys, new[] { new GradientAlphaKey(1f, 0f), new GradientAlphaKey(1f, 1f) });
            return g;
        }

        private ParticleSystem MakeFirework(int i)
        {
            var ps = Make("Fuego" + i, _add, 1.6f, 11f, 0.35f, 0.55f, 220, ParticleSystemShapeType.Sphere, 0.2f);
            SetSizeCurve(ps, AnimationCurve.EaseInOut(0f, 1f, 1f, 0.2f));
            var trails = ps.trails;
            trails.enabled = GameSettings.HighQuality;
            trails.lifetime = 0.25f;
            trails.minVertexDistance = 0.4f;
            trails.widthOverTrail = 0.4f;
            ps.GetComponent<ParticleSystemRenderer>().trailMaterial = _add;
            var drag = ps.limitVelocityOverLifetime; drag.enabled = true; drag.drag = 1.6f; drag.limit = 100f;
            return ps;
        }

        // ------------------------------------------------------------------
        private void Update()
        {
            var gm = GameManager.Instance;
            if (gm == null || _player == null) return;
            bool playing = gm.CurrentState == GameState.Playing;
            var spawner = LevelSpawner.Instance;
            bool running = playing && _player.IsGrounded && !_player.IsDead && spawner != null && !spawner.HasArrived;

            SetLoop(_dust, running, spawner != null ? Mathf.Lerp(18f, 40f, spawner.SpeedRatio) : 20f);
            // El polvo se queda atrás con el suelo, que avanza hacia la cámara.
            var dv = _dust.velocityOverLifetime;
            dv.enabled = true;
            dv.space = ParticleSystemSimulationSpace.World;
            float back = spawner != null ? -spawner.CurrentSpeed * 0.9f : 0f;
            dv.x = new ParticleSystem.MinMaxCurve(0f);
            dv.y = new ParticleSystem.MinMaxCurve(0.4f);
            dv.z = new ParticleSystem.MinMaxCurve(back);
            bool flying = _player.JetpackState == JetpackPhase.Flying;
            SetLoop(_jetFlame, flying && playing, 90f);
            var power = PowerUpManager.Instance;
            SetLoop(_magnet, playing && power != null && power.IsMagnetActive, 40f);
            SetLoop(_shield, playing && power != null && power.HasShield, 30f);
            float speedRatio = spawner != null ? spawner.SpeedRatio : 0f;
            bool fast = playing && (flying || speedRatio > 0.45f) && GameSettings.HighQuality;
            SetLoop(_speed, fast, flying ? 70f : Mathf.Lerp(10f, 45f, speedRatio));

            // Ambiente: motas doradas de día, luciérnagas verdes de noche.
            var atm = Atmosphere.Instance;
            var am = _ambient.main;
            am.startColor = atm != null && atm.IsNight ? new Color(0.75f, 1f, 0.45f, 0.95f) : new Color(1f, 0.95f, 0.75f, 0.45f);
        }

        private static void SetLoop(ParticleSystem ps, bool on, float rate)
        {
            var e = ps.emission;
            e.rateOverTime = on ? rate : 0f;
            if (on && !ps.isPlaying) { var m = ps.main; m.loop = true; ps.Play(); }
            else if (!on && ps.isPlaying && ps.particleCount == 0) ps.Stop();
        }

        private void Burst(ParticleSystem ps, Vector3 pos, int count, Color color)
        {
            ps.transform.position = pos;
            if (ps == _confetti)
            {
                // El confeti conserva sus colores aleatorios.
                ps.Emit(count);
                return;
            }
            var p = new ParticleSystem.EmitParams { position = pos, applyShapeToPosition = true, startColor = color };
            ps.Emit(p, count);
        }

        // ------------------------------------------------------------------
        private void OnCollected(Coin coin, bool trash)
        {
            if (coin == null) return;
            Vector3 p = coin.transform.position;
            Color c = trash ? new Color(0.45f, 1f, 0.45f) : new Color(1f, 0.85f, 0.25f);
            Burst(_sparkle, p, GameSettings.HighQuality ? 10 : 5, c);
            Burst(_ring, p, 1, c * 0.8f);
        }

        private void OnJumped(Vector3 pos) => Burst(_puff, pos, 6, new Color(0.85f, 0.78f, 0.65f, 0.5f));

        private void OnLanded(Vector3 pos)
        {
            Burst(_puff, pos, GameSettings.HighQuality ? 14 : 7, new Color(0.85f, 0.78f, 0.65f, 0.6f));
            AudioManager.Instance?.Play(SfxType.Land, 0.4f);
        }

        private void OnCrashed(Vector3 pos)
        {
            Burst(_crash, pos + Vector3.up * 1.2f, 30, Color.white);
            Burst(_puff, pos, 20, new Color(0.7f, 0.65f, 0.6f, 0.7f));
            Atmosphere.Instance?.PulseVignette(new Color(0.6f, 0f, 0f), 0.55f);
        }

        private void OnPowerUp(PowerUpType type)
        {
            if (_player == null) return;
            Color c = type == PowerUpType.CoinMagnet ? new Color(1f, 0.3f, 0.3f)
                : type == PowerUpType.Jetpack ? new Color(1f, 0.6f, 0.15f)
                : type == PowerUpType.SuperSneakers ? new Color(0.3f, 0.6f, 1f)
                : type == PowerUpType.ScoreMultiplier ? new Color(0.75f, 0.4f, 1f)
                : new Color(0.3f, 1f, 0.8f);
            Burst(_sparkle, _player.transform.position + Vector3.up, 30, c);
            Burst(_ring, _player.transform.position + Vector3.up, 2, c);
            Atmosphere.Instance?.PulseVignette(c, 0.45f);
        }

        /// <summary>Texto flotante en el mundo ("+25", "¡COMBO!").</summary>
        public void Popup(Vector3 pos, string text, Color color, float size = 1f)
        {
            TextMesh tm = _popups.Count > 6 ? _popups.Dequeue() : null;
            if (tm == null)
            {
                var go = new GameObject("Popup");
                go.transform.SetParent(transform, false);
                tm = go.AddComponent<TextMesh>();
                tm.font = _font;
                tm.GetComponent<MeshRenderer>().sharedMaterial = _font.material;
                tm.anchor = TextAnchor.MiddleCenter;
                tm.alignment = TextAlignment.Center;
                tm.fontSize = 64;
                tm.fontStyle = FontStyle.Bold;
            }
            tm.text = text;
            tm.color = color;
            tm.characterSize = 0.045f * size;
            tm.gameObject.SetActive(true);
            StartCoroutine(PopupRoutine(tm, pos));
        }

        private IEnumerator PopupRoutine(TextMesh tm, Vector3 pos)
        {
            float t = 0f;
            Color c = tm.color;
            while (t < 0.8f)
            {
                t += Time.deltaTime;
                float k = t / 0.8f;
                tm.transform.position = pos + Vector3.up * (0.6f + k * 1.4f);
                if (_cam != null) tm.transform.rotation = _cam.transform.rotation;
                float s = k < 0.15f ? Mathf.Lerp(0.4f, 1.2f, k / 0.15f) : Mathf.Lerp(1.2f, 1f, (k - 0.15f) / 0.85f);
                tm.transform.localScale = Vector3.one * s;
                tm.color = new Color(c.r, c.g, c.b, 1f - Mathf.Clamp01((k - 0.6f) / 0.4f));
                yield return null;
            }
            tm.gameObject.SetActive(false);
            _popups.Enqueue(tm);
        }

        // ------------------------------------------------------------------
        /// <summary>Espectáculo de la meta: fuegos artificiales y confeti.</summary>
        public void Celebrate(Vector3 center, float seconds)
        {
            StartCoroutine(CelebrateRoutine(center, seconds));
        }

        private IEnumerator CelebrateRoutine(Vector3 center, float seconds)
        {
            // Todo se coloca respecto a Piru para que se vea bien desde la cámara de celebración.
            if (_player != null) center = _player.transform.position;
            Burst(_confetti, center + new Vector3(0f, 6f, 2f), GameSettings.HighQuality ? 260 : 130, Color.white);
            float end = Time.unscaledTime + seconds;
            int i = 0;
            while (Time.unscaledTime < end)
            {
                var fw = _fireworks[i % _fireworks.Count];
                Vector3 pos = center + new Vector3(Random.Range(-11f, 11f), Random.Range(6f, 10f), Random.Range(24f, 36f));
                Color c = FireColors[Random.Range(0, FireColors.Length)];
                Burst(fw, pos, GameSettings.HighQuality ? 150 : 70, c * 2.2f);
                AudioManager.Instance?.Play(SfxType.Firework, 0.35f, Random.Range(0.85f, 1.15f));
                if (i % 3 == 2) Burst(_confetti, center + new Vector3(Random.Range(-2f, 2f), 6f, 2f), 70, Color.white);
                i++;
                yield return new WaitForSecondsRealtime(Random.Range(0.25f, 0.55f));
            }
        }
    }
}
