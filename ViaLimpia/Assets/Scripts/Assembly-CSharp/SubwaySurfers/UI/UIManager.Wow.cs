using System.Collections;
using SubwaySurfers.Core;
using SubwaySurfers.Level;
using UnityEngine;
using UnityEngine.UI;
using ViaLimpia;

namespace SubwaySurfers.UI
{
    /// <summary>
    /// Mejoras de interfaz: presentación de cada nivel (lugar de Huancayo + dato educativo),
    /// combos, transiciones con fundido, volumen de música/efectos, calidad gráfica,
    /// medidor "Ciudad limpia", conteo animado en la victoria y distancia al botadero.
    /// </summary>
    public partial class UIManager
    {
        // Presentación del nivel
        private RectTransform _introRoot;
        private CanvasGroup _introGroup;
        private Text _introLevel, _introPlace, _introTime, _introFact;
        private Coroutine _introRoutine;

        // Combo
        private RectTransform _comboRoot;
        private Text _comboText;
        private Coroutine _comboRoutine;

        // Fundido
        private Image _fader;
        private Coroutine _fadeRoutine;

        // Ciudad limpia (menú)
        private Image _cityFill;
        private Text _cityText;

        // HUD extra
        private Text _distanceText;
        private int _lastTrash = -1;
        private float _trashPunch;

        // Victoria extra
        private Text _vStats, _vFact;

        // Ajustes
        private Text _qualityValue;

        private void BuildWow()
        {
            BuildLevelIntro();
            BuildComboUI();
            BuildCityMeter();
            BuildHudExtras();
            BuildPark();
            BuildFader();
            StartCoroutine(MenuIdle());
        }

        /// <summary>Animación suave del menú: la cinta flota y Piru se balancea.</summary>
        private IEnumerator MenuIdle()
        {
            var ribbon = _menuPanel.Find("Cinta") as RectTransform;
            var piru = _menuPanel.Find("PiruMenu") as RectTransform;
            Vector2 ribbonBase = ribbon != null ? ribbon.anchoredPosition : Vector2.zero;
            Vector2 piruBase = piru != null ? piru.anchoredPosition : Vector2.zero;
            while (true)
            {
                if (_menuPanel.gameObject.activeInHierarchy)
                {
                    float t = Time.unscaledTime;
                    if (ribbon != null)
                    {
                        ribbon.anchoredPosition = ribbonBase + new Vector2(0f, Mathf.Sin(t * 1.8f) * 4f);
                        ribbon.localRotation = Quaternion.Euler(0f, 0f, Mathf.Sin(t * 1.1f) * 1.2f);
                    }
                    if (piru != null) piru.anchoredPosition = piruBase + new Vector2(0f, Mathf.Sin(t * 2.2f) * 3f);
                }
                yield return null;
            }
        }

