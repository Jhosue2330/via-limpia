using System;
using System.Collections.Generic;
using UnityEngine;

namespace SubwaySurfers.Core
{
    /// <summary>
    /// Pool de objetos: reutiliza tramos, obstáculos, basura y power-ups en vez de crearlos y destruirlos.
    /// La lista de pools la llena el menú "Vía Limpia > Configurar escena" (ViaLimpiaSetup).
    /// </summary>
    public class ObjectPooler : MonoBehaviour
    {
        [Serializable]
        public class PoolItem
        {
            public string tag;
            public GameObject prefab;
            public int size = 5;
            public bool expandable = true;
        }

        public static ObjectPooler Instance { get; private set; }

        [SerializeField] private List<PoolItem> _pools = new List<PoolItem>();

        private readonly Dictionary<string, Queue<GameObject>> _available = new Dictionary<string, Queue<GameObject>>();
        private readonly Dictionary<string, PoolItem> _lookup = new Dictionary<string, PoolItem>();
        private readonly Dictionary<string, Transform> _containers = new Dictionary<string, Transform>();
        private readonly List<IPooledObject> _callbackBuffer = new List<IPooledObject>();
        private bool _initialized;

        public List<PoolItem> Pools => _pools;

        private void Awake()
        {
            if (Instance != null && Instance != this) { Destroy(this); return; }
            Instance = this;
            InitializePools();
        }

        public void InitializePools()
        {
            if (_initialized) return;
            _initialized = true;
            foreach (var item in _pools)
            {
                if (item == null || item.prefab == null || string.IsNullOrEmpty(item.tag)) continue;
                if (_lookup.ContainsKey(item.tag)) continue;
                _lookup[item.tag] = item;
                _available[item.tag] = new Queue<GameObject>();
                var container = new GameObject("Pool_" + item.tag).transform;
                container.SetParent(transform, false);
                _containers[item.tag] = container;
                for (int i = 0; i < item.size; i++)
                {
                    var go = CreateInstance(item);
                    go.SetActive(false);
                    _available[item.tag].Enqueue(go);
                }
            }
        }

        private GameObject CreateInstance(PoolItem item)
        {
            var go = Instantiate(item.prefab, _containers[item.tag]);
            go.name = item.prefab.name;
            var marker = go.GetComponent<PooledObject>();
            if (marker == null) marker = go.AddComponent<PooledObject>();
            marker.PoolTag = item.tag;
            marker.IsInPool = true;
            return go;
        }

        public bool HasPool(string tag) => !string.IsNullOrEmpty(tag) && _lookup.ContainsKey(tag);

        public GameObject GetPrefab(string tag) => HasPool(tag) ? _lookup[tag].prefab : null;

        public GameObject SpawnFromPool(string tag, Vector3 position, Quaternion rotation)
        {
            if (!HasPool(tag))
            {
                Debug.LogWarning("[ObjectPooler] No existe el pool: " + tag);
                return null;
            }

            var queue = _available[tag];
            GameObject go = null;
            while (queue.Count > 0 && go == null) go = queue.Dequeue();
            if (go == null)
            {
                if (!_lookup[tag].expandable) return null;
                go = CreateInstance(_lookup[tag]);
            }

            go.transform.SetPositionAndRotation(position, rotation);
            var marker = go.GetComponent<PooledObject>();
            marker.IsInPool = false;
            go.SetActive(true);

            _callbackBuffer.Clear();
            go.GetComponentsInChildren(true, _callbackBuffer);
            foreach (var cb in _callbackBuffer) cb.OnObjectSpawn();
            return go;
        }

        public void ReturnToPool(GameObject go)
        {
            if (go == null) return;
            var marker = go.GetComponent<PooledObject>();
            if (marker == null || !HasPool(marker.PoolTag))
            {
                Destroy(go);
                return;
            }
            if (marker.IsInPool) return;
            marker.IsInPool = true;
            go.SetActive(false);
            go.transform.SetParent(_containers[marker.PoolTag], false);
            _available[marker.PoolTag].Enqueue(go);
        }
    }
}
