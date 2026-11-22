using SubwaySurfers.Core;
using SubwaySurfers.Level;
using SubwaySurfers.Player;
using UnityEngine;

namespace SubwaySurfers.Pickups
{
    /// <summary>
    /// Recolectable: la basura (Trash_*) y la moneda (Coin). La basura cuenta para las estrellas.
    /// Gira, puede ser atraída por el imán y se recoge al acercarse Piru.
    /// </summary>
    public class Coin : TrackObject, IPooledObject
    {
        /// <summary>Se dispara al recoger (moneda o basura). bool = cuenta como basura.</summary>
        public static event System.Action<Coin, bool> Collected;

        [SerializeField] private Transform _visual;
        [SerializeField] private float _rotationSpeed = 120f;
        [SerializeField] private float _collectDistance = 1.15f;

        private Collider _collider;
        private bool _isBeingAttracted;
        private bool _collected;
        private Transform _attractTarget;
        private float _attractSpeed;
        private float _baseYaw;

        public bool IsBeingAttracted => _isBeingAttracted;
        public override bool FollowsTrack => !_isBeingAttracted;
        public bool CountsForStars { get; set; } = true;
        public bool IsTrash => gameObject.name.StartsWith("Trash");

        private void Awake()
        {
            if (_visual == null) _visual = transform.Find("Visual");
            _collider = GetComponent<Collider>();
            if (_collider != null) _collider.isTrigger = true;
        }

        public void OnObjectSpawn()
        {
            _isBeingAttracted = false;
            _collected = false;
            _attractTarget = null;
            _baseYaw = Random.Range(0f, 360f);
            if (_visual != null) _visual.localRotation = Quaternion.Euler(0f, _baseYaw, 0f);
        }

        public void AttractTowards(Transform target, float speed)
        {
            _attractTarget = target;
            _attractSpeed = speed;
            _isBeingAttracted = true;
        }

        private void Update()
        {
            if (_collected) return;
            if (_visual != null) _visual.Rotate(0f, _rotationSpeed * Time.deltaTime, 0f, Space.Self);

            var player = PlayerController.Instance;
            if (player == null) return;

            if (_isBeingAttracted && _attractTarget != null)
            {
                Vector3 target = _attractTarget.position + Vector3.up * 0.9f;
                transform.position = Vector3.MoveTowards(transform.position, target, _attractSpeed * Time.deltaTime);
            }

            // Recoger por distancia (más fiable que la física con el mundo moviéndose).
            Vector3 p = player.transform.position;
            Vector3 c = transform.position;
            float dx = Mathf.Abs(c.x - p.x);
            float dz = Mathf.Abs(c.z - p.z);
            float dy = c.y - p.y;
            if (dx < _collectDistance && dz < _collectDistance && dy > -0.6f && dy < 2.4f) Collect();
        }

        private void OnTriggerEnter(Collider other)
        {
            if (!_collected && other.GetComponent<PlayerController>() != null) Collect();
        }

        private void Collect()
        {
            if (_collected) return;
            var gm = GameManager.Instance;
            if (gm == null || gm.CurrentState != GameState.Playing) return;
            _collected = true;
            bool trash = CountsForStars && IsTrash;
            gm.AddCoins(1, trash);
            // El sonido (con tono que sube en los combos) lo pone ViaLimpia.ComboSystem.
            if (Collected != null) Collected.Invoke(this, trash);
            else AudioManager.Instance?.Play(IsTrash ? SfxType.Trash : SfxType.Coin, 0.5f, Random.Range(0.95f, 1.1f));
            LevelSpawner.Instance?.Despawn(this);
        }
    }
}
