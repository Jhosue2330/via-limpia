using System.Collections;
using SubwaySurfers.Core;
using SubwaySurfers.Player;
using SubwaySurfers.UI;
using UnityEngine;
using UnityEngine.EventSystems;

namespace ViaLimpia.Park
{
    /// <summary>
    /// Piru dentro del parque, controlado como en un juego de mundo abierto: camina, corre, salta,
    /// se agacha, compra plantas en el Vivero, las carga hasta una parcela, las planta y las riega.
    /// La cámara va detrás de Piru y se gira arrastrando el mouse.
    /// </summary>
    public class ParkPlayer : MonoBehaviour
    {
        private const string CarryKey = "VL_ParqueCarga";
        private const float WalkSpeed = 3.6f, RunSpeed = 6.8f, CrouchSpeed = 1.7f;
        private const float Gravity = 18f, JumpHeight = 1.15f, BodyRadius = 0.4f, GroundY = 0.07f;
        private const float Height = 1.7f;
        private static readonly Vector3 Spawn = new Vector3(0f, GroundY, -30.5f);

        public enum Action { Ninguna, Comprar, Plantar, Regar, Info }

        private static readonly int HashIsRunning = Animator.StringToHash("IsRunning");
        private static readonly int HashJump = Animator.StringToHash("Jump");
        private static readonly int HashGrounded = Animator.StringToHash("Grounded");
        private static readonly int HashRunSpeed = Animator.StringToHash("RunSpeed");
        private static readonly int HashJumpSpeed = Animator.StringToHash("JumpSpeed");

        private ParkManager _park;
        private Camera _cam;
        private Transform _model;
        private Animator _animator;
        private Transform _carried;
        private Material _clay;
        private Light _glow;

        private float _heading;                 // hacia dónde mira Piru (grados)
        private float _vy, _crouch;
        private bool _grounded = true, _busy, _dragging;
        private float _camYaw, _camPitch = 18f, _camDist = 6.5f, _sinceDrag = 10f;
        private Vector3 _camFocus;

        public bool Ready => _model != null;
        public bool IsRunning { get; private set; }

        // Para grabar videos: movimiento automático y reloj de captura.
        public static Vector2 AutoMove;
        public static bool AutoRun, AutoJump;
        private static float Dt => Time.captureFramerate > 0 ? Time.deltaTime : Time.unscaledDeltaTime;
        /// <summary>Qué hará la tecla E ahora mismo y el aviso que se muestra en pantalla.</summary>
        public Action Current { get; private set; }
        public string Prompt { get; private set; } = "";
        public int NearPlot { get; private set; } = -1;

        public PlantSpecies Carrying
        {
            get
            {
                string id = PlayerPrefs.GetString(CarryKey, "");
                return string.IsNullOrEmpty(id) ? null : PlantSpecies.Find(id);
            }
        }

        public static ParkPlayer Create(ParkManager park, Transform root, Camera cam)
        {
            var go = new GameObject("PiruParque");
            go.transform.SetParent(root, false);
            var p = go.AddComponent<ParkPlayer>();
            p._park = park;
            p._cam = cam;
            p.BuildModel();
            p.BuildGlow();
            p.ResetPosition();
            return p;
        }

        private void BuildModel()
        {
            var source = FindFirstObjectByType<PlayerController>(FindObjectsInactive.Include);
            var model = source != null ? source.transform.Find("Model") : null;
            if (model == null) return;

            _model = Instantiate(model.gameObject, transform, false).transform;
            _model.name = "ModeloPiru";
            _model.gameObject.SetActive(true);
            _model.localPosition = Vector3.zero;
            _model.localRotation = Quaternion.identity;
            // Solo el modelo: sin efectos de la carrera ni jetpack.
            foreach (var mb in _model.GetComponentsInChildren<MonoBehaviour>(true)) Destroy(mb);
            foreach (var ps in _model.GetComponentsInChildren<ParticleSystem>(true)) ps.gameObject.SetActive(false);
            foreach (var t in _model.GetComponentsInChildren<Transform>(true))
            {
                if (t.name.Contains("Jetpack")) t.gameObject.SetActive(false);
                t.gameObject.layer = ParkManager.ParkLayer;
            }
            var bounds = new Bounds();
            bool first = true;
            foreach (var r in _model.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                r.enabled = true;
                r.updateWhenOffscreen = true;
                if (first) { bounds = r.bounds; first = false; } else bounds.Encapsulate(r.bounds);
            }
            if (!first && bounds.size.y > 0.2f) _model.localScale *= Height / bounds.size.y;

            _animator = _model.GetComponentInChildren<Animator>(true);
            if (_animator != null)
            {
                _animator.enabled = true;
                _animator.applyRootMotion = false;
                _animator.updateMode = AnimatorUpdateMode.UnscaledTime;
                _animator.cullingMode = AnimatorCullingMode.AlwaysAnimate;
            }

            var lit = Resources.Load<Material>("FX/Poste");
            _clay = new Material(lit);
            _clay.SetColor("_BaseColor", new Color(0.75f, 0.36f, 0.2f));
            _clay.SetFloat("_Smoothness", 0.15f);
        }

