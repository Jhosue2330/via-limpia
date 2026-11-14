using System;
using System.Collections;
using System.Collections.Generic;
using SubwaySurfers.Core;
using SubwaySurfers.Level;
using SubwaySurfers.Pickups;
using SubwaySurfers.Player;
using UnityEngine;

namespace SubwaySurfers.PowerUps
{
    public enum PowerUpType
    {
        CoinMagnet,
        Jetpack,
        SuperSneakers,
        ScoreMultiplier,
        Hoverboard
    }

    /// <summary>
    /// Power-ups: imán de basura, jetpack, zapatillas de súper salto, multiplicador x2
    /// y la tabla (tecla E), que funciona como escudo de un golpe.
    /// </summary>
    public class PowerUpManager : MonoBehaviour
    {
        public static PowerUpManager Instance { get; private set; }

        public event Action<PowerUpType> OnPowerUpActivated;
        public event Action<PowerUpType> OnPowerUpEnded;

        [Header("Referencias")]
        [SerializeField] private PlayerController _playerController;
        [SerializeField] private Transform _playerTransform;

        [Header("Imán")]
        [SerializeField] private float _magnetDuration = 10f;
        [SerializeField] private float _magnetRadius = 9f;
        [SerializeField] private float _magnetAttractSpeed = 28f;

        [Header("Jetpack")]
        [SerializeField] private float _jetpackDuration = 8f;
        [SerializeField] private float _jetpackFlightHeight = 9f;
        [SerializeField] private GameObject _jetpackModel;

        [Header("Otros")]
        [SerializeField] private float _sneakersDuration = 10f;
        [SerializeField] private float _multiplierDuration = 12f;
        [SerializeField] private float _hoverboardDuration = 30f;
        [SerializeField] private GameObject _hoverboardModel;

        private readonly Dictionary<PowerUpType, float> _remaining = new Dictionary<PowerUpType, float>();
        private readonly Dictionary<PowerUpType, float> _durations = new Dictionary<PowerUpType, float>();
        private bool _isJetpackActive;
        private bool _hasShield;
        private Coroutine _jetpackCoroutine;

        public bool IsMagnetActive => IsActive(PowerUpType.CoinMagnet);
        public bool IsJetpackActive => _isJetpackActive;
        public bool IsSneakersActive => IsActive(PowerUpType.SuperSneakers);
        public bool IsMultiplierActive => IsActive(PowerUpType.ScoreMultiplier);
        public bool HasShield => _hasShield;

        private void Awake()
        {
            if (Instance != null && Instance != this) { Destroy(this); return; }
            Instance = this;
        }

        private void Start()
        {
            if (_playerController == null) _playerController = FindFirstObjectByType<PlayerController>();
            if (_playerTransform == null && _playerController != null) _playerTransform = _playerController.transform;
            var model = _playerController != null ? _playerController.ModelRoot : null;

            if (_hoverboardModel == null && model != null)
            {
                var hb = model.Find("Hoverboard");
                if (hb != null) _hoverboardModel = hb.gameObject;
            }
            if (_jetpackModel == null && model != null) _jetpackModel = BuildJetpackModel(model);

            _durations[PowerUpType.CoinMagnet] = _magnetDuration;
            _durations[PowerUpType.Jetpack] = _jetpackDuration;
            _durations[PowerUpType.SuperSneakers] = _sneakersDuration;
            _durations[PowerUpType.ScoreMultiplier] = _multiplierDuration;
            _durations[PowerUpType.Hoverboard] = _hoverboardDuration;
            ResetAll();
        }

        /// <summary>Crea la mochila jetpack copiando la parte visual del power-up.</summary>
        private GameObject BuildJetpackModel(Transform model)
        {
            var pooler = ObjectPooler.Instance;
            var prefab = pooler != null ? pooler.GetPrefab("PU_Jetpack") : null;
            if (prefab == null) return null;
            var visual = prefab.transform.Find("Visual");
            var go = Instantiate(visual != null ? visual.gameObject : prefab, model);
            go.name = "JetpackEnEspalda";
            foreach (var c in go.GetComponentsInChildren<Collider>(true)) Destroy(c);
            foreach (var mb in go.GetComponentsInChildren<MonoBehaviour>(true)) Destroy(mb);
            go.transform.localPosition = new Vector3(0f, 1.15f, -0.38f);
            go.transform.localRotation = Quaternion.identity;
            go.transform.localScale = Vector3.one * 0.9f;
            go.SetActive(false);
            return go;
        }

        public void ResetAll()
        {
            if (_jetpackCoroutine != null) StopCoroutine(_jetpackCoroutine);
            _jetpackCoroutine = null;
            _remaining.Clear();
            _isJetpackActive = false;
            _hasShield = false;
            if (_jetpackModel != null) _jetpackModel.SetActive(false);
            if (_hoverboardModel != null) _hoverboardModel.SetActive(false);
            GameManager.Instance?.SetScoreBoost(1f);
        }

        private void Update()
        {
            var gm = GameManager.Instance;
            if (gm == null || gm.CurrentState != GameState.Playing) return;
            TickTimer(Time.deltaTime);
            if (IsMagnetActive) ApplyMagnetField();
        }

