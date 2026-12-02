using System.Collections.Generic;
using UnityEngine;

namespace ViaLimpia.Park
{
    /// <summary>
    /// Palomas del parque: NPC con una máquina de estados sencilla.
    ///   Picotear -> Caminar -> Picotear ...      (rutina tranquila)
    ///   cualquiera -> Huir -> Volar -> Aterrizar  (si Piru se acerca corriendo o muy cerca)
    /// Cada paloma decide sola; el manager solo le pasa la posición de Piru.
    /// </summary>
    public class ParkBird : MonoBehaviour
    {
        public enum State { Picotear, Caminar, Huir, Volar, Aterrizar }

        public State Current { get; private set; } = State.Picotear;

        private const float WalkSpeed = 1.1f, FleeSpeed = 4.5f, FlyHeight = 4.5f;
        private const float AlertRadius = 5.5f, RunAlertRadius = 9f;

        private Transform _body, _head, _wingL, _wingR;
        private Vector3 _target, _home;
        private float _timer;
        private float _heading;

        public static ParkBird Create(Transform root, Vector3 pos, Material grey, Material dark, Material beak)
        {
            var go = new GameObject("Paloma");
            go.transform.SetParent(root, false);
            go.transform.localPosition = pos;
            go.transform.localScale = Vector3.one * 1.6f;   // un poco más grandes para que se vean en cámara
            var b = go.AddComponent<ParkBird>();
            b.Build(grey, dark, beak);
            b._home = pos;
            b._heading = Random.Range(0f, 360f);
            b.Enter(State.Picotear);
            return b;
        }

        private void Build(Material grey, Material dark, Material beak)
        {
            _body = Part("Cuerpo", PrimitiveType.Sphere, new Vector3(0f, 0.17f, 0f), new Vector3(0.2f, 0.18f, 0.32f), grey);
            _head = Part("Cabeza", PrimitiveType.Sphere, new Vector3(0f, 0.3f, 0.15f), new Vector3(0.11f, 0.11f, 0.11f), dark);
            var pico = Part("Pico", PrimitiveType.Cube, new Vector3(0f, 0.29f, 0.22f), new Vector3(0.03f, 0.025f, 0.06f), beak);
            pico.SetParent(_head, true);
            _head.SetParent(_body, true);
            Part("Cola", PrimitiveType.Cube, new Vector3(0f, 0.16f, -0.19f), new Vector3(0.12f, 0.02f, 0.14f), dark).SetParent(_body, true);
            _wingL = Part("AlaI", PrimitiveType.Cube, new Vector3(-0.1f, 0.2f, 0f), new Vector3(0.015f, 0.12f, 0.24f), dark);
            _wingR = Part("AlaD", PrimitiveType.Cube, new Vector3(0.1f, 0.2f, 0f), new Vector3(0.015f, 0.12f, 0.24f), dark);
            _wingL.SetParent(_body, true);
            _wingR.SetParent(_body, true);
            foreach (var r in GetComponentsInChildren<Renderer>()) r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        }

        private Transform Part(string n, PrimitiveType t, Vector3 lp, Vector3 scale, Material m)
        {
            var p = GameObject.CreatePrimitive(t);
            p.name = n;
            Destroy(p.GetComponent<Collider>());
            p.transform.SetParent(transform, false);
            p.transform.localPosition = lp;
            p.transform.localScale = scale;
            p.GetComponent<Renderer>().sharedMaterial = m;
            return p.transform;
        }

        /// <summary>Un paso de la máquina de estados. playerPos es local al parque; null si Piru no está caminando.</summary>
        public void Tick(float dt, Vector3? playerPos, bool playerRunning)
        {
            Vector3 pos = transform.localPosition;
            float dist = playerPos.HasValue ? Flat(playerPos.Value - pos).magnitude : 999f;
            bool scared = dist < AlertRadius || (playerRunning && dist < RunAlertRadius);
            _timer -= dt;

            switch (Current)
            {
                case State.Picotear:
                    // Cabecea hacia el suelo; de vez en cuando se decide a caminar.
                    _head.localRotation = Quaternion.Euler(Mathf.Abs(Mathf.Sin(Time.time * 9f + _home.x)) * 40f, 0f, 0f);
                    if (scared) Enter(State.Huir);
                    else if (_timer <= 0f) Enter(State.Caminar);
                    break;

                case State.Caminar:
                    _head.localRotation = Quaternion.Euler(0f, 0f, 0f);
                    _body.localRotation = Quaternion.Euler(0f, 0f, Mathf.Sin(Time.time * 12f) * 4f);
                    Move(pos, _target, WalkSpeed, dt);
                    if (scared) Enter(State.Huir);
                    else if (Flat(_target - transform.localPosition).magnitude < 0.2f || _timer <= 0f) Enter(State.Picotear);
                    break;

                case State.Huir:
                    // Corre alejándose de Piru y levanta el vuelo.
                    var away = playerPos.HasValue ? Flat(pos - playerPos.Value) : Flat(pos);
                    if (away.sqrMagnitude < 0.01f) away = Vector3.right;
                    Move(pos, pos + away.normalized * 3f, FleeSpeed, dt);
                    Flap(18f);
                    if (_timer <= 0f) Enter(State.Volar);
                    break;

                case State.Volar:
                    // Sube, aletea y se aleja hacia otro rincón del parque.
                    Flap(26f);
                    var up = pos;
                    up.y = Mathf.MoveTowards(up.y, FlyHeight, 5f * dt);
                    transform.localPosition = up;
                    Move(transform.localPosition, _target, 5f, dt, keepY: true);
                    if (_timer <= 0f || Flat(_target - transform.localPosition).magnitude < 0.5f) Enter(State.Aterrizar);
                    break;

                case State.Aterrizar:
                    Flap(14f);
                    var down = pos;
                    down.y = Mathf.MoveTowards(down.y, 0f, 4f * dt);
                    transform.localPosition = down;
                    if (down.y <= 0.01f) Enter(State.Picotear);
                    break;
            }
        }