        private void BuildGlow()
        {
            // Una luz suave para que Piru se vea bien de noche.
            var go = new GameObject("LuzPiru");
            go.transform.SetParent(transform, false);
            go.transform.localPosition = new Vector3(0f, 2.3f, -1.4f);
            go.layer = ParkManager.ParkLayer;
            _glow = go.AddComponent<Light>();
            _glow.type = LightType.Point;
            _glow.range = 4.5f;
            _glow.intensity = 5f;
            _glow.color = new Color(1f, 0.9f, 0.72f);
            _glow.shadows = LightShadows.None;
            _glow.cullingMask = 1 << ParkManager.ParkLayer;
            _glow.enabled = false;
        }

        public void SetNight(bool night)
        {
            if (_glow != null) _glow.enabled = night;
        }

        /// <summary>Piru aparece en la entrada sur, junto al Vivero, mirando a la pileta.</summary>
        public void ResetPosition()
        {
            StopAllCoroutines();
            _busy = false;
            _vy = 0f;
            _crouch = 0f;
            _grounded = true;
            _heading = 0f;
            _camYaw = 0f;
            _camPitch = 18f;
            _camDist = 6.5f;
            transform.localPosition = Spawn;
            transform.localRotation = Quaternion.identity;
            _camFocus = transform.position + Vector3.up * 1.4f;
            if (_animator != null && _animator.isActiveAndEnabled)
            {
                _animator.Rebind();
                _animator.Update(0f);
            }
            RefreshCarried();
            PlaceCamera(1f);
        }

        // ------------------------------------------------------------------
        /// <summary>Compra pagada en el Vivero: Piru toma la maceta.</summary>
        public void PickUp(PlantSpecies species)
        {
            PlayerPrefs.SetString(CarryKey, species.Id);
            PlayerPrefs.Save();
            RefreshCarried();
        }

        private void RefreshCarried()
        {
            if (_carried != null) Destroy(_carried.gameObject);
            _carried = null;
            var sp = Carrying;
            if (sp == null || _clay == null) return;
            _carried = ParkStall.Pot(transform, new Vector3(0f, 0.82f, 0.46f), sp, 1, 0.85f, _clay);
        }

        public static void ClearCarried() => PlayerPrefs.DeleteKey(CarryKey);

        // ------------------------------------------------------------------
        /// <summary>Lo llama ParkManager cada cuadro mientras se camina.</summary>
        public void Tick(float dt)
        {
            if (!Ready) return;
            var ui = UIManager.Instance;
            bool modal = ui != null && ui.IsModalOpen;
            // Que Espacio o Enter no vuelvan a pulsar el último botón de la interfaz.
            if (!modal && EventSystem.current != null) EventSystem.current.SetSelectedGameObject(null);

            HandleCameraInput(dt);
            Move(dt, modal || _busy);
            UpdateTarget();
            if (!modal && !_busy && Input.GetKeyDown(KeyCode.E)) Use();
            PlaceCamera(dt);
        }

        private void HandleCameraInput(float dt)
        {
            bool overUI = EventSystem.current != null && EventSystem.current.IsPointerOverGameObject();
            if ((Input.GetMouseButtonDown(0) || Input.GetMouseButtonDown(1)) && !overUI) _dragging = true;
            if (!Input.GetMouseButton(0) && !Input.GetMouseButton(1)) _dragging = false;
            _sinceDrag += dt;
            if (_dragging)
            {
                float dx = Input.GetAxisRaw("Mouse X"), dy = Input.GetAxisRaw("Mouse Y");
                if (Mathf.Abs(dx) + Mathf.Abs(dy) > 0.001f)
                {
                    _camYaw += dx * 4.5f;
                    _camPitch = Mathf.Clamp(_camPitch - dy * 3f, 4f, 60f);
                    _sinceDrag = 0f;
                }
            }
            float wheel = Input.mouseScrollDelta.y;
            if (Mathf.Abs(wheel) > 0.01f && !overUI) _camDist = Mathf.Clamp(_camDist - wheel * 0.8f, 3.5f, 12f);
        }