        // ---------------- Activación ----------------
        public void Activate(PowerUpType type)
        {
            switch (type)
            {
                case PowerUpType.CoinMagnet: ActivateMagnet(); break;
                case PowerUpType.Jetpack: ActivateJetpack(); break;
                case PowerUpType.SuperSneakers: StartTimer(type); break;
                case PowerUpType.ScoreMultiplier:
                    StartTimer(type);
                    GameManager.Instance?.SetScoreBoost(2f);
                    break;
                case PowerUpType.Hoverboard: TryActivateHoverboard(); return;
            }
            AudioManager.Instance?.Play(SfxType.PowerUp);
            OnPowerUpActivated?.Invoke(type);
        }

        public bool IsActive(PowerUpType type) => _remaining.TryGetValue(type, out float r) && r > 0f;

        private void StartTimer(PowerUpType type)
        {
            _remaining[type] = _durations.TryGetValue(type, out float d) ? d : 10f;
        }

        private void TickTimer(float dt)
        {
            if (_remaining.Count == 0) return;
            var keys = new List<PowerUpType>(_remaining.Keys);
            foreach (var k in keys)
            {
                if (_remaining[k] <= 0f) continue;
                _remaining[k] -= dt;
                if (_remaining[k] <= 0f) EndPowerUp(k);
            }
        }

        private void EndPowerUp(PowerUpType type)
        {
            _remaining[type] = 0f;
            switch (type)
            {
                case PowerUpType.ScoreMultiplier: GameManager.Instance?.SetScoreBoost(1f); break;
                case PowerUpType.Jetpack:
                    _isJetpackActive = false;
                    _playerController?.EndJetpack();
                    if (_jetpackModel != null) _jetpackModel.SetActive(false);
                    break;
                case PowerUpType.Hoverboard:
                    _hasShield = false;
                    if (_hoverboardModel != null) _hoverboardModel.SetActive(false);
                    break;
            }
            OnPowerUpEnded?.Invoke(type);
        }

        /// <summary>Tiempo restante de 0 a 1 (para las barras del HUD).</summary>
        public float GetRemainingNormalized(PowerUpType type)
        {
            if (!_remaining.TryGetValue(type, out float r) || r <= 0f) return 0f;
            float d = _durations.TryGetValue(type, out float dd) ? dd : 1f;
            return Mathf.Clamp01(r / d);
        }

        public void StopForLevelEnd()
        {
            var keys = new List<PowerUpType>(_remaining.Keys);
            foreach (var k in keys)
                if (_remaining[k] > 0f) EndPowerUp(k);
        }

        // ---------------- Imán ----------------
        public void ActivateMagnet() => StartTimer(PowerUpType.CoinMagnet);

        private void ApplyMagnetField()
        {
            var spawner = LevelSpawner.Instance;
            if (spawner == null || _playerTransform == null) return;
            Vector3 p = _playerTransform.position + Vector3.up * 0.9f;
            float r2 = _magnetRadius * _magnetRadius;
            var pickups = spawner.ActivePickups;
            for (int i = 0; i < pickups.Count; i++)
            {
                var c = pickups[i] as Coin;
                if (c == null || !c.isActiveAndEnabled || c.IsBeingAttracted) continue;
                if ((c.transform.position - p).sqrMagnitude <= r2) c.AttractTowards(_playerTransform, _magnetAttractSpeed);
            }
        }

        // ---------------- Jetpack ----------------
        public void ActivateJetpack()
        {
            if (_jetpackCoroutine != null) StopCoroutine(_jetpackCoroutine);
            _jetpackCoroutine = StartCoroutine(JetpackRoutine());
        }

        private IEnumerator JetpackRoutine()
        {
            _isJetpackActive = true;
            StartTimer(PowerUpType.Jetpack);
            if (_jetpackModel != null) _jetpackModel.SetActive(true);
            SetJetpackCollisions(true);
            _playerController?.BeginJetpack(_jetpackFlightHeight);
            LevelSpawner.Instance?.SpawnSkyCoins(_jetpackFlightHeight, _jetpackDuration);
            while (_isJetpackActive) yield return null;
            SetJetpackCollisions(false);
            _jetpackCoroutine = null;
        }

        /// <summary>Durante el vuelo el PlayerController ignora los obstáculos.</summary>
        private void SetJetpackCollisions(bool ignore) { }

        // ---------------- Tabla (escudo) ----------------
        public bool TryActivateHoverboard()
        {
            var gm = GameManager.Instance;
            if (gm == null || gm.CurrentState != GameState.Playing) return false;
            if (_hasShield) return false;
            if (!gm.TryConsumeHoverboard())
            {
                UI.UIManager.Instance?.ShowToast("No tienes tablas. ¡Cómpralas en la tienda!");
                return false;
            }
            ActivateHoverboard();
            return true;
        }

        private void ActivateHoverboard()
        {
            _hasShield = true;
            StartTimer(PowerUpType.Hoverboard);
            if (_hoverboardModel != null) _hoverboardModel.SetActive(true);
            AudioManager.Instance?.Play(SfxType.PowerUp);
            OnPowerUpActivated?.Invoke(PowerUpType.Hoverboard);
        }

        public void ConsumeShield()
        {
            if (!_hasShield) return;
            DestroyHoverboard();
        }

        private void DestroyHoverboard()
        {
            EndPowerUp(PowerUpType.Hoverboard);
            UI.UIManager.Instance?.ShowToast("¡La tabla te salvó!");
        }
    }
}