        // ------------------------------------------------------------------
        // Presentación del nivel
        // ------------------------------------------------------------------
        private void BuildLevelIntro()
        {
            _introRoot = CreateRect("PresentacionNivel", _canvas.transform, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(0.5f, 0.5f), new Vector2(0f, 150f), new Vector2(760f, 230f));
            _introGroup = _introRoot.gameObject.AddComponent<CanvasGroup>();
            _introGroup.blocksRaycasts = false;
            _introGroup.interactable = false;
            var bg = _introRoot.gameObject.AddComponent<Image>();
            bg.sprite = _roundSprite; bg.type = Image.Type.Sliced; bg.color = new Color(0.05f, 0.08f, 0.18f, 0.78f);
            bg.raycastTarget = false;
            var outline = _introRoot.gameObject.AddComponent<Outline>();
            outline.effectColor = new Color(1f, 0.78f, 0.2f, 0.9f); outline.effectDistance = new Vector2(3f, -3f);

            _introLevel = CreateText("Nivel", CreateRect("N", _introRoot, new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -10f), new Vector2(0f, 40f)), "", 30, new Color(1f, 0.85f, 0.25f));
            _introPlace = CreateText("Lugar", CreateRect("L", _introRoot, new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -50f), new Vector2(0f, 64f)), "", 52, Color.white);
            AddLogoOutline(_introPlace);
            _introTime = CreateText("Hora", CreateRect("H", _introRoot, new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -116f), new Vector2(0f, 30f)), "", 22, new Color(0.7f, 0.9f, 1f));
            _introFact = CreateText("Dato", CreateRect("D", _introRoot, new Vector2(0f, 0f), new Vector2(1f, 0f), new Vector2(0.5f, 0f), new Vector2(0f, 12f), new Vector2(-40f, 66f)), "", 21, new Color(0.75f, 1f, 0.7f), TextAnchor.MiddleCenter, false);
            _introRoot.gameObject.SetActive(false);
        }

        private void ShowLevelIntro(int level)
        {
            var theme = LevelThemes.Get(level);
            var gm = GameManager.Instance;
            _introLevel.text = (gm != null && gm.IsTutorialLevel ? "TUTORIAL · " : "") + "NIVEL " + level + " DE " + GameManager.LevelCount;
            _introPlace.text = theme.Place.ToUpperInvariant();
            _introTime.text = LevelThemes.TimeLabel(theme.Time) + " en Huancayo";
            if (theme.Time == TimeOfDay.Noche) _introTime.text = "Noche en Huancayo";
            int goal = Mathf.RoundToInt(GameManager.StarRatioForLevel(level, false) * 100f);
            _introTime.text += "   ·   Meta: recoge el " + goal + "% de la basura";
            _introFact.text = "¿Sabías que...? " + theme.Fact;
            if (_introRoutine != null) StopCoroutine(_introRoutine);
            _introRoutine = StartCoroutine(IntroRoutine());
        }

        private IEnumerator IntroRoutine()
        {
            _introRoot.gameObject.SetActive(true);
            _introRoot.SetAsLastSibling();
            float t = 0f;
            while (t < 0.35f)
            {
                t += Time.unscaledDeltaTime;
                float k = Mathf.SmoothStep(0f, 1f, t / 0.35f);
                _introGroup.alpha = k;
                _introRoot.anchoredPosition = new Vector2(Mathf.Lerp(-500f, 0f, k), 150f);
                _introRoot.localScale = Vector3.one * Mathf.Lerp(0.8f, 1f, k);
                yield return null;
            }
            AudioManager.Instance?.Play(SfxType.Whoosh, 0.5f, 1.2f);
            yield return new WaitForSecondsRealtime(3.4f);
            t = 0f;
            while (t < 0.4f)
            {
                t += Time.unscaledDeltaTime;
                float k = Mathf.SmoothStep(0f, 1f, t / 0.4f);
                _introGroup.alpha = 1f - k;
                _introRoot.anchoredPosition = new Vector2(Mathf.Lerp(0f, 500f, k), 150f);
                yield return null;
            }
            _introRoot.gameObject.SetActive(false);
            _introRoutine = null;
        }

        // ------------------------------------------------------------------
        // Combos
        // ------------------------------------------------------------------
        private void BuildComboUI()
        {
            _comboRoot = CreateRect("Combo", _canvas.transform, new Vector2(1f, 0.5f), new Vector2(1f, 0.5f), new Vector2(1f, 0.5f), new Vector2(-40f, -150f), new Vector2(380f, 90f));
            _comboText = CreateText("Texto", _comboRoot, "", 54, new Color(1f, 0.85f, 0.2f));
            AddLogoOutline(_comboText);
            _comboRoot.gameObject.SetActive(false);
        }

        /// <summary>Muestra "¡COMBO xN!" (n = 0 lo oculta).</summary>
        public void ShowCombo(int n)
        {
            if (_comboRoot == null) return;
            if (_comboRoutine != null) StopCoroutine(_comboRoutine);
            if (n <= 0) { _comboRoot.gameObject.SetActive(false); return; }
            string word = n >= 25 ? "¡INCREÍBLE!" : n >= 15 ? "¡GENIAL!" : n >= 10 ? "¡SÚPER!" : "¡BIEN!";
            _comboText.text = word + "\nCOMBO x" + n;
            _comboText.color = n >= 15 ? new Color(1f, 0.45f, 0.9f) : n >= 10 ? new Color(0.4f, 1f, 0.6f) : new Color(1f, 0.85f, 0.2f);
            _comboRoutine = StartCoroutine(ComboRoutine());
        }

        private IEnumerator ComboRoutine()
        {
            _comboRoot.gameObject.SetActive(true);
            float t = 0f;
            while (t < 1.6f)
            {
                t += Time.unscaledDeltaTime;
                float s = t < 0.15f ? Mathf.Lerp(0.3f, 1.25f, t / 0.15f) : Mathf.Lerp(1.25f, 1f, Mathf.Clamp01((t - 0.15f) / 0.2f));
                _comboRoot.localScale = Vector3.one * s;
                _comboRoot.localRotation = Quaternion.Euler(0f, 0f, Mathf.Sin(t * 10f) * 3f * Mathf.Clamp01(1f - t));
                yield return null;
            }
            _comboRoot.gameObject.SetActive(false);
            _comboRoutine = null;
        }

        // ------------------------------------------------------------------
        // Fundido entre pantallas
        // ------------------------------------------------------------------
        private void BuildFader()
        {
            var rt = Stretch("Fundido", _canvas.transform);
            _fader = rt.gameObject.AddComponent<Image>();
            _fader.color = new Color(0f, 0f, 0f, 0f);
            _fader.raycastTarget = false;
            rt.SetAsLastSibling();
        }

        private void FadeFromBlack(float seconds)
        {
            if (_fader == null) return;
            if (_fadeRoutine != null) StopCoroutine(_fadeRoutine);
            _fadeRoutine = StartCoroutine(FadeRoutine(seconds));
        }

        private IEnumerator FadeRoutine(float seconds)
        {
            _fader.transform.SetAsLastSibling();
            float t = 0f;
            while (t < seconds)
            {
                t += Time.unscaledDeltaTime;
                _fader.color = new Color(0f, 0f, 0f, 1f - Mathf.SmoothStep(0f, 1f, t / seconds));
                yield return null;
            }
            _fader.color = new Color(0f, 0f, 0f, 0f);
            _fadeRoutine = null;
        }

        private int _savedCullingMask = -1;

        /// <summary>
        /// En el menú la imagen de fondo tapa toda la pantalla: la cámara del juego deja de dibujar
        /// el mundo 3D (y el post-procesado) para que el menú vaya fluido.
        /// </summary>
        private void SetWorldRendering(bool on)
        {
            var cam = Camera.main;
            if (cam == null) return;
            var data = cam.GetComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>();
            if (!on)
            {
                if (_savedCullingMask == -1) _savedCullingMask = cam.cullingMask;
                cam.cullingMask = 0;
                cam.clearFlags = CameraClearFlags.SolidColor;
                cam.backgroundColor = Color.black;
                if (data != null) data.renderPostProcessing = false;
            }
            else
            {
                if (_savedCullingMask != -1) cam.cullingMask = _savedCullingMask;
                _savedCullingMask = -1;
                cam.clearFlags = CameraClearFlags.Skybox;
                if (Atmosphere.Instance != null) Atmosphere.Instance.ApplyQuality();
                else if (data != null) data.renderPostProcessing = GameSettings.HighQuality;
            }
        }

        private void OnStateWow(GameState state, GameState previous)
        {
            SetWorldRendering(state != GameState.MainMenu);
            var gm = GameManager.Instance;
            if (state == GameState.Playing && previous != GameState.Paused && gm != null)
            {
                FadeFromBlack(0.45f);
                ShowLevelIntro(gm.CurrentLevel);
                _lastTrash = -1;
            }
            else if (state == GameState.MainMenu && previous != GameState.MainMenu)
            {
                FadeFromBlack(0.35f);
            }
            if (state != GameState.Playing && state != GameState.Paused)
            {
                if (_introRoot != null) _introRoot.gameObject.SetActive(false);
                if (_comboRoot != null) _comboRoot.gameObject.SetActive(false);
            }
            if (_fader != null) _fader.transform.SetAsLastSibling();
        }

        // ------------------------------------------------------------------
        // Ciudad limpia (progreso total)
        // ------------------------------------------------------------------
        private void BuildCityMeter()
        {
            var box = CreateRect("CiudadLimpia", _menuPanel, new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(-20f, -160f), new Vector2(300f, 54f));
            var bg = box.gameObject.AddComponent<Image>();
            bg.sprite = _roundSprite; bg.type = Image.Type.Sliced; bg.color = new Color(0f, 0f, 0f, 0.5f);
            _cityText = CreateText("Texto", CreateRect("T", box, new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -2f), new Vector2(-16f, 26f)), "", 19, Color.white);
            var bar = CreateRect("Barra", box, new Vector2(0f, 0f), new Vector2(1f, 0f), new Vector2(0.5f, 0f), new Vector2(0f, 8f), new Vector2(-24f, 14f));
            var barBg = bar.gameObject.AddComponent<Image>();
            barBg.sprite = _roundSprite; barBg.type = Image.Type.Sliced; barBg.color = new Color(1f, 1f, 1f, 0.2f);
            _cityFill = CreateImage("Relleno", bar, new Color(0.3f, 0.9f, 0.45f), _roundSprite);
            _cityFill.type = Image.Type.Filled;
            _cityFill.fillMethod = Image.FillMethod.Horizontal;
        }

        private void RefreshCityMeter(GameManager gm)
        {
            if (_cityFill == null || gm == null) return;
            float k = gm.TotalStars / (float)(GameManager.LevelCount * 3);
            _cityFill.fillAmount = k;
            _cityText.text = "Limpia " + Mathf.RoundToInt(k * 100f) + "%   ·   Verde " + ViaLimpia.Park.ParkSave.AdultCount + "/" + ViaLimpia.Park.ParkSave.PlotCount + " árboles";
        }

        // ------------------------------------------------------------------
        // HUD extra
        // ------------------------------------------------------------------
        private void BuildHudExtras()
        {
            var rt = CreateRect("Distancia", _hudPanel, new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -72f), new Vector2(400f, 26f));
            _distanceText = CreateText("Texto", rt, "", 18, new Color(0.85f, 1f, 0.85f));
        }

        private void WowHud(GameManager gm)
        {
            var spawner = LevelSpawner.Instance;
            if (_distanceText != null && spawner != null)
            {
                float left = Mathf.Max(0f, spawner.LevelLength * (1f - spawner.LevelProgress));
                _distanceText.text = spawner.HasArrived ? "¡LLEGASTE!" : "Faltan " + Mathf.CeilToInt(left) + " m";
            }
            // "Golpe" del contador de basura al recoger.
            if (_trashText != null)
            {
                if (_lastTrash >= 0 && gm.TrashCollected > _lastTrash) _trashPunch = 1f;
                _lastTrash = gm.TrashCollected;
                _trashPunch = Mathf.MoveTowards(_trashPunch, 0f, Time.unscaledDeltaTime * 5f);
                var box = _trashText.transform.parent;
                box.localScale = Vector3.one * (1f + _trashPunch * 0.18f);
            }
        }

        // ------------------------------------------------------------------
        // Victoria: conteo animado, mejor combo y dato educativo
        // ------------------------------------------------------------------
        private void VictoryExtras(GameManager gm)
        {
            if (_vStats == null)
            {
                _vStats = CreateText("Stats", CreateRect("S", _victoryCard, new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -380f), new Vector2(-30f, 30f)), "", 20, Color.white);
                _vFact = CreateText("Dato", CreateRect("D", _victoryCard, new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -416f), new Vector2(-60f, 70f)), "", 18, new Color(0.75f, 1f, 0.7f), TextAnchor.MiddleCenter, false);
            }
            _vFact.text = "¿Sabías que...? " + LevelThemes.Get(gm.CurrentLevel).Fact;
            StartCoroutine(CountUp(gm));
        }

        private IEnumerator CountUp(GameManager gm)
        {
            int score = gm.CurrentScore, trash = gm.TrashCollected, total = gm.LevelTrashTotal, coins = gm.CoinsCollected;
            int best = ComboSystem.Instance != null ? ComboSystem.Instance.BestCombo : 0;
            float t = 0f;
            while (t < 1.3f)
            {
                t += Time.unscaledDeltaTime;
                float k = Mathf.SmoothStep(0f, 1f, t / 1.3f);
                _vTrash.text = "Basura recogida: " + Mathf.RoundToInt(trash * k) + " / " + total;
                _vStats.text = "Puntaje " + Mathf.RoundToInt(score * k).ToString("N0") + "  ·  Monedas +" + Mathf.RoundToInt(coins * k) +
                               (best >= 3 ? "  ·  Combo x" + best : "");
                yield return null;
            }
        }

        // ------------------------------------------------------------------
        // Volumen y calidad
        // ------------------------------------------------------------------
        private void AddVolumeSliders(RectTransform card, float top)
        {
            CreateSlider(card, "Música", top, GameSettings.MusicVolume, v =>
            {
                GameSettings.MusicVolume = v;
                MusicManager.Instance?.RefreshVolume();
            });
            CreateSlider(card, "Efectos", top - 58f, GameSettings.SfxVolume, v =>
            {
                GameSettings.SfxVolume = v;
            }, true);
        }

        private void CreateSlider(RectTransform card, string label, float top, float value, System.Action<float> onChange, bool previewSfx = false)
        {
            var row = CreateRect("Fila_" + label, card, new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, top), new Vector2(420f, 44f));
            var lab = CreateText("Etiqueta", CreateRect("E", row, new Vector2(0f, 0f), new Vector2(0f, 1f), new Vector2(0f, 0.5f), Vector2.zero, new Vector2(120f, 0f)), label, 22, Color.white, TextAnchor.MiddleLeft);
            var valueText = CreateText("Valor", CreateRect("V", row, new Vector2(1f, 0f), new Vector2(1f, 1f), new Vector2(1f, 0.5f), Vector2.zero, new Vector2(64f, 0f)), "", 20, Yellow, TextAnchor.MiddleRight);

            var area = CreateRect("Deslizador", row, new Vector2(0f, 0.5f), new Vector2(1f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(-8f, 0f), new Vector2(-200f, 18f));
            area.offsetMin = new Vector2(124f, -9f);
            area.offsetMax = new Vector2(-72f, 9f);
            var bg = area.gameObject.AddComponent<Image>();
            bg.sprite = _roundSprite; bg.type = Image.Type.Sliced; bg.color = new Color(1f, 1f, 1f, 0.18f);

            var fillArea = Stretch("Relleno", area);
            var fill = CreateImage("Barra", fillArea, Green, _roundSprite);
            var handleArea = Stretch("Area", area);
            var handle = CreateRect("Perilla", handleArea, new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(30f, 30f));
            var hImg = handle.gameObject.AddComponent<Image>();
            hImg.sprite = _circleSprite; hImg.color = Color.white;

            var slider = area.gameObject.AddComponent<Slider>();
            slider.fillRect = fill.rectTransform;
            slider.handleRect = handle;
            slider.targetGraphic = hImg;
            slider.direction = Slider.Direction.LeftToRight;
            slider.minValue = 0f;
            slider.maxValue = 1f;
            slider.SetValueWithoutNotify(value);
            valueText.text = Mathf.RoundToInt(value * 100f) + "%";
            float lastSfx = 0f;
            slider.onValueChanged.AddListener(v =>
            {
                valueText.text = Mathf.RoundToInt(v * 100f) + "%";
                onChange?.Invoke(v);
                if (previewSfx && Time.unscaledTime - lastSfx > 0.12f)
                {
                    lastSfx = Time.unscaledTime;
                    AudioManager.Instance?.Play(SfxType.Trash, 0.6f);
                }
            });
            lab.raycastTarget = false;
        }

        private void ToggleQuality()
        {
            GameSettings.HighQuality = !GameSettings.HighQuality;
            RefreshQualityUI();
        }

        private void RefreshQualityUI()
        {
            if (_qualityValue != null) _qualityValue.text = GameSettings.HighQuality ? "CALIDAD: ALTA" : "CALIDAD: RÁPIDA";
        }
    }
}