        private void Move(float dt, bool locked)
        {
            float h = 0f, v = 0f;
            if (!locked)
            {
                if (Input.GetKey(KeyCode.A) || Input.GetKey(KeyCode.LeftArrow)) h -= 1f;
                if (Input.GetKey(KeyCode.D) || Input.GetKey(KeyCode.RightArrow)) h += 1f;
                if (Input.GetKey(KeyCode.W) || Input.GetKey(KeyCode.UpArrow)) v += 1f;
                if (Input.GetKey(KeyCode.S) || Input.GetKey(KeyCode.DownArrow)) v -= 1f;
            }
            if (AutoMove != Vector2.zero && !locked) { h = AutoMove.x; v = AutoMove.y; }
            bool crouching = !locked && _grounded && (Input.GetKey(KeyCode.C) || Input.GetKey(KeyCode.LeftControl));
            if (!_busy) _crouch = Mathf.MoveTowards(_crouch, crouching ? 1f : 0f, dt * 5f);
            bool run = !crouching && Carrying == null && (AutoRun || Input.GetKey(KeyCode.LeftShift) || Input.GetKey(KeyCode.RightShift));

            var input = Vector3.ClampMagnitude(new Vector3(h, 0f, v), 1f);
            var dir = Quaternion.Euler(0f, _camYaw, 0f) * input;
            IsRunning = run;
            float speed = crouching ? CrouchSpeed : run ? RunSpeed : WalkSpeed;
            bool moving = dir.sqrMagnitude > 0.01f;
            if (moving)
            {
                float target = Mathf.Atan2(dir.x, dir.z) * Mathf.Rad2Deg;
                _heading = Mathf.MoveTowardsAngle(_heading, target, 720f * dt);
                // La cámara se acomoda detrás cuando se avanza sin mover el mouse.
                if (v > 0.1f && _sinceDrag > 1.2f) _camYaw = Mathf.MoveTowardsAngle(_camYaw, target, 55f * dt);
            }

            bool jump = Input.GetKeyDown(KeyCode.Space) || AutoJump;
            AutoJump = false;
            if (!locked && _grounded && !crouching && jump)
            {
                _vy = Mathf.Sqrt(2f * Gravity * JumpHeight);
                _grounded = false;
                if (_animator != null) _animator.SetTrigger(HashJump);
                AudioManager.Instance?.Play(SfxType.Whoosh, 0.35f, 1.2f);
            }

            var pos = transform.localPosition + dir * (speed * dt);
            if (!_grounded)
            {
                _vy -= Gravity * dt;
                pos.y += _vy * dt;
                if (pos.y <= GroundY) { pos.y = GroundY; _vy = 0f; _grounded = true; }
            }
            transform.localPosition = ParkObstacles.Resolve(pos, BodyRadius);
            transform.localRotation = Quaternion.Euler(0f, _heading, 0f);

            if (_animator != null)
            {
                _animator.SetBool(HashIsRunning, moving);
                _animator.SetBool(HashGrounded, _grounded);
                _animator.SetFloat(HashRunSpeed, run ? 1.15f : crouching ? 0.45f : 0.7f);
                _animator.SetFloat(HashJumpSpeed, 0.93f / (2f * Mathf.Sqrt(2f * JumpHeight / Gravity)));
            }
        }

