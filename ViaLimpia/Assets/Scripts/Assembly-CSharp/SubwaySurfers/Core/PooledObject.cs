using UnityEngine;

namespace SubwaySurfers.Core
{
    /// <summary>
    /// Interfaz para objetos que necesitan reiniciarse cada vez que salen del pool.
    /// </summary>
    public interface IPooledObject
    {
        void OnObjectSpawn();
    }

    /// <summary>
    /// Marca que el ObjectPooler agrega a cada instancia para saber a qué pool pertenece.
    /// </summary>
    public class PooledObject : MonoBehaviour
    {
        public string PoolTag { get; set; }
        public bool IsInPool { get; set; }
    }
}
