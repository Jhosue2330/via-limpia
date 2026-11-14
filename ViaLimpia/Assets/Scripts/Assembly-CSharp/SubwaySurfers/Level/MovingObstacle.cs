using SubwaySurfers.Core;
using UnityEngine;

namespace SubwaySurfers.Level
{
    /// <summary>
    /// Tren que viene en sentido contrario: además de moverse con el mundo, avanza con su propia velocidad.
    /// Toca la bocina cuando se acerca.
    /// </summary>
    [RequireComponent(typeof(Obstacle))]
    public class MovingObstacle : MonoBehaviour, IPooledObject
    {
        [SerializeField] private float _relativeSpeed = 9f;
        [SerializeField] private float _hornDistance = 45f;

        private bool _hornPlayed;
        private Obstacle _obstacle;

        public float RelativeSpeed => _relativeSpeed;

        /// <summary>Velocidad extra que el LevelSpawner suma al mover este objeto.</summary>
        public float ExtraSpeed { get; set; }

        private void Awake() => _obstacle = GetComponent<Obstacle>();

        public void OnObjectSpawn()
        {
            _hornPlayed = false;
            ExtraSpeed = _relativeSpeed;
        }

        private void Update()
        {
            if (_hornPlayed || _obstacle == null) return;
            if (_obstacle.NearZ > 0f && _obstacle.NearZ < _hornDistance)
            {
                _hornPlayed = true;
                AudioManager.Instance?.Play(SfxType.Horn, 0.5f);
            }
        }
    }
}
