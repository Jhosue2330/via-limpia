using UnityEngine;

namespace SubwaySurfers.Level
{
    /// <summary>
    /// Base de todo lo que va sobre la vía y avanza hacia Piru (obstáculos, basura, power-ups).
    /// </summary>
    public class TrackObject : MonoBehaviour
    {
        public int Lane { get; set; }

        /// <summary>Si es false, el LevelSpawner no lo mueve (por ejemplo, basura atraída por el imán).</summary>
        public virtual bool FollowsTrack => true;

        /// <summary>Z del extremo más lejano (para saber cuándo ya quedó atrás).</summary>
        public virtual float FarZ => transform.position.z;
    }
}
