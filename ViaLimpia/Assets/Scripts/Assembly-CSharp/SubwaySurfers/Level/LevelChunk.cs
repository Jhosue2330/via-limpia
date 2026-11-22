using System.Collections.Generic;
using SubwaySurfers.Core;
using UnityEngine;

namespace SubwaySurfers.Level
{
    /// <summary>
    /// Tramo de vía de 50 m con 3 carriles, muros y casas a los lados.
    /// Cada vez que sale del pool cambia las casas al azar.
    /// </summary>
    public class LevelChunk : MonoBehaviour, IPooledObject
    {
        [SerializeField] private float _chunkLength = 50f;
        [SerializeField] private Transform[] _laneSpawnPoints;
        [SerializeField] private Transform[] _houseSlots;
        [SerializeField] private Vector2 _buildingHeightRange = new Vector2(0.95f, 1.1f);

        public float ChunkLength => _chunkLength;

        private void Awake()
        {
            if (_laneSpawnPoints == null || _laneSpawnPoints.Length == 0)
            {
                var list = new List<Transform>();
                for (int i = 0; i < 3; i++)
                {
                    var t = transform.Find("Lane" + i + "_SpawnPoint");
                    if (t != null) list.Add(t);
                }
                _laneSpawnPoints = list.ToArray();
            }
            if (_houseSlots == null || _houseSlots.Length == 0)
            {
                var list = new List<Transform>();
                foreach (Transform child in transform)
                    if (child.name.StartsWith("Casa_")) list.Add(child);
                _houseSlots = list.ToArray();
            }
        }

        public void OnObjectSpawn()
        {
            RandomizeHouses();
            RandomizeDecoration();
        }

        public Vector3 GetSpawnPoint(int laneIndex)
        {
            if (_laneSpawnPoints != null && laneIndex >= 0 && laneIndex < _laneSpawnPoints.Length)
                return _laneSpawnPoints[laneIndex].position;
            return transform.position + new Vector3((laneIndex - 1) * 3f, 0f, 0f);
        }

        /// <summary>En cada casa activa uno solo de sus modelos y varía un poco su altura.</summary>
        public void RandomizeHouses()
        {
            if (_houseSlots == null) return;
            foreach (var slot in _houseSlots)
            {
                if (slot == null || slot.childCount == 0) continue;
                int pick = Random.Range(0, slot.childCount);
                for (int i = 0; i < slot.childCount; i++) slot.GetChild(i).gameObject.SetActive(i == pick);
                float h = Random.Range(_buildingHeightRange.x, _buildingHeightRange.y);
                slot.localScale = new Vector3(1f, h, 1f);
            }
        }

        /// <summary>Banderines y faroles (ViaLimpia.TrackDecor).</summary>
        public void RandomizeDecoration()
        {
            var decor = GetComponent<ViaLimpia.TrackDecor>();
            if (decor == null) decor = gameObject.AddComponent<ViaLimpia.TrackDecor>();
            decor.Randomize();
        }
    }
}