        private void Enter(State s)
        {
            Current = s;
            switch (s)
            {
                case State.Picotear:
                    _timer = Random.Range(2f, 5f);
                    _wingL.localRotation = _wingR.localRotation = Quaternion.identity;
                    break;
                case State.Caminar:
                    _timer = 4f;
                    _target = RandomSpot(transform.localPosition, 3f);
                    break;
                case State.Huir:
                    _timer = Random.Range(0.35f, 0.7f);
                    break;
                case State.Volar:
                    _timer = 3.5f;
                    _target = RandomSpot(_home, 22f);
                    break;
                case State.Aterrizar:
                    _timer = 2f;
                    break;
            }
        }

        private void Move(Vector3 from, Vector3 to, float speed, float dt, bool keepY = false)
        {
            var dir = Flat(to - from);
            if (dir.sqrMagnitude < 0.0001f) return;
            dir.Normalize();
            _heading = Mathf.LerpAngle(_heading, Mathf.Atan2(dir.x, dir.z) * Mathf.Rad2Deg, 1f - Mathf.Exp(-10f * dt));
            transform.localRotation = Quaternion.Euler(0f, _heading, 0f);
            var p = from + dir * speed * dt;
            if (!keepY) p.y = from.y;
            // Las palomas respetan los mismos obstáculos y el borde que Piru (en el suelo).
            if (p.y < 0.5f) p = ParkObstacles.Resolve(p, 0.15f);
            transform.localPosition = p;
        }

        private void Flap(float speed)
        {
            float a = Mathf.Sin(Time.time * speed) * 55f;
            _wingL.localRotation = Quaternion.Euler(0f, 0f, 20f + a);
            _wingR.localRotation = Quaternion.Euler(0f, 0f, -20f - a);
        }

        private static Vector3 Flat(Vector3 v) { v.y = 0f; return v; }

        private static Vector3 RandomSpot(Vector3 around, float radius)
        {
            for (int i = 0; i < 8; i++)
            {
                var p = around + new Vector3(Random.Range(-radius, radius), 0f, Random.Range(-radius, radius));
                p.y = 0f;
                if (new Vector2(p.x, p.z).magnitude < ParkObstacles.ParkRadius - 3f) return p;
            }
            return new Vector3(around.x, 0f, around.z);
        }
    }

    /// <summary>Crea y actualiza el grupo de palomas del parque.</summary>
    public static class ParkBirds
    {
        private static readonly List<ParkBird> s_birds = new List<ParkBird>();

        public static IReadOnlyList<ParkBird> All => s_birds;

        public static void Build(Transform root)
        {
            s_birds.Clear();
            var grey = Mat(new Color(0.62f, 0.64f, 0.7f));
            var dark = Mat(new Color(0.36f, 0.38f, 0.45f));
            var beak = Mat(new Color(0.95f, 0.7f, 0.3f));
            // Cerca de la plaza y de las bancas, lejos de la entrada.
            Vector3[] spots =
            {
                new Vector3(6f, 0f, 8f), new Vector3(-7f, 0f, 6f), new Vector3(9f, 0f, -5f),
                new Vector3(-9f, 0f, -8f), new Vector3(2f, 0f, 14f), new Vector3(-3f, 0f, -14f),
            };
            foreach (var s in spots) s_birds.Add(ParkBird.Create(root, s, grey, dark, beak));
        }

        public static void Tick(float dt, Vector3? playerPos, bool playerRunning)
        {
            foreach (var b in s_birds) if (b != null) b.Tick(dt, playerPos, playerRunning);
        }

        private static Material Mat(Color c)
        {
            var m = new Material(Resources.Load<Material>("FX/Poste")) { name = "Paloma" };
            m.SetColor("_BaseColor", c);
            m.SetFloat("_Smoothness", 0.15f);
            return m;
        }
    }
}
