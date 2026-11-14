using SubwaySurfers.Core;
using SubwaySurfers.Level;
using SubwaySurfers.Player;
using SubwaySurfers.PowerUps;
using UnityEngine;

namespace SubwaySurfers.Pickups
{
    /// <summary>
    /// Power-up en la vía (PU_Magnet, PU_Jetpack, PU_Sneakers, PU_Multiplier).
    /// Flota arriba y abajo y gira; se activa al tocarlo.
    /// </summary>
    public class PowerUpPickup : TrackObject, IPooledObject
    {
        [SerializeField] private PowerUpType _type = PowerUpType.CoinMagnet;
        [SerializeField] private Transform _visual;
        [SerializeField] private float _bobAmplitude = 0.25f;
        [SerializeField] private float _rotationSpeed = 90f;
        [SerializeField] private float _collectDistance = 1.2f;

        private Vector3 _visualBasePos;
        private bool _collected;

        public PowerUpType Type => _type;

        private void Awake()
        {
            if (_visual == null) _visual = transform.Find("Visual");
            if (_visual != null) _visualBasePos = _visual.localPosition;
            var col = GetComponent<Collider>();
            if (col != null) col.isTrigger = true;

            // Deducir el tipo por el nombre del prefab.
            string n = gameObject.name;
            if (n.Contains("Jetpack")) _type = PowerUpType.Jetpack;
            else if (n.Contains("Magnet")) _type = PowerUpType.CoinMagnet;
            else if (n.Contains("Sneakers")) _type = PowerUpType.SuperSneakers;
            else if (n.Contains("Multiplier")) _type = PowerUpType.ScoreMultiplier;
        }

        public void OnObjectSpawn() => _collected = false;

        private void Update()
        {
            if (_collected) return;
            if (_visual != null)
            {
                _visual.localPosition = _visualBasePos + Vector3.up * Mathf.Sin(Time.time * 3f) * _bobAmplitude;
                _visual.Rotate(0f, _rotationSpeed * Time.deltaTime, 0f, Space.World);
            }

            var player = PlayerController.Instance;
            if (player == null) return;
            Vector3 d = transform.position - player.transform.position;
            if (Mathf.Abs(d.x) < _collectDistance && Mathf.Abs(d.z) < _collectDistance && d.y > -0.5f && d.y < 2.5f)
                Collect();
        }

        private void OnTriggerEnter(Collider other)
        {
            if (!_collected && other.GetComponent<PlayerController>() != null) Collect();
        }

        private void Collect()
        {
            var gm = GameManager.Instance;
            if (gm == null || gm.CurrentState != GameState.Playing) return;
            _collected = true;
            PowerUpManager.Instance?.Activate(_type);
            LevelSpawner.Instance?.Despawn(this);
        }
    }
}