        private void UpdateTarget()
        {
            Current = Action.Ninguna;
            Prompt = "";
            var pos = transform.localPosition;
            var carrying = Carrying;

            int best = -1;
            float bestDist = 2.9f;
            for (int i = 0; i < ParkSave.PlotCount; i++)
            {
                var p = ParkManager.PlotPosition(i);
                float d = new Vector2(pos.x - p.x, pos.z - p.z).magnitude;
                if (d < bestDist) { bestDist = d; best = i; }
            }
            NearPlot = best;

            var stall = ParkStall.Position;
            if (new Vector2(pos.x - stall.x, pos.z - stall.z).magnitude < 3.2f)
            {
                if (carrying == null) { Current = Action.Comprar; Prompt = "E  ·  Comprar una planta"; }
                else Prompt = "Ya llevas un " + carrying.Name + ": llévalo a una parcela libre";
                return;
            }
            if (best >= 0)
            {
                var t = ParkSave.At(best);
                if (t == null || t.Species == null)
                {
                    if (carrying != null) { Current = Action.Plantar; Prompt = "E  ·  Plantar el " + carrying.Name + " aquí"; }
                    else Prompt = "Parcela libre: compra una planta en el Vivero (junto al arco)";
                }
                else if (t.CanWater) { Current = Action.Regar; Prompt = "E  ·  Regar el " + t.Species.Name; }
                else
                {
                    Current = Action.Info;
                    Prompt = t.Stage >= 4 ? t.Species.Name + ": ¡ya es un árbol adulto!" : t.Species.Name + ": podrás regarlo más tarde";
                }
                return;
            }
            if (carrying != null) Prompt = "Llevas un " + carrying.Name + ": busca una parcela libre";
        }

        private void Use()
        {
            switch (Current)
            {
                case Action.Comprar:
                    UIManager.Instance?.OpenViveroFromStall();
                    break;
                case Action.Plantar:
                    StartCoroutine(PlantRoutine(NearPlot));
                    break;
                case Action.Regar:
                    StartCoroutine(WaterRoutine(NearPlot));
                    break;
            }
        }

        private void Face(Vector3 localPoint)
        {
            var d = localPoint - transform.localPosition;
            if (d.x * d.x + d.z * d.z > 0.01f) _heading = Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg;
            transform.localRotation = Quaternion.Euler(0f, _heading, 0f);
        }

        private IEnumerator Crouch(float to, float seconds)
        {
            float from = _crouch;
            for (float t = 0f; t < seconds; t += Dt)
            {
                _crouch = Mathf.Lerp(from, to, t / seconds);
                yield return null;
            }
            _crouch = to;
        }

        private IEnumerator PlantRoutine(int plot)
        {
            var sp = Carrying;
            if (sp == null || plot < 0 || ParkSave.At(plot) != null) yield break;
            _busy = true;
            Face(ParkManager.PlotPosition(plot));
            yield return Crouch(1f, 0.35f);
            // La maceta baja hasta la tierra.
            if (_carried != null)
            {
                var from = _carried.position;
                var to = _park.PlotWorld(plot) + Vector3.up * 0.1f;
                for (float t = 0f; t < 0.5f && _carried != null; t += Dt)
                {
                    _carried.position = Vector3.Lerp(from, to, Mathf.SmoothStep(0f, 1f, t / 0.5f));
                    yield return null;
                }
            }
            AudioManager.Instance?.Play(SfxType.PowerUp, 0.6f);
            if (ParkSave.Plant(plot, sp) != null)
            {
                ClearCarried();
                RefreshCarried();
                _park.RefreshAll(true);
                UIManager.Instance?.ShowParkMessage("¡Plantaste un " + sp.Name + "! Crecerá en " + PlantSpecies.FormatHours(sp.GrowHours) + ".");
            }
            yield return new WaitForSeconds(0.35f);
            yield return Crouch(0f, 0.3f);
            _busy = false;
        }

        private IEnumerator WaterRoutine(int plot)
        {
            var t = ParkSave.At(plot);
            if (t == null) yield break;
            _busy = true;
            Face(ParkManager.PlotPosition(plot));
            yield return Crouch(0.6f, 0.25f);
            if (ParkSave.Water(t))
            {
                _park.Splash(plot);
                AudioManager.Instance?.Play(SfxType.Trash, 0.7f, 0.8f);
                yield return new WaitForSeconds(0.8f);
                _park.RefreshAll(true);
                UIManager.Instance?.ShowParkMessage("¡Regaste tu " + t.Species.Name + "! Crece más rápido.");
            }
            yield return Crouch(0f, 0.25f);
            _busy = false;
        }

        // ------------------------------------------------------------------
        // Poses que no vienen en las animaciones: agacharse y cargar la maceta.
        private void LateUpdate()
        {
            if (_animator == null || !_animator.isHuman) return;
            bool carrying = _carried != null;
            if (_crouch > 0.001f) PoseCrouch(_crouch);
            if (carrying) PoseCarry();
        }

