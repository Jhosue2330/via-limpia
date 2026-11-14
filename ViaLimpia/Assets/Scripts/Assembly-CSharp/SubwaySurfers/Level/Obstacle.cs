using SubwaySurfers.Core;
using UnityEngine;

namespace SubwaySurfers.Level
{
    public enum ObstacleType
    {
        LowBarrier,
        HighBarrier,
        Train
    }

    /// <summary>
    /// Obstáculo sobre la vía. Su caja sólida sale del BoxCollider del prefab.
    /// Los trenes se pueden recorrer por encima y algunos traen rampa.
    /// </summary>
    public class Obstacle : TrackObject, IPooledObject
    {
        [SerializeField] private ObstacleType _type = ObstacleType.LowBarrier;
        [SerializeField] private GameObject _rampObject;
        [SerializeField] private GameObject[] _variants;
        [SerializeField] private Renderer[] _tintRenderers;
        [SerializeField] private Color[] _palette;

        private float _bodyStartZ;
        private float _bodyEndZ;
        private float _solidBottom;
        private float _solidTop;
        private float _walkableTop;
        private float _halfWidth = 1.3f;
        private float _rampLength;
        private bool _hasRamp;
        private bool _geometryReady;
        private MaterialPropertyBlock _mpb;
        private static readonly int BaseColorId = Shader.PropertyToID("_BaseColor");

        public ObstacleType Type => _type;
        public bool HasRamp => _hasRamp;
        public float TopHeight => _walkableTop;
        public float SolidBottom => _solidBottom;
        public float RampLength => _rampLength;
        public float HalfWidth => _halfWidth;
        public float NearZ => transform.position.z + _bodyStartZ;
        public override float FarZ => transform.position.z + _bodyEndZ;
        public int VariantIndex { get; private set; }
        public bool IsSmashed { get; private set; }

        private void Awake() => EnsureGeometry();

        private void EnsureGeometry()
        {
            if (_geometryReady) return;
            _geometryReady = true;

            // Deducir el tipo por el nombre si no se configuró.
            string n = gameObject.name;
            if (n.Contains("Train") || n.Contains("Wagon")) _type = ObstacleType.Train;
            else if (n.Contains("High")) _type = ObstacleType.HighBarrier;
            else if (n.Contains("Low")) _type = ObstacleType.LowBarrier;

            var box = GetComponent<BoxCollider>();
            if (box != null)
            {
                Vector3 c = box.center, s = box.size;
                _bodyStartZ = c.z - s.z * 0.5f;
                _bodyEndZ = c.z + s.z * 0.5f;
                _solidBottom = c.y - s.y * 0.5f;
                _solidTop = c.y + s.y * 0.5f;
                _halfWidth = s.x * 0.5f;
                box.isTrigger = true; // la física de choques la lleva el PlayerController
            }
            _walkableTop = _solidTop;

            if (_rampObject == null)
            {
                var r = transform.Find("Ramp");
                if (r != null) _rampObject = r.gameObject;
            }
            if (_rampObject != null)
            {
                float minZ = 0f;
                foreach (var rend in _rampObject.GetComponentsInChildren<Renderer>(true))
                {
                    Vector3 local = transform.InverseTransformPoint(rend.bounds.min);
                    minZ = Mathf.Min(minZ, local.z);
                }
                _rampLength = Mathf.Max(1f, _bodyStartZ - minZ);
                foreach (var col in _rampObject.GetComponentsInChildren<Collider>(true)) col.enabled = false;
            }

            if (_variants == null || _variants.Length == 0)
            {
                var a = transform.Find("Tren_TypeA");
                var b = transform.Find("Tren_TypeB");
                if (a != null && b != null) _variants = new[] { a.gameObject, b.gameObject };
            }
        }

        public void OnObjectSpawn()
        {
            EnsureGeometry();
            IsSmashed = false;
            transform.localScale = Vector3.one;
            SetRamp(false);
        }

        public void SetVariant(int index)
        {
            EnsureGeometry();
            if (_variants == null || _variants.Length == 0) return;
            VariantIndex = Mathf.Abs(index) % _variants.Length;
            for (int i = 0; i < _variants.Length; i++)
                if (_variants[i] != null) _variants[i].SetActive(i == VariantIndex);
        }

        public void SetRamp(bool on)
        {
            EnsureGeometry();
            _hasRamp = on && _rampObject != null;
            if (_rampObject != null) _rampObject.SetActive(_hasRamp);
        }

        public void ApplyRandomTint()
        {
            if (_tintRenderers == null || _palette == null || _palette.Length == 0) return;
            if (_mpb == null) _mpb = new MaterialPropertyBlock();
            Color c = _palette[Random.Range(0, _palette.Length)];
            foreach (var r in _tintRenderers)
            {
                if (r == null) continue;
                r.GetPropertyBlock(_mpb);
                _mpb.SetColor(BaseColorId, c);
                r.SetPropertyBlock(_mpb);
            }
        }

        /// <summary>Altura de la rampa en una Z del mundo (0 al pie, TopHeight arriba).</summary>
        public float RampHeightAt(float worldZ)
        {
            if (!_hasRamp) return 0f;
            float start = NearZ - _rampLength;
            float k = Mathf.Clamp01((worldZ - start) / _rampLength);
            return k * _walkableTop;
        }

        /// <summary>¿Hay superficie pisable (rampa o techo del tren) en esta Z?</summary>
        public bool TryGetSurface(float worldZ, out float height)
        {
            height = 0f;
            if (_hasRamp && worldZ >= NearZ - _rampLength && worldZ < NearZ)
            {
                height = RampHeightAt(worldZ);
                return true;
            }
            if (_type == ObstacleType.Train && worldZ >= NearZ && worldZ <= FarZ)
            {
                height = _walkableTop;
                return true;
            }
            return false;
        }

        /// <summary>¿El rango vertical [y0, y1] y el rango [zMin, zMax] tocan la parte sólida?</summary>
        public bool IntersectsSolid(float y0, float y1, float zMin, float zMax)
        {
            return y0 < _solidTop && y1 > _solidBottom && zMin < FarZ && zMax > NearZ;
        }

        /// <summary>La tabla destruye el obstáculo al chocar.</summary>
        public void Smash()
        {
            if (IsSmashed) return;
            IsSmashed = true;
            LevelSpawner.Instance?.Despawn(this);
        }
    }
}