        private Transform Bone(HumanBodyBones b) => _animator.GetBoneTransform(b);

        private static void Aim(Transform bone, Transform child, Vector3 dir, float weight)
        {
            if (bone == null || child == null) return;
            var current = child.position - bone.position;
            var turn = Quaternion.FromToRotation(current, dir.normalized);
            bone.rotation = Quaternion.Slerp(Quaternion.identity, turn, weight) * bone.rotation;
        }

        private void PoseCrouch(float k)
        {
            var hips = Bone(HumanBodyBones.Hips);
            var lf = Bone(HumanBodyBones.LeftFoot);
            var rf = Bone(HumanBodyBones.RightFoot);
            if (hips == null || lf == null || rf == null) return;
            float footBefore = Mathf.Min(lf.position.y, rf.position.y);
            var fwd = transform.forward;
            for (int side = 0; side < 2; side++)
            {
                var up = Bone(side == 0 ? HumanBodyBones.LeftUpperLeg : HumanBodyBones.RightUpperLeg);
                var low = Bone(side == 0 ? HumanBodyBones.LeftLowerLeg : HumanBodyBones.RightLowerLeg);
                var foot = side == 0 ? lf : rf;
                var footRotation = foot.rotation;
                Aim(up, low, fwd * 0.95f + Vector3.down * 0.35f, k);
                Aim(low, foot, fwd * -0.55f + Vector3.down * 0.8f, k);
                foot.rotation = footRotation;
            }
            // Bajar la cadera para que los pies sigan en el suelo.
            hips.position += Vector3.up * (footBefore - Mathf.Min(lf.position.y, rf.position.y));
            var spine = Bone(HumanBodyBones.Spine);
            if (spine != null) spine.rotation = Quaternion.AngleAxis(24f * k, transform.right) * spine.rotation;
        }

        private void PoseCarry()
        {
            for (int side = 0; side < 2; side++)
            {
                float s = side == 0 ? -1f : 1f;
                var up = Bone(side == 0 ? HumanBodyBones.LeftUpperArm : HumanBodyBones.RightUpperArm);
                var low = Bone(side == 0 ? HumanBodyBones.LeftLowerArm : HumanBodyBones.RightLowerArm);
                var hand = Bone(side == 0 ? HumanBodyBones.LeftHand : HumanBodyBones.RightHand);
                Aim(up, low, transform.forward * 0.45f + Vector3.down * 0.85f + transform.right * (s * 0.25f), 1f);
                Aim(low, hand, transform.forward * 0.95f + transform.right * (-s * 0.25f), 1f);
            }
            // La maceta sigue a las manos.
            var l = Bone(HumanBodyBones.LeftHand);
            var r = Bone(HumanBodyBones.RightHand);
            if (!_busy && l != null && r != null)
                _carried.position = (l.position + r.position) * 0.5f + transform.forward * 0.12f + Vector3.down * 0.18f;
        }

        // ------------------------------------------------------------------
        private void PlaceCamera(float dt)
        {
            var focus = transform.position + Vector3.up * (1.45f - 0.45f * _crouch);
            _camFocus = Vector3.Lerp(_camFocus, focus, 1f - Mathf.Exp(-12f * dt));
            var rot = Quaternion.Euler(_camPitch, _camYaw, 0f);
            var pos = _camFocus + rot * new Vector3(0f, 0f, -_camDist);
            pos.y = Mathf.Max(pos.y, transform.position.y + 0.35f);
            _cam.transform.position = pos;
            _cam.transform.rotation = Quaternion.LookRotation(_camFocus - pos);
        }

        /// <summary>Para las pruebas automáticas: coloca a Piru y su cámara.</summary>
        public void DebugPlace(Vector3 localPos, float heading, float camYaw, float crouch = 0f)
        {
            transform.localPosition = ParkObstacles.Resolve(new Vector3(localPos.x, GroundY, localPos.z), BodyRadius);
            _heading = heading;
            transform.localRotation = Quaternion.Euler(0f, heading, 0f);
            _camYaw = camYaw;
            _crouch = crouch;
            _busy = crouch > 0f;
            _sinceDrag = 0f;
            _camFocus = transform.position + Vector3.up * 1.4f;
        }
    }
}
