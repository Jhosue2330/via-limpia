using System;
using System.Collections;
using System.Collections.Generic;
using SubwaySurfers.Core;
using SubwaySurfers.Level;
using SubwaySurfers.PowerUps;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace SubwaySurfers.UI
{
    /// <summary>
    /// Toda la interfaz se construye por código (como en el original):
    /// menú, mapa de niveles, HUD, tutorial, pausa, fin de partida, victoria y ventanas.
    /// </summary>
    public partial class UIManager : MonoBehaviour
    {
        public static UIManager Instance { get; private set; }

        // ---------------- Colores ----------------
        private static readonly Color Gold = new Color(1f, 0.78f, 0.2f);
        private static readonly Color GoldDark = new Color(0.45f, 0.25f, 0.05f);
        private static readonly Color Yellow = new Color(1f, 0.85f, 0.15f);
        private static readonly Color Green = new Color(0.15f, 0.72f, 0.3f);
        private static readonly Color TrashGreen = new Color(0.2f, 0.62f, 0.25f);
        private static readonly Color Blue = new Color(0.16f, 0.45f, 0.9f);
        private static readonly Color Red = new Color(0.9f, 0.25f, 0.22f);
        private static readonly Color Orange = new Color(1f, 0.55f, 0.1f);
        private static readonly Color Purple = new Color(0.55f, 0.3f, 0.85f);
        private static readonly Color Copper = new Color(0.62f, 0.38f, 0.18f);
        private static readonly Color CopperDark = new Color(0.35f, 0.2f, 0.08f);
        private static readonly Color Navy = new Color(0.08f, 0.12f, 0.28f);
        private static readonly Color StarEmpty = new Color(0.25f, 0.25f, 0.3f, 0.9f);
        private static readonly Color PanelBg = new Color(0.07f, 0.1f, 0.2f, 0.92f);

        /// <summary>Posiciones de los 19 puestos del mapa (en píxeles de MapaNiveles.png, 1024x572).</summary>
        private static readonly Vector2[] MapSpots =
        {
            new Vector2(94, 503), new Vector2(189, 421), new Vector2(301, 384), new Vector2(420, 409),
            new Vector2(543, 451), new Vector2(666, 459), new Vector2(768, 417), new Vector2(779, 346),
            new Vector2(683, 292), new Vector2(559, 288), new Vector2(437, 288), new Vector2(326, 263),
            new Vector2(364, 168), new Vector2(487, 151), new Vector2(610, 175), new Vector2(728, 200),
            new Vector2(842, 172), new Vector2(911, 101), new Vector2(976, 18)
        };
        private const float MapImageWidth = 1024f;
        private const float MapImageHeight = 572f;

        [SerializeField] private string _menuBackgroundPath = "ui/MenuFondo";
        [SerializeField] private string _menuBackgroundBlurPath = "ui/MenuFondoBlur";
        [SerializeField] private string _mapImagePath = "ui/MapaNiveles";

        private Font _font;
        private bool _customFont;
        private Sprite _roundSprite, _circleSprite, _starSprite, _lockSprite, _gearSprite, _speakerSprite, _muteSprite, _bagSprite, _arrowSprite;

        private Canvas _canvas;
        private CanvasScaler _scaler;

        // Menú
        private RectTransform _menuPanel;
        private CanvasGroup _menuGroup;
        private Text _menuHello, _menuCoinsText, _menuStarsText, _continueText;
        private Image _soundIcon;
        private RawImage _menuPiruImage;

        // Mapa
        private RectTransform _mapPanel;
        private Text _mapStarsText;
        private readonly List<MapButton> _mapButtons = new List<MapButton>();

        // HUD
        private RectTransform _hudPanel;
        private Text _scoreText, _coinsText, _trashText, _multText, _boardText, _levelLabel;
        private Image _levelFill;
        private RectTransform _levelMarker;
        private readonly Dictionary<PowerUpType, Image> _barFills = new Dictionary<PowerUpType, Image>();
        private readonly Dictionary<PowerUpType, GameObject> _barRoots = new Dictionary<PowerUpType, GameObject>();

        // Tutorial, toast
        private RectTransform _tutPanel;
        private Text _tutTitle, _tutKeys;
        private RectTransform _toastRoot;
        private Text _toastText;
        private float _toastTimer;

        // Pausa / fin / victoria
        private RectTransform _pausePanel, _gameOverPanel, _victoryPanel;
        private Text _goScore, _goCoins, _goRecord, _goLevel;
        private RectTransform _victoryCard;
        private Text _vTitle, _vTrash, _vHint;
        private Image[] _vStars;
        private Button _vNext, _vRetry;
        private RectTransform _confettiRoot;
        private readonly List<Confetti> _confetti = new List<Confetti>();

        // Ventanas
        private RectTransform _settingsPanel, _recordsPanel, _piruPanel, _shopPanel, _confirmPanel;
        private Text _soundValue, _recordsText, _piruText, _shopBalance, _upgradeLabel, _buyBoardLabel, _confirmText;
        private InputField _nameInput;
        private RawImage _piruWindowImage;
        private Action _confirmAction;

        private GameState _lastAppliedState = (GameState)(-1);
        private bool _subscribed;

        // Respaldo de clics: si el EventSystem no procesa el clic (pasa en algunos navegadores),
        // la propia UI busca el botón bajo el mouse y lo activa.
        private int _lastButtonInvokeFrame = -1;
        private GraphicRaycaster _raycaster;
        private PointerEventData _fallbackPointer;
        private readonly List<RaycastResult> _fallbackHits = new List<RaycastResult>();
        private int _mouseDownLogs;

        public bool IsModalOpen { get; private set; }

        private class MapButton
        {
            public int Level;
            public Button Button;
            public Image Circle;
            public Text Label;
            public Image[] Stars;
            public Image Lock;
        }

        private class Confetti
        {
            public RectTransform Rect;
            public Vector2 Velocity;
            public float Spin;
            public float Life;
        }

        // =====================================================================
        // Ciclo de vida
        // =====================================================================
        private void Awake()
        {
            if (Instance != null && Instance != this) { Destroy(this); return; }
            Instance = this;
            // Enchufe para Antigravity: si existe Resources/fonts/Titulo (.ttf/.otf), se usa esa fuente.
            _font = Resources.Load<Font>("fonts/Titulo");
            _customFont = _font != null;
            if (_font == null) _font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            CreateSprites();
            EnsureEventSystem();
            BuildCanvas();
            BuildMenu();
            BuildMap();
            BuildHud();
            BuildTutorialUI();
            BuildToast();
            BuildWow();
            BuildPause();
            BuildGameOver();
            BuildVictory();
            BuildSettingsWindow();
            BuildRecordsWindow();
            BuildPiruWindow();
            BuildShopWindow();
            BuildConfirmWindow();
        }

        private void Start()
        {
            Subscribe();
            var gm = GameManager.Instance;
            ApplyState(gm != null ? gm.CurrentState : GameState.MainMenu);
            if (gm != null && gm.ConsumeOpenMapRequest()) OpenMap();
        }

        private void OnDestroy()
        {
            var gm = GameManager.Instance;
            if (_subscribed && gm != null)
            {
                gm.OnGameStateChanged -= ApplyState;
                gm.OnProfileChanged -= RefreshMenu;
                gm.OnShowVictory -= OnShowVictory;
            }
            if (LevelSpawner.Instance != null) LevelSpawner.Instance.OnTutorialHint -= OnTutorialHint;
            if (PowerUpManager.Instance != null) PowerUpManager.Instance.OnPowerUpActivated -= OnPowerUpActivated;
        }

        private void Subscribe()
        {
            if (_subscribed) return;
            var gm = GameManager.Instance;
            if (gm == null) return;
            gm.OnGameStateChanged += ApplyState;
            gm.OnProfileChanged += RefreshMenu;
            gm.OnShowVictory += OnShowVictory;
            if (LevelSpawner.Instance != null) LevelSpawner.Instance.OnTutorialHint += OnTutorialHint;
            if (PowerUpManager.Instance != null) PowerUpManager.Instance.OnPowerUpActivated += OnPowerUpActivated;
            _subscribed = true;
        }

        private void Update()
        {
            UpdateScaler();
            HandleMenuKeys();
            UpdateHud();
            UpdateToast();
            UpdateConfetti();
            UpdatePark();
        }

        private void LateUpdate() => HandleClickFallback();

        private void OnApplicationFocus(bool focus)
        {
            // En WebGL a veces el EventSystem queda "sin foco" y deja de recibir clics.
            var es = EventSystem.current;
            if (focus && es != null && !es.isFocused) es.SendMessage("OnApplicationFocus", true, SendMessageOptions.DontRequireReceiver);
        }

        private void HandleClickFallback()
        {
            if (Input.GetMouseButtonDown(0))
            {
                var es = EventSystem.current;
                if (es != null && !es.isFocused) es.SendMessage("OnApplicationFocus", true, SendMessageOptions.DontRequireReceiver);
                if (_mouseDownLogs < 5)
                {
                    _mouseDownLogs++;
                    Debug.Log("[UI] clic en " + Input.mousePosition + " · EventSystem=" + (es != null) +
                              " foco=" + (es != null && es.isFocused) +
                              " módulo=" + (es != null && es.currentInputModule != null ? es.currentInputModule.GetType().Name : "ninguno"));
                }
            }

            if (!Input.GetMouseButtonUp(0)) return;
            // Si un botón ya respondió en este frame o en el anterior, no repetir.
            if (Time.frameCount - _lastButtonInvokeFrame <= 1) return;
            if (_raycaster == null) _raycaster = _canvas != null ? _canvas.GetComponent<GraphicRaycaster>() : null;
            var system = EventSystem.current;
            if (_raycaster == null || system == null) return;

            if (_fallbackPointer == null) _fallbackPointer = new PointerEventData(system);
            _fallbackPointer.position = Input.mousePosition;
            _fallbackHits.Clear();
            _raycaster.Raycast(_fallbackPointer, _fallbackHits);
            if (_fallbackHits.Count == 0) return;

            var target = _fallbackHits[0].gameObject;
            var button = target.GetComponentInParent<Button>();
            if (button == null || !button.IsInteractable()) return;
            Debug.Log("[UI] clic de respaldo en " + button.name);
            button.onClick.Invoke();
        }

        // =====================================================================
        // Estados
        // =====================================================================
        private void ApplyState(GameState state)
        {
            var previous = _lastAppliedState;
            _lastAppliedState = state;
            bool menu = state == GameState.MainMenu;
            _menuPanel.gameObject.SetActive(menu);
            _hudPanel.gameObject.SetActive(state == GameState.Playing || state == GameState.Paused);
            _pausePanel.gameObject.SetActive(state == GameState.Paused);
            _gameOverPanel.gameObject.SetActive(false);
            _victoryPanel.gameObject.SetActive(state == GameState.LevelComplete && _victoryPanel.gameObject.activeSelf);
            _tutPanel.gameObject.SetActive(false);
            if (menu)
            {
                CloseAllWindows();
                _mapPanel.gameObject.SetActive(false);
                _victoryPanel.gameObject.SetActive(false);
                RefreshMenu();
                StartCoroutine(PopIn(_menuPanel, 0.25f));
            }
            else _mapPanel.gameObject.SetActive(false);

            if (MenuStage.Instance != null) MenuStage.Instance.SetVisible(menu);

            if (state == GameState.GameOver) StartCoroutine(ShowGameOverDelayed());
            if (state == GameState.Playing) UpdateLevelUI();
            OnStateWow(state, previous);
        }

        private void HandleMenuKeys()
        {
            var gm = GameManager.Instance;
            if (gm == null) return;
            if (_nameInput != null && _nameInput.isFocused) return;

            if (gm.CurrentState == GameState.Playing || gm.CurrentState == GameState.Paused)
            {
                if (Input.GetKeyDown(KeyCode.Escape) || Input.GetKeyDown(KeyCode.P))
                {
                    if (gm.CurrentState == GameState.Playing) gm.PauseGame();
                    else gm.ResumeGame();
                }
                return;
            }

            if (gm.CurrentState != GameState.MainMenu) return;
            if (HandleParkKeys()) return;
            if (Input.GetKeyDown(KeyCode.Escape))
            {
                if (IsModalOpen) CloseAllWindows();
                else if (_mapPanel.gameObject.activeSelf) CloseMap();
                return;
            }
            if (IsModalOpen || _mapPanel.gameObject.activeSelf) return;
            if (Input.GetKeyDown(KeyCode.Return) || Input.GetKeyDown(KeyCode.KeypadEnter)) OnContinuePressed();
            else if (Input.GetKeyDown(KeyCode.N)) OnNewGamePressed();
            else if (Input.GetKeyDown(KeyCode.R)) OpenWindow(_recordsPanel);
            else if (Input.GetKeyDown(KeyCode.P)) OpenWindow(_piruPanel);
            else if (Input.GetKeyDown(KeyCode.T)) OpenWindow(_shopPanel);
            else if (Input.GetKeyDown(KeyCode.M)) OpenMap();
        }

        // =====================================================================
        // Construcción base
        // =====================================================================
        private void EnsureEventSystem()
        {
            if (EventSystem.current != null || FindFirstObjectByType<EventSystem>() != null) return;
            var es = new GameObject("EventSystem");
            es.AddComponent<EventSystem>();
            es.AddComponent<StandaloneInputModule>();
        }

        private void BuildCanvas()
        {
            var go = new GameObject("UI_Canvas");
            go.transform.SetParent(transform, false);
            _canvas = go.AddComponent<Canvas>();
            _canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            _canvas.sortingOrder = 10;
            _scaler = go.AddComponent<CanvasScaler>();
            _scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            _scaler.referenceResolution = new Vector2(1280f, 720f);
            _scaler.matchWidthOrHeight = 0.5f;
            go.AddComponent<GraphicRaycaster>();
        }

        private void UpdateScaler()
        {
            if (_scaler == null) return;
            float aspect = Screen.height > 0 ? Screen.width / (float)Screen.height : 1.6f;
            _scaler.matchWidthOrHeight = aspect >= 1.6f ? 1f : 0.35f;
        }

        // ---------------- Ayudas ----------------
        private RectTransform CreateRect(string name, Transform parent, Vector2 anchorMin, Vector2 anchorMax, Vector2 pivot, Vector2 pos, Vector2 size)
        {
            var go = new GameObject(name, typeof(RectTransform));
            var rt = (RectTransform)go.transform;
            rt.SetParent(parent, false);
            rt.anchorMin = anchorMin;
            rt.anchorMax = anchorMax;
            rt.pivot = pivot;
            rt.anchoredPosition = pos;
            rt.sizeDelta = size;
            return rt;
        }

        private RectTransform Stretch(string name, Transform parent)
        {
            var rt = CreateRect(name, parent, Vector2.zero, Vector2.one, new Vector2(0.5f, 0.5f), Vector2.zero, Vector2.zero);
            return rt;
        }

        private void SetAnchor(RectTransform rt, Vector2 anchor, Vector2 pos, Vector2 size)
        {
            rt.anchorMin = rt.anchorMax = anchor;
            rt.pivot = anchor;
            rt.anchoredPosition = pos;
            rt.sizeDelta = size;
        }

        private Image CreateImage(string name, Transform parent, Color color, Sprite sprite = null, bool sliced = true)
        {
            var rt = Stretch(name, parent);
            var img = rt.gameObject.AddComponent<Image>();
            img.sprite = sprite;
            img.color = color;
            if (sprite != null && sliced && sprite.border != Vector4.zero) img.type = Image.Type.Sliced;
            return img;
        }

        private Text CreateText(string name, Transform parent, string text, int size, Color color, TextAnchor align = TextAnchor.MiddleCenter, bool bold = true, bool outline = true)
        {
            var rt = Stretch(name, parent);
            var t = rt.gameObject.AddComponent<Text>();
            t.font = _font;
            t.text = text;
            t.fontSize = size;
            t.color = color;
            t.alignment = align;
            // La fuente Baloo 2 ya es ExtraBold: sin negrita artificial se lee más limpia.
            t.fontStyle = bold && !_customFont ? FontStyle.Bold : FontStyle.Normal;
            t.horizontalOverflow = HorizontalWrapMode.Wrap;
            t.verticalOverflow = VerticalWrapMode.Overflow;
            t.raycastTarget = false;
            if (outline)
            {
                var o = rt.gameObject.AddComponent<Outline>();
                o.effectColor = new Color(0f, 0f, 0f, 0.6f);
                float d = size < 24 ? 1.2f : 2f;
                o.effectDistance = new Vector2(d, -d);
                if (size < 24) o.effectColor = new Color(0f, 0f, 0f, 0.45f);
            }
            return t;
        }

        private Button CreateButton(string name, Transform parent, string label, Color color, Action onClick, int fontSize = 26, Color? textColor = null)
        {
            var rt = CreateRect(name, parent, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(260f, 70f));
            var img = rt.gameObject.AddComponent<Image>();
            img.sprite = _roundSprite;
            img.type = Image.Type.Sliced;
            img.color = color;
            var shadow = rt.gameObject.AddComponent<Shadow>();
            shadow.effectColor = new Color(0f, 0f, 0f, 0.45f);
            shadow.effectDistance = new Vector2(0f, -5f);
            var btn = rt.gameObject.AddComponent<Button>();
            rt.gameObject.AddComponent<ViaLimpia.ButtonFX>();
            var colors = btn.colors;
            colors.highlightedColor = new Color(1.08f, 1.08f, 1.08f);
            colors.pressedColor = new Color(0.8f, 0.8f, 0.8f);
            btn.colors = colors;
            btn.onClick.AddListener(() =>
            {
                _lastButtonInvokeFrame = Time.frameCount;
                AudioManager.Instance?.Play(SfxType.Button, 0.6f);
                onClick?.Invoke();
            });
            if (!string.IsNullOrEmpty(label))
                CreateText("Texto", rt, label, fontSize, textColor ?? Color.white);
            return btn;
        }

        /// <summary>Botón grande del menú (Continuar / Nuevo juego).</summary>
        private Button BigMenuButton(string name, Transform parent, string label, Color color, Color textColor, Action onClick, out Text text)
        {
            var b = CreateButton(name, parent, label, color, onClick, 30, textColor);
            text = b.GetComponentInChildren<Text>();
            StyleBigButton(b, textColor);
            return b;
        }

        private void StyleBigButton(Button b, Color textColor)
        {
            var t = b.GetComponentInChildren<Text>();
            if (t == null) return;
            var o = t.GetComponent<Outline>();
            if (o != null) o.effectColor = textColor.grayscale > 0.5f ? new Color(0f, 0f, 0f, 0.5f) : new Color(1f, 1f, 1f, 0.35f);
        }

        private Button IconButton(string name, Transform parent, Sprite icon, Color color, Action onClick, out Image iconImage)
        {
            var b = CreateButton(name, parent, null, color, onClick);
            iconImage = CreateImage("Icono", b.transform, Color.white, icon, false);
            iconImage.rectTransform.offsetMin = new Vector2(12f, 12f);
            iconImage.rectTransform.offsetMax = new Vector2(-12f, -12f);
            iconImage.preserveAspect = true;
            iconImage.raycastTarget = false;
            return b;
        }

        private Sprite LoadSprite(string path)
        {
            var tex = Resources.Load<Texture2D>(path);
            if (tex == null) return null;
            return Sprite.Create(tex, new Rect(0, 0, tex.width, tex.height), new Vector2(0.5f, 0.5f), 100f);
        }

        // =====================================================================
        // Menú principal
        // =====================================================================
        private void BuildMenu()
        {
            _menuPanel = Stretch("Menu", _canvas.transform);
            _menuGroup = _menuPanel.gameObject.AddComponent<CanvasGroup>();

            var bg = CreateImage("Fondo", _menuPanel, Color.white, LoadSprite(_menuBackgroundPath), false);
            bg.preserveAspect = false;
            if (bg.sprite == null) bg.color = new Color(0.45f, 0.65f, 0.85f);
            var bgFit = bg.gameObject.AddComponent<AspectRatioFitter>();
            bgFit.aspectMode = AspectRatioFitter.AspectMode.EnvelopeParent;
            bgFit.aspectRatio = bg.sprite != null ? bg.sprite.rect.width / bg.sprite.rect.height : 1.5f;
            // Pegado arriba para que el logo del fondo no se corte.
            bg.rectTransform.pivot = new Vector2(0.5f, 1f);
            bg.rectTransform.anchorMin = bg.rectTransform.anchorMax = new Vector2(0.5f, 1f);

            // Piru bailando (RenderTexture del MenuStage).
            var piruRt = CreateRect("PiruMenu", _menuPanel, new Vector2(0f, 0f), new Vector2(0f, 0f), new Vector2(0f, 0f), new Vector2(10f, 20f), new Vector2(430f, 430f));
            _menuPiruImage = piruRt.gameObject.AddComponent<RawImage>();
            _menuPiruImage.raycastTarget = false;

            // El logo "VIA LIMPIA" ya viene dibujado en MenuFondo.png; aquí solo va la cinta verde.
            if (bg.sprite == null)
            {
                var logo = CreateRect("Logo", _menuPanel, new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -28f), new Vector2(760f, 110f));
                AddLogoOutline(CreateText("Titulo", logo, "VÍA LIMPIA", 96, Gold));
            }
            var ribbon = CreateRect("Cinta", _menuPanel, new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -150f), new Vector2(430f, 46f));
            var ribbonImg = ribbon.gameObject.AddComponent<Image>();
            ribbonImg.sprite = _roundSprite; ribbonImg.type = Image.Type.Sliced; ribbonImg.color = TrashGreen;
            CreateText("Subtitulo", ribbon, "¡HUANCAYO SIN BASURA!", 28, Color.white);

            // Barra superior: configuración y sonido.
            var gear = IconButton("Configuracion", _menuPanel, _gearSprite, Blue, () => OpenWindow(_settingsPanel), out _);
            SetAnchor((RectTransform)gear.transform, new Vector2(0f, 1f), new Vector2(20f, -20f), new Vector2(76f, 76f));
            var sound = IconButton("Sonido", _menuPanel, _speakerSprite, Red, ToggleSound, out _soundIcon);
            SetAnchor((RectTransform)sound.transform, new Vector2(0f, 1f), new Vector2(20f, -108f), new Vector2(76f, 76f));

            // Monedas y saludo.
            var coinBox = CreateRect("Monedas", _menuPanel, new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(-20f, -20f), new Vector2(230f, 62f));
            var coinBg = coinBox.gameObject.AddComponent<Image>();
            coinBg.sprite = _roundSprite; coinBg.type = Image.Type.Sliced; coinBg.color = new Color(0f, 0f, 0f, 0.55f);
            var coinIcon = CreateImage("Icono", coinBox, Green, _bagSprite, false);
            SetAnchor(coinIcon.rectTransform, new Vector2(0f, 0.5f), new Vector2(10f, 0f), new Vector2(44f, 44f));
            coinIcon.rectTransform.pivot = new Vector2(0f, 0.5f);
            _menuCoinsText = CreateText("Valor", coinBox, "0", 32, Color.white, TextAnchor.MiddleRight);
            _menuCoinsText.rectTransform.offsetMax = new Vector2(-16f, 0f);

            var hello = CreateRect("Hola", _menuPanel, new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(-20f, -88f), new Vector2(420f, 36f));
            _menuHello = CreateText("Texto", hello, "", 24, Color.white, TextAnchor.MiddleRight);
            var stars = CreateRect("Estrellas", _menuPanel, new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(-20f, -122f), new Vector2(420f, 32f));
            _menuStarsText = CreateText("Texto", stars, "", 22, Yellow, TextAnchor.MiddleRight);

            // Botones grandes.
            var cont = BigMenuButton("Continuar", _menuPanel, "CONTINUAR · NIVEL 1", Yellow, Navy, OnContinuePressed, out _continueText);
            SetAnchor((RectTransform)cont.transform, new Vector2(1f, 0.5f), new Vector2(-60f, 40f), new Vector2(430f, 88f));
            var nuevo = BigMenuButton("NuevoJuego", _menuPanel, "NUEVO JUEGO", Green, Color.white, OnNewGamePressed, out _);
            SetAnchor((RectTransform)nuevo.transform, new Vector2(1f, 0.5f), new Vector2(-60f, -60f), new Vector2(430f, 80f));

            // Botones de madera inferiores.
            string[] labels = { "M\nMAPA", "#1\nRÉCORD", "P\nPIRU", "$\nTIENDA" };
            Action[] actions = { OpenMap, () => OpenWindow(_recordsPanel), () => OpenWindow(_piruPanel), () => OpenWindow(_shopPanel) };
            for (int i = 0; i < labels.Length; i++)
            {
                var b = CreateButton("Boton" + i, _menuPanel, labels[i], Copper, actions[i], 24);
                SetAnchor((RectTransform)b.transform, new Vector2(1f, 0f), new Vector2(-60f - (labels.Length - 1 - i) * 150f, 48f), new Vector2(136f, 96f));
                var outline = b.gameObject.AddComponent<Outline>();
                outline.effectColor = CopperDark;
                outline.effectDistance = new Vector2(3f, -3f);
            }

            // Ayuda de controles.
            var help = CreateRect("Controles", _menuPanel, new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0f, 6f), new Vector2(1100f, 30f));
            CreateText("Texto", help, "PC: A/D carril · W/Espacio saltar · S rodar · E tabla · Esc/P pausa", 20, Color.white, TextAnchor.MiddleCenter, false);
        }

        private void AddLogoOutline(Text t)
        {
            var o1 = t.GetComponent<Outline>();
            if (o1 != null) { o1.effectColor = GoldDark; o1.effectDistance = new Vector2(4f, -4f); }
            var o2 = t.gameObject.AddComponent<Outline>();
            o2.effectColor = new Color(0.25f, 0.12f, 0.02f);
            o2.effectDistance = new Vector2(-3f, 3f);
            var s = t.gameObject.AddComponent<Shadow>();
            s.effectColor = new Color(0f, 0f, 0f, 0.5f);
            s.effectDistance = new Vector2(0f, -8f);
        }

        public void RefreshMenu()
        {
            var gm = GameManager.Instance;
            if (gm == null) return;
            _menuCoinsText.text = gm.TotalCoins.ToString("N0");
            string nick = string.IsNullOrEmpty(gm.Nickname) ? "guardián" : gm.Nickname;
            _menuHello.text = "¡Hola, " + nick + "!";
            _menuStarsText.text = "★ " + gm.TotalStars + " / " + (GameManager.LevelCount * 3);
            RefreshCityMeter(gm);
            _continueText.text = gm.HasProgress ? "CONTINUAR · NIVEL " + gm.MaxUnlockedLevel : "JUGAR · NIVEL 1";
            if (MenuStage.Instance != null)
            {
                _menuPiruImage.texture = MenuStage.Instance.Texture;
                if (_piruWindowImage != null) _piruWindowImage.texture = MenuStage.Instance.Texture;
            }
            _menuPiruImage.enabled = _menuPiruImage.texture != null;
            RefreshSoundUI();
            RefreshMap();
            RefreshWindows();
        }

        private void OnContinuePressed()
        {
            var gm = GameManager.Instance;
            if (gm == null) return;
            if (!gm.HasProgress) { gm.StartLevel(1); return; }
            OpenMap();
        }

        private void OnNewGamePressed()
        {
            var gm = GameManager.Instance;
            if (gm == null) return;
            if (!gm.HasProgress) { gm.StartLevel(1); return; }
            ShowConfirm("¿Empezar de nuevo?\nSe borrará el avance de niveles y estrellas.\n(Tus monedas y tablas se conservan.)", () =>
            {
                gm.ResetProgress();
                gm.StartLevel(1);
            });
        }

        private void ToggleSound()
        {
            var mm = MusicManager.Instance;
            if (mm == null) return;
            mm.SoundOn = !mm.SoundOn;
            RefreshSoundUI();
        }

        private void RefreshSoundUI()
        {
            bool on = MusicManager.Instance == null || MusicManager.Instance.SoundOn;
            if (_soundIcon != null) _soundIcon.sprite = on ? _speakerSprite : _muteSprite;
            if (_soundValue != null) _soundValue.text = on ? "SONIDO: SÍ" : "SONIDO: NO";
            RefreshQualityUI();
        }

        // =====================================================================
        // Mapa de niveles
        // =====================================================================
        private void BuildMap()
        {
            _mapPanel = Stretch("Mapa", _canvas.transform);
            var dim = CreateImage("Oscuro", _mapPanel, new Color(0f, 0f, 0f, 0.75f));
            dim.raycastTarget = true;

            var frame = CreateRect("Marco", _mapPanel, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, -10f), new Vector2(1180f, 1180f * MapImageHeight / MapImageWidth));
            var mapImg = frame.gameObject.AddComponent<Image>();
            mapImg.sprite = LoadSprite(_mapImagePath);
            if (mapImg.sprite == null) mapImg.color = new Color(0.4f, 0.7f, 0.35f);
            var outline = frame.gameObject.AddComponent<Outline>();
            outline.effectColor = CopperDark;
            outline.effectDistance = new Vector2(6f, -6f);

            for (int i = 0; i < MapSpots.Length && i < GameManager.LevelCount; i++) CreateMapButton(frame, i + 1, MapSpots[i]);

            var title = CreateRect("Titulo", _mapPanel, new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -4f), new Vector2(800f, 50f));
            CreateText("Texto", title, "ELIGE TU NIVEL", 40, Gold);
            var starsRt = CreateRect("Estrellas", _mapPanel, new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(-24f, -10f), new Vector2(300f, 40f));
            _mapStarsText = CreateText("Texto", starsRt, "", 28, Yellow, TextAnchor.MiddleRight);

            var back = CreateButton("Volver", _mapPanel, "◀ MENÚ", Red, CloseMap, 24);
            SetAnchor((RectTransform)back.transform, new Vector2(0f, 1f), new Vector2(20f, -10f), new Vector2(170f, 54f));
            _mapPanel.gameObject.SetActive(false);
        }

        private void CreateMapButton(RectTransform frame, int level, Vector2 spot)
        {
            var mb = new MapButton { Level = level };
            float x = spot.x / MapImageWidth;
            float y = 1f - spot.y / MapImageHeight;
            var rt = CreateRect("Nivel" + level, frame, new Vector2(x, y), new Vector2(x, y), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(64f, 46f));
            mb.Circle = rt.gameObject.AddComponent<Image>();
            mb.Circle.sprite = _circleSprite;
            mb.Button = rt.gameObject.AddComponent<Button>();
            mb.Button.onClick.AddListener(() =>
            {
                _lastButtonInvokeFrame = Time.frameCount;
                AudioManager.Instance?.Play(SfxType.Button, 0.6f);
                PlayLevel(level);
            });
            mb.Label = CreateText("Numero", rt, level.ToString(), 26, Navy, TextAnchor.MiddleCenter, true, false);
            mb.Lock = CreateImage("Candado", rt, new Color(0.25f, 0.25f, 0.3f), _lockSprite, false);
            mb.Lock.rectTransform.offsetMin = new Vector2(16f, 8f);
            mb.Lock.rectTransform.offsetMax = new Vector2(-16f, -8f);
            mb.Lock.preserveAspect = true;
            mb.Lock.raycastTarget = false;

            mb.Stars = new Image[3];
            for (int s = 0; s < 3; s++)
            {
                var st = CreateRect("Estrella" + s, rt, new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0.5f, 1f), new Vector2((s - 1) * 20f, 4f + (s == 1 ? -4f : 0f)), new Vector2(20f, 20f));
                mb.Stars[s] = st.gameObject.AddComponent<Image>();
                mb.Stars[s].sprite = _starSprite;
                mb.Stars[s].raycastTarget = false;
            }
            _mapButtons.Add(mb);
        }

        private void RefreshMap()
        {
            var gm = GameManager.Instance;
            if (gm == null) return;
            int max = gm.MaxUnlockedLevel;
            foreach (var mb in _mapButtons)
            {
                bool unlocked = mb.Level <= max;
                int stars = gm.GetLevelStars(mb.Level);
                mb.Button.interactable = unlocked;
                mb.Circle.color = !unlocked ? new Color(0.75f, 0.75f, 0.78f) : mb.Level == max ? Yellow : Color.white;
                mb.Label.enabled = unlocked;
                mb.Lock.enabled = !unlocked;
                for (int s = 0; s < 3; s++)
                {
                    mb.Stars[s].enabled = unlocked;
                    mb.Stars[s].color = s < stars ? Gold : StarEmpty;
                }
            }
            if (_mapStarsText != null) _mapStarsText.text = "★ " + gm.TotalStars + " / " + (GameManager.LevelCount * 3);
        }

        public void OpenMap()
        {
            CloseAllWindows();
            RefreshMap();
            _mapPanel.gameObject.SetActive(true);
            _mapPanel.SetAsLastSibling();
            StartCoroutine(PopIn(_mapPanel, 0.2f));
        }

        public void CloseMap() => _mapPanel.gameObject.SetActive(false);

        private void PlayLevel(int level)
        {
            CloseMap();
            GameManager.Instance?.PlayLevelFromMenu(level);
        }

        // =====================================================================
        // HUD
        // =====================================================================
        private void BuildHud()
        {
            _hudPanel = Stretch("HUD", _canvas.transform);

            // Puntaje (arriba a la izquierda).
            var scoreBox = CreateRect("Puntaje", _hudPanel, new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(18f, -16f), new Vector2(280f, 56f));
            var sbg = scoreBox.gameObject.AddComponent<Image>();
            sbg.sprite = _roundSprite; sbg.type = Image.Type.Sliced; sbg.color = new Color(0f, 0f, 0f, 0.45f);
            _scoreText = CreateText("Valor", scoreBox, "0", 36, Color.white);

            var multBox = CreateRect("Multiplicador", _hudPanel, new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(304f, -16f), new Vector2(80f, 56f));
            var mbg = multBox.gameObject.AddComponent<Image>();
            mbg.sprite = _roundSprite; mbg.type = Image.Type.Sliced; mbg.color = Purple;
            _multText = CreateText("Valor", multBox, "x1", 30, Color.white);

            // Basura y monedas (arriba a la derecha).
            var trashBox = CreateRect("Basura", _hudPanel, new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(-104f, -16f), new Vector2(210f, 56f));
            var tbg = trashBox.gameObject.AddComponent<Image>();
            tbg.sprite = _roundSprite; tbg.type = Image.Type.Sliced; tbg.color = new Color(0f, 0f, 0f, 0.45f);
            var bag = CreateImage("Icono", trashBox, TrashGreen, _bagSprite, false);
            SetAnchor(bag.rectTransform, new Vector2(0f, 0.5f), new Vector2(8f, 0f), new Vector2(40f, 40f));
            bag.rectTransform.pivot = new Vector2(0f, 0.5f);
            _trashText = CreateText("Valor", trashBox, "0", 30, Color.white, TextAnchor.MiddleRight);
            _trashText.rectTransform.offsetMax = new Vector2(-12f, 0f);

            var coinBox = CreateRect("Monedas", _hudPanel, new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(-104f, -80f), new Vector2(270f, 46f));
            var cbg = coinBox.gameObject.AddComponent<Image>();
            cbg.sprite = _roundSprite; cbg.type = Image.Type.Sliced; cbg.color = new Color(0f, 0f, 0f, 0.35f);
            _coinsText = CreateText("Valor", coinBox, "+0", 23, Yellow, TextAnchor.MiddleRight);
            _coinsText.rectTransform.offsetMax = new Vector2(-12f, 0f);

            var boardBox = CreateRect("Tablas", _hudPanel, new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(-104f, -132f), new Vector2(210f, 40f));
            _boardText = CreateText("Valor", boardBox, "", 22, Color.white, TextAnchor.MiddleRight);
            _boardText.rectTransform.offsetMax = new Vector2(-12f, 0f);

            // Pausa.
            var pause = CreateButton("Pausa", _hudPanel, "II", Blue, () => GameManager.Instance?.PauseGame(), 30);
            SetAnchor((RectTransform)pause.transform, new Vector2(1f, 1f), new Vector2(-18f, -16f), new Vector2(72f, 56f));

            // Barra de progreso hacia el botadero.
            var bar = CreateRect("Progreso", _hudPanel, new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -20f), new Vector2(420f, 22f));
            var barBg = bar.gameObject.AddComponent<Image>();
            barBg.sprite = _roundSprite; barBg.type = Image.Type.Sliced; barBg.color = new Color(0f, 0f, 0f, 0.5f);
            _levelFill = CreateImage("Relleno", bar, Green, _roundSprite);
            _levelFill.type = Image.Type.Filled;
            _levelFill.fillMethod = Image.FillMethod.Horizontal;
            _levelFill.fillAmount = 0f;
            _levelFill.rectTransform.offsetMin = new Vector2(3f, 3f);
            _levelFill.rectTransform.offsetMax = new Vector2(-3f, -3f);
            _levelMarker = CreateRect("Marcador", bar, new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(30f, 30f));
            var markerImg = _levelMarker.gameObject.AddComponent<Image>();
            markerImg.sprite = _circleSprite; markerImg.color = Orange;
            var label = CreateRect("Etiqueta", _hudPanel, new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -44f), new Vector2(500f, 30f));
            _levelLabel = CreateText("Texto", label, "NIVEL 1", 22, Color.white);

            // Barras de power-ups (lado derecho).
            var types = new[] { PowerUpType.CoinMagnet, PowerUpType.Jetpack, PowerUpType.SuperSneakers, PowerUpType.ScoreMultiplier, PowerUpType.Hoverboard };
            var names = new[] { "IMÁN", "JETPACK", "ZAPATILLAS", "x2", "TABLA" };
            var colors = new[] { Red, Orange, Blue, Purple, Green };
            for (int i = 0; i < types.Length; i++)
            {
                var root = CreateRect("Barra_" + types[i], _hudPanel, new Vector2(1f, 0.5f), new Vector2(1f, 0.5f), new Vector2(1f, 0.5f), new Vector2(-18f, 60f - i * 44f), new Vector2(220f, 36f));
                var rbg = root.gameObject.AddComponent<Image>();
                rbg.sprite = _roundSprite; rbg.type = Image.Type.Sliced; rbg.color = new Color(0f, 0f, 0f, 0.5f);
                var fill = CreateImage("Relleno", root, colors[i], _roundSprite);
                fill.type = Image.Type.Filled; fill.fillMethod = Image.FillMethod.Horizontal;
                fill.rectTransform.offsetMin = new Vector2(3f, 3f); fill.rectTransform.offsetMax = new Vector2(-3f, -3f);
                CreateText("Nombre", root, names[i], 20, Color.white);
                _barFills[types[i]] = fill;
                _barRoots[types[i]] = root.gameObject;
                root.gameObject.SetActive(false);
            }
            _hudPanel.gameObject.SetActive(false);
        }

        private void UpdateHud()
        {
            if (_hudPanel == null || !_hudPanel.gameObject.activeSelf) return;
            var gm = GameManager.Instance;
            if (gm == null) return;
            UpdateScore(gm);
            UpdateCoins(gm);
            UpdateLevelUI();
            WowHud(gm);

            var power = PowerUpManager.Instance;
            foreach (var kv in _barFills)
            {
                float r = power != null ? power.GetRemainingNormalized(kv.Key) : 0f;
                var root = _barRoots[kv.Key];
                if (root.activeSelf != r > 0f) root.SetActive(r > 0f);
                kv.Value.fillAmount = r;
            }
        }

        private void UpdateScore(GameManager gm)
        {
            _scoreText.text = gm.CurrentScore.ToString("N0");
            _multText.text = "x" + gm.CurrentMultiplier;
        }

        private void UpdateCoins(GameManager gm)
        {
            var spawner = LevelSpawner.Instance;
            int total = spawner != null ? spawner.TrashSpawned : 0;
            _trashText.text = gm.TrashCollected + (total > 0 ? " / " + total : "");
            // Verde cuando ya alcanzó la meta para pasar de nivel.
            bool goalReached = total > 0 && gm.TrashCollected >= Mathf.CeilToInt(total * gm.TwoStarRatio);
            _trashText.color = goalReached ? new Color(0.55f, 1f, 0.55f) : Color.white;
            _coinsText.text = "+" + gm.CoinsCollected + " monedas";
            _boardText.text = "Tablas: " + gm.Hoverboards + "  (E)";
        }

        private void UpdateLevelUI()
        {
            var gm = GameManager.Instance;
            var spawner = LevelSpawner.Instance;
            if (gm == null || _levelFill == null) return;
            float p = spawner != null ? spawner.LevelProgress : 0f;
            _levelFill.fillAmount = p;
            if (_levelMarker != null)
            {
                var parent = (RectTransform)_levelMarker.parent;
                _levelMarker.anchoredPosition = new Vector2(parent.rect.width * p, 0f);
            }
            _levelLabel.text = (gm.IsTutorialLevel ? "TUTORIAL · " : "") + "NIVEL " + gm.CurrentLevel + "  →  BOTADERO";
        }

        // =====================================================================
        // Tutorial y mensajes
        // =====================================================================
        private void BuildTutorialUI()
        {
            _tutPanel = CreateRect("Tutorial", _canvas.transform, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, 120f), new Vector2(620f, 190f));
            var bg = _tutPanel.gameObject.AddComponent<Image>();
            bg.sprite = _roundSprite; bg.type = Image.Type.Sliced; bg.color = PanelBg;
            var title = CreateRect("Titulo", _tutPanel, new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -16f), new Vector2(0f, 60f));
            _tutTitle = CreateText("Texto", title, "", 40, Yellow);
            var keys = CreateRect("Teclas", _tutPanel, new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0f, 24f), new Vector2(340f, 80f));
            var kbg = keys.gameObject.AddComponent<Image>();
            kbg.sprite = _roundSprite; kbg.type = Image.Type.Sliced; kbg.color = Color.white;
            _tutKeys = CreateText("Texto", keys, "", 44, Navy, TextAnchor.MiddleCenter, true, false);
            _tutPanel.gameObject.SetActive(false);
        }

        private void OnTutorialHint(TutorialHint hint) => ShowTutorialHint(hint);

        private void ShowTutorialHint(TutorialHint hint)
        {
            bool show = hint.Step != TutorialStep.None && hint.Step != TutorialStep.Done && !string.IsNullOrEmpty(hint.Title);
            if (hint.Step == TutorialStep.Done && !string.IsNullOrEmpty(hint.Title)) ShowToast(hint.Title);
            _tutPanel.gameObject.SetActive(show);
            if (!show) return;
            _tutTitle.text = hint.Title;
            _tutKeys.text = hint.Keys;
            StartCoroutine(AnimateTutorial());
        }

        private IEnumerator AnimateTutorial()
        {
            var keys = _tutKeys.transform.parent as RectTransform;
            while (_tutPanel.gameObject.activeSelf && keys != null)
            {
                float s = 1f + Mathf.Sin(Time.unscaledTime * 6f) * 0.06f;
                keys.localScale = new Vector3(s, s, 1f);
                yield return null;
            }
        }

        private void BuildToast()
        {
            _toastRoot = CreateRect("Aviso", _canvas.transform, new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0f, 90f), new Vector2(700f, 60f));
            var bg = _toastRoot.gameObject.AddComponent<Image>();
            bg.sprite = _roundSprite; bg.type = Image.Type.Sliced; bg.color = new Color(0f, 0f, 0f, 0.7f);
            bg.raycastTarget = false;
            _toastText = CreateText("Texto", _toastRoot, "", 26, Color.white);
            _toastRoot.gameObject.SetActive(false);
        }

        public void ShowToast(string message, float seconds = 2.2f)
        {
            if (_toastRoot == null) return;
            _toastText.text = message;
            _toastTimer = seconds;
            _toastRoot.gameObject.SetActive(true);
            _toastRoot.SetAsLastSibling();
        }

        private void UpdateToast()
        {
            if (_toastTimer <= 0f) return;
            _toastTimer -= Time.unscaledDeltaTime;
            if (_toastTimer <= 0f) _toastRoot.gameObject.SetActive(false);
        }

        private void OnPowerUpActivated(PowerUpType type)
        {
            switch (type)
            {
                case PowerUpType.CoinMagnet: ShowToast("¡Imán de basura!"); break;
                case PowerUpType.Jetpack: ShowToast("¡Jetpack! Recoge la basura en el aire"); break;
                case PowerUpType.SuperSneakers: ShowToast("¡Súper salto!"); break;
                case PowerUpType.ScoreMultiplier: ShowToast("¡Puntos x2!"); break;
                case PowerUpType.Hoverboard: ShowToast("¡Tabla activada! Te protege de un choque"); break;
            }
        }

        // =====================================================================
        // Pausa, fin de partida y victoria
        // =====================================================================
        private RectTransform CreateWindow(string name, string title, Vector2 size, bool closable = true)
        {
            var root = Stretch(name, _canvas.transform);
            var dim = CreateImage("Oscuro", root, new Color(0f, 0f, 0f, 0.6f));
            dim.raycastTarget = true;
            var card = CreateRect("Tarjeta", root, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, size);
            var bg = card.gameObject.AddComponent<Image>();
            bg.sprite = _roundSprite; bg.type = Image.Type.Sliced; bg.color = PanelBg;
            var outline = card.gameObject.AddComponent<Outline>();
            outline.effectColor = Gold; outline.effectDistance = new Vector2(3f, -3f);
            var t = CreateRect("Titulo", card, new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -14f), new Vector2(0f, 60f));
            CreateText("Texto", t, title, 40, Gold);
            if (closable)
            {
                var close = CreateButton("Cerrar", card, "X", Red, CloseAllWindows, 26);
                SetAnchor((RectTransform)close.transform, new Vector2(1f, 1f), new Vector2(-12f, -12f), new Vector2(54f, 54f));
            }
            root.gameObject.SetActive(false);
            return root;
        }

        private RectTransform Card(RectTransform window) => (RectTransform)window.Find("Tarjeta");

        private void BuildPause()
        {
            _pausePanel = CreateWindow("Pausa", "PAUSA", new Vector2(480f, 560f), false);
            var card = Card(_pausePanel);
            AddCardButton(card, "CONTINUAR", Green, () => GameManager.Instance?.ResumeGame(), 0);
            AddCardButton(card, "REINICIAR NIVEL", Yellow, () => GameManager.Instance?.RestartRun(), 1, Navy);
            AddCardButton(card, "MAPA", Blue, () => GameManager.Instance?.GoToMap(), 2);
            AddCardButton(card, "MENÚ", Red, () => GameManager.Instance?.GoToMainMenu(), 3);
            AddVolumeSliders(card, -410f);
        }

        private Button AddCardButton(RectTransform card, string label, Color color, Action action, int row, Color? textColor = null, float top = -100f)
        {
            var b = CreateButton(label, card, label, color, action, 26, textColor);
            var rt = (RectTransform)b.transform;
            rt.anchorMin = rt.anchorMax = new Vector2(0.5f, 1f);
            rt.pivot = new Vector2(0.5f, 1f);
            rt.anchoredPosition = new Vector2(0f, top - row * 74f);
            rt.sizeDelta = new Vector2(320f, 62f);
            return b;
        }

        private void BuildGameOver()
        {
            _gameOverPanel = CreateWindow("FinPartida", "¡OH NO! PIRU CHOCÓ", new Vector2(560f, 540f), false);
            var card = Card(_gameOverPanel);
            var info = CreateRect("Info", card, new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -86f), new Vector2(-40f, 180f));
            _goLevel = CreateText("Nivel", CreateRect("L", info, new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(0.5f, 1f), Vector2.zero, new Vector2(0f, 40f)), "", 28, Color.white);
            _goScore = CreateText("Puntaje", CreateRect("S", info, new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -44f), new Vector2(0f, 40f)), "", 30, Color.white);
            _goCoins = CreateText("Monedas", CreateRect("C", info, new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -88f), new Vector2(0f, 40f)), "", 26, Yellow);
            _goRecord = CreateText("Record", CreateRect("R", info, new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -132f), new Vector2(0f, 40f)), "", 26, Orange);
            AddCardButton(card, "REINTENTAR", Green, () => GameManager.Instance?.RestartRun(), 0, null, -290f);
            AddCardButton(card, "MAPA", Blue, () => GameManager.Instance?.GoToMap(), 1, null, -290f);
            AddCardButton(card, "MENÚ", Red, () => GameManager.Instance?.GoToMainMenu(), 2, null, -290f);
        }

        private IEnumerator ShowGameOverDelayed()
        {
            yield return new WaitForSecondsRealtime(1.1f);
            var gm = GameManager.Instance;
            if (gm == null || gm.CurrentState != GameState.GameOver) yield break;
            _goLevel.text = "Nivel " + gm.CurrentLevel + " · Basura: " + gm.TrashCollected;
            _goScore.text = "Puntaje: " + gm.CurrentScore.ToString("N0");
            _goCoins.text = "Monedas: +" + gm.CoinsCollected;
            _goRecord.text = gm.IsNewRecord ? "¡NUEVO RÉCORD!" : "Récord: " + gm.HighScore.ToString("N0");
            _gameOverPanel.gameObject.SetActive(true);
            _gameOverPanel.SetAsLastSibling();
            StartCoroutine(PopIn(Card(_gameOverPanel), 0.25f));
        }

        private void BuildVictory()
        {
            _victoryPanel = CreateWindow("Victoria", "¡LLEGASTE AL BOTADERO!", new Vector2(680f, 700f), false);
            _victoryCard = Card(_victoryPanel);
            var lvl = CreateRect("Nivel", _victoryCard, new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -78f), new Vector2(0f, 40f));
            _vTitle = CreateText("Texto", lvl, "", 28, Color.white);

            _vStars = new Image[3];
            for (int i = 0; i < 3; i++)
            {
                float size = i == 1 ? 130f : 104f;
                var st = CreateRect("Estrella" + i, _victoryCard, new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0.5f, 0.5f), new Vector2((i - 1) * 140f, i == 1 ? -200f : -186f), new Vector2(size, size));
                _vStars[i] = st.gameObject.AddComponent<Image>();
                _vStars[i].sprite = _starSprite;
                _vStars[i].color = StarEmpty;
            }

            var trash = CreateRect("Basura", _victoryCard, new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -280f), new Vector2(0f, 40f));
            _vTrash = CreateText("Texto", trash, "", 30, Color.white);
            var hint = CreateRect("Pista", _victoryCard, new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -318f), new Vector2(-40f, 56f));
            _vHint = CreateText("Texto", hint, "", 20, Yellow);

            _vNext = AddCardButton(_victoryCard, "SIGUIENTE NIVEL", Green, () => GameManager.Instance?.StartNextLevel(), 0, null, -506f);
            _vRetry = AddCardButton(_victoryCard, "REPETIR", Yellow, () => GameManager.Instance?.RestartRun(), 1, Navy, -506f);
            var map = CreateButton("Mapa", _victoryCard, "MAPA", Blue, () => GameManager.Instance?.GoToMap(), 24);
            SetAnchor((RectTransform)map.transform, new Vector2(1f, 0f), new Vector2(-20f, 20f), new Vector2(130f, 52f));
            _vRetry.transform.SetAsLastSibling();

            _confettiRoot = Stretch("Confeti", _victoryPanel);
        }

        private void OnShowVictory()
        {
            var gm = GameManager.Instance;
            if (gm == null) return;
            _vTitle.text = "Nivel " + gm.CurrentLevel + (gm.IsTutorialLevel ? " (tutorial)" : "") + " completado";
            _vTrash.text = "Basura recogida: " + gm.TrashCollected + " / " + gm.LevelTrashTotal;
            if (gm.CurrentLevel >= GameManager.LevelCount && gm.LastStars >= GameManager.StarsToAdvance)
                _vHint.text = "¡Completaste todos los niveles! Huancayo está más limpia gracias a ti. (ODS 11)";
            else if (gm.UnlockedNewLevel)
                _vHint.text = "¡Nuevo nivel desbloqueado!";
            else if (!gm.CanAdvance)
                _vHint.text = "Necesitas " + GameManager.StarsToAdvance + " estrellas para avanzar: recoge al menos el " +
                              Mathf.RoundToInt(gm.TwoStarRatio * 100f) + "% de la basura.";
            else _vHint.text = "¡Sigue limpiando tu ciudad!";

            _vNext.gameObject.SetActive(gm.CanAdvance);
            ((RectTransform)_vRetry.transform).anchoredPosition = new Vector2(0f, gm.CanAdvance ? -506f - 74f : -506f);
            foreach (var s in _vStars) { s.color = StarEmpty; s.rectTransform.localScale = Vector3.one; }
            _victoryPanel.gameObject.SetActive(true);
            _victoryPanel.SetAsLastSibling();
            StartCoroutine(PopIn(_victoryCard, 0.3f));
            StartCoroutine(RevealStars(gm.LastStars));
            VictoryExtras(gm);
        }

        private IEnumerator RevealStars(int stars)
        {
            yield return new WaitForSecondsRealtime(0.45f);
            for (int i = 0; i < stars && i < 3; i++)
            {
                var star = _vStars[i];
                star.color = Gold;
                AudioManager.Instance?.Play(SfxType.Star, 0.7f, 1f + i * 0.12f);
                float t = 0f;
                while (t < 0.25f)
                {
                    t += Time.unscaledDeltaTime;
                    float s = 1f + Mathf.Sin(Mathf.Clamp01(t / 0.25f) * Mathf.PI) * 0.4f;
                    star.rectTransform.localScale = new Vector3(s, s, 1f);
                    yield return null;
                }
                star.rectTransform.localScale = Vector3.one;
                SpawnConfetti(star.rectTransform.position, 14);
                yield return new WaitForSecondsRealtime(0.15f);
            }
            if (stars >= 2) SpawnConfetti(_victoryCard.position, 40);
        }

        private void SpawnConfetti(Vector3 screenPos, int count)
        {
            Color[] palette = { Gold, Green, Red, Blue, Orange, Purple };
            for (int i = 0; i < count; i++)
            {
                var rt = CreateRect("c", _confettiRoot, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(12f, 18f));
                rt.position = screenPos;
                var img = rt.gameObject.AddComponent<Image>();
                img.color = palette[UnityEngine.Random.Range(0, palette.Length)];
                img.raycastTarget = false;
                _confetti.Add(new Confetti
                {
                    Rect = rt,
                    Velocity = new Vector2(UnityEngine.Random.Range(-420f, 420f), UnityEngine.Random.Range(250f, 700f)),
                    Spin = UnityEngine.Random.Range(-540f, 540f),
                    Life = UnityEngine.Random.Range(1.2f, 2.2f)
                });
            }
        }

        private void UpdateConfetti()
        {
            float dt = Time.unscaledDeltaTime;
            float scale = _canvas != null ? _canvas.scaleFactor : 1f;
            for (int i = _confetti.Count - 1; i >= 0; i--)
            {
                var c = _confetti[i];
                c.Life -= dt;
                if (c.Life <= 0f || c.Rect == null)
                {
                    if (c.Rect != null) Destroy(c.Rect.gameObject);
                    _confetti.RemoveAt(i);
                    continue;
                }
                c.Velocity += Vector2.down * 900f * dt;
                c.Rect.position += (Vector3)(c.Velocity * dt * scale);
                c.Rect.Rotate(0f, 0f, c.Spin * dt);
            }
        }

        // =====================================================================
        // Ventanas del menú
        // =====================================================================
        private void BuildSettingsWindow()
        {
            _settingsPanel = CreateWindow("Configuracion", "CONFIGURACIÓN", new Vector2(600f, 640f));
            var card = Card(_settingsPanel);
            var sound = AddCardButton(card, "SONIDO", Blue, ToggleSound, 0, null, -84f);
            ((RectTransform)sound.transform).sizeDelta = new Vector2(250f, 54f);
            ((RectTransform)sound.transform).anchoredPosition = new Vector2(-135f, -84f);
            _soundValue = sound.GetComponentInChildren<Text>();
            var quality = AddCardButton(card, "CALIDAD", Purple, ToggleQuality, 0, null, -84f);
            ((RectTransform)quality.transform).sizeDelta = new Vector2(250f, 54f);
            ((RectTransform)quality.transform).anchoredPosition = new Vector2(135f, -84f);
            _qualityValue = quality.GetComponentInChildren<Text>();
            AddVolumeSliders(card, -156f);

            var nameLabel = CreateRect("NombreEtiqueta", card, new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -330f), new Vector2(0f, 34f));
            CreateText("Texto", nameLabel, "Tu nombre:", 24, Color.white);
            var field = CreateRect("Nombre", card, new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -368f), new Vector2(320f, 56f));
            var fieldBg = field.gameObject.AddComponent<Image>();
            fieldBg.sprite = _roundSprite; fieldBg.type = Image.Type.Sliced; fieldBg.color = Color.white;
            _nameInput = field.gameObject.AddComponent<InputField>();
            var text = CreateText("Texto", field, "", 26, Navy, TextAnchor.MiddleCenter, false, false);
            text.supportRichText = false;
            var ph = CreateText("Placeholder", field, "Escribe tu nombre", 24, new Color(0.4f, 0.4f, 0.45f), TextAnchor.MiddleCenter, false, false);
            ph.fontStyle = FontStyle.Italic;
            _nameInput.textComponent = text;
            _nameInput.placeholder = ph;
            _nameInput.characterLimit = 16;
            _nameInput.onEndEdit.AddListener(v => { if (GameManager.Instance != null) GameManager.Instance.Nickname = v; RefreshMenu(); });

            AddCardButton(card, "BORRAR AVANCE", Red, () => ShowConfirm("¿Borrar el avance de niveles y estrellas?", () => GameManager.Instance?.ResetProgress()), 0, null, -450f);
        }

        private void BuildRecordsWindow()
        {
            _recordsPanel = CreateWindow("Records", "#1 RÉCORD", new Vector2(560f, 420f));
            var body = CreateRect("Cuerpo", Card(_recordsPanel), new Vector2(0f, 0f), new Vector2(1f, 1f), new Vector2(0.5f, 0.5f), new Vector2(0f, -30f), new Vector2(-60f, -120f));
            _recordsText = CreateText("Texto", body, "", 28, Color.white, TextAnchor.MiddleCenter, false);
        }

        private void BuildPiruWindow()
        {
            _piruPanel = CreateWindow("Piru", "PIRU", new Vector2(820f, 520f));
            var card = Card(_piruPanel);
            var img = CreateRect("Render", card, new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), new Vector2(20f, -20f), new Vector2(380f, 380f));
            _piruWindowImage = img.gameObject.AddComponent<RawImage>();
            _piruWindowImage.raycastTarget = false;
            var text = CreateRect("Texto", card, new Vector2(0f, 0f), new Vector2(1f, 1f), new Vector2(0.5f, 0.5f), new Vector2(200f, -30f), new Vector2(-440f, -120f));
            _piruText = CreateText("Texto", text, "", 24, Color.white, TextAnchor.MiddleLeft, false);
        }

        private void BuildShopWindow()
        {
            _shopPanel = CreateWindow("Tienda", "$ TIENDA", new Vector2(600f, 470f));
            var card = Card(_shopPanel);
            var bal = CreateRect("Saldo", card, new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -80f), new Vector2(0f, 44f));
            _shopBalance = CreateText("Texto", bal, "", 30, Yellow);

            var up = AddCardButton(card, "MEJORAR", Purple, () =>
            {
                var gm = GameManager.Instance;
                if (gm != null && !gm.TryUpgradeMultiplier()) ShowToast("No te alcanzan las monedas");
                RefreshWindows();
            }, 0, null, -150f);
            ((RectTransform)up.transform).sizeDelta = new Vector2(480f, 80f);
            _upgradeLabel = up.GetComponentInChildren<Text>();
            _upgradeLabel.fontSize = 22;

            var board = AddCardButton(card, "TABLA", Green, () =>
            {
                var gm = GameManager.Instance;
                if (gm != null && !gm.TryBuyHoverboard()) ShowToast("No te alcanzan las monedas");
                RefreshWindows();
            }, 0, null, -250f);
            ((RectTransform)board.transform).sizeDelta = new Vector2(480f, 80f);
            _buyBoardLabel = board.GetComponentInChildren<Text>();
            _buyBoardLabel.fontSize = 22;

            var note = CreateRect("Nota", card, new Vector2(0f, 0f), new Vector2(1f, 0f), new Vector2(0.5f, 0f), new Vector2(0f, 22f), new Vector2(-40f, 50f));
            CreateText("Texto", note, "Las monedas se ganan recogiendo basura en las vías.", 20, new Color(0.8f, 0.85f, 1f), TextAnchor.MiddleCenter, false);
        }

        private void BuildConfirmWindow()
        {
            _confirmPanel = CreateWindow("Confirmar", "¿SEGURO?", new Vector2(600f, 360f), false);
            var card = Card(_confirmPanel);
            var body = CreateRect("Cuerpo", card, new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -84f), new Vector2(-50f, 130f));
            _confirmText = CreateText("Texto", body, "", 24, Color.white, TextAnchor.MiddleCenter, false);
            var yes = CreateButton("Si", card, "SÍ", Green, () =>
            {
                var a = _confirmAction;
                _confirmAction = null;
                _confirmPanel.gameObject.SetActive(false);
                IsModalOpen = false;
                a?.Invoke();
                RefreshMenu();
            }, 28);
            SetAnchor((RectTransform)yes.transform, new Vector2(0.5f, 0f), new Vector2(-100f, 30f), new Vector2(170f, 64f));
            ((RectTransform)yes.transform).pivot = new Vector2(0.5f, 0f);
            var no = CreateButton("No", card, "NO", Red, () =>
            {
                _confirmAction = null;
                _confirmPanel.gameObject.SetActive(false);
                IsModalOpen = false;
            }, 28);
            SetAnchor((RectTransform)no.transform, new Vector2(0.5f, 0f), new Vector2(100f, 30f), new Vector2(170f, 64f));
            ((RectTransform)no.transform).pivot = new Vector2(0.5f, 0f);
        }

        private void ShowConfirm(string message, Action onYes)
        {
            CloseAllWindows();
            _confirmText.text = message;
            _confirmAction = onYes;
            _confirmPanel.gameObject.SetActive(true);
            _confirmPanel.SetAsLastSibling();
            IsModalOpen = true;
            StartCoroutine(PopIn(Card(_confirmPanel), 0.2f));
        }

        private void RefreshWindows()
        {
            var gm = GameManager.Instance;
            if (gm == null) return;
            if (_recordsText != null)
            {
                int done = 0;
                for (int i = 1; i <= GameManager.LevelCount; i++) if (gm.GetLevelStars(i) > 0) done++;
                _recordsText.text = "Mejor puntaje: " + gm.HighScore.ToString("N0") +
                                    "\nEstrellas: " + gm.TotalStars + " / " + (GameManager.LevelCount * 3) +
                                    "\nNiveles completados: " + done + " / " + GameManager.LevelCount +
                                    "\nMonedas: " + gm.TotalCoins.ToString("N0");
            }
            if (_piruText != null)
            {
                _piruText.text = "<b>Piru, el guardián de las vías</b>\n\n" +
                                 "Corre por las vías del tren de Huancayo recogiendo la basura " +
                                 "hasta llegar al botadero. ¡Una sola misión: limpiar tu ciudad! (ODS 11)\n\n" +
                                 "Tablas: " + gm.Hoverboards + "\nMultiplicador base: x" + gm.BaseMultiplier;
                _piruText.supportRichText = true;
            }
            if (_shopBalance != null) _shopBalance.text = "Tus monedas: " + gm.TotalCoins.ToString("N0");
            if (_upgradeLabel != null)
                _upgradeLabel.text = gm.BaseMultiplier >= 10
                    ? "MULTIPLICADOR AL MÁXIMO (x10)"
                    : "MEJORAR MULTIPLICADOR x" + gm.BaseMultiplier + " → x" + (gm.BaseMultiplier + 1) + "   (" + gm.MultiplierUpgradeCost + ")";
            if (_buyBoardLabel != null)
                _buyBoardLabel.text = "COMPRAR TABLA   (" + gm.HoverboardCost + ")   · tienes " + gm.Hoverboards;
            if (_menuCoinsText != null) _menuCoinsText.text = gm.TotalCoins.ToString("N0");
            if (_nameInput != null && !_nameInput.isFocused) _nameInput.text = gm.Nickname;
        }

        public void OpenWindow(RectTransform window)
        {
            if (window == null) return;
            CloseAllWindows();
            RefreshMenu();
            window.gameObject.SetActive(true);
            window.SetAsLastSibling();
            IsModalOpen = true;
            StartCoroutine(PopIn(Card(window), 0.2f));
        }

        public void CloseAllWindows()
        {
            foreach (var w in new[] { _settingsPanel, _recordsPanel, _piruPanel, _shopPanel, _confirmPanel, _viveroPanel })
                if (w != null) w.gameObject.SetActive(false);
            IsModalOpen = false;
        }

        private IEnumerator PopIn(RectTransform rt, float duration)
        {
            if (rt == null) yield break;
            float t = 0f;
            while (t < duration)
            {
                t += Time.unscaledDeltaTime;
                float k = Mathf.Clamp01(t / duration);
                float s = 1f + Mathf.Sin(k * Mathf.PI) * 0.06f;
                float scale = Mathf.Lerp(0.85f, 1f, k) * s;
                rt.localScale = new Vector3(scale, scale, 1f);
                yield return null;
            }
            rt.localScale = Vector3.one;
        }

        // =====================================================================
        // Sprites dibujados por código
        // =====================================================================
        private void CreateSprites()
        {
            _roundSprite = MakeSprite(64, (x, y) => RoundRect(x, y, 32f, 32f, 31f, 31f, 16f), new Vector4(20, 20, 20, 20));
            _circleSprite = MakeSprite(64, (x, y) => -(Dist(x, y, 32f, 32f) - 31f));
            _starSprite = MakeSprite(96, (x, y) => -PolygonSdf(x, y, StarPoints(48f, 48f, 46f, 19f)));
            _lockSprite = MakeSprite(64, (x, y) =>
            {
                float body = RoundRect(x, y, 32f, 22f, 22f, 16f, 4f);
                float ring = 4f - Mathf.Abs(Dist(x, y, 32f, 40f) - 12f);
                if (y < 36f) ring = -10f;
                return Mathf.Max(body, ring);
            });
            _gearSprite = MakeSprite(64, (x, y) =>
            {
                float a = Mathf.Atan2(y - 32f, x - 32f);
                float r = 24f + (Mathf.Cos(a * 8f) > 0.3f ? 6f : 0f);
                float outer = r - Dist(x, y, 32f, 32f);
                float hole = Dist(x, y, 32f, 32f) - 9f;
                return Mathf.Min(outer, hole);
            });
            _speakerSprite = MakeSprite(64, (x, y) => Mathf.Max(SpeakerBody(x, y), Wave(x, y, 14f), Wave(x, y, 24f)));
            _muteSprite = MakeSprite(64, (x, y) =>
            {
                float cross1 = 3f - Mathf.Abs((x - 48f) - (y - 32f)) * 0.7071f;
                float cross2 = 3f - Mathf.Abs((x - 48f) + (y - 32f)) * 0.7071f;
                float inBox = Mathf.Max(Mathf.Abs(x - 48f), Mathf.Abs(y - 32f)) < 11f ? 1f : -10f;
                return Mathf.Max(SpeakerBody(x, y), Mathf.Min(Mathf.Max(cross1, cross2), inBox));
            });
            _bagSprite = MakeSprite(64, (x, y) =>
            {
                float body = -(Dist(x, y, 32f, 26f) - 22f);
                float knot = RoundRect(x, y, 32f, 50f, 8f, 8f, 3f);
                return Mathf.Max(body, knot);
            });
            _arrowSprite = MakeSprite(64, (x, y) => -PolygonSdf(x, y, new[] { new Vector2(32, 6), new Vector2(58, 34), new Vector2(42, 34), new Vector2(42, 58), new Vector2(22, 58), new Vector2(22, 34), new Vector2(6, 34) }));
        }

        private static float SpeakerBody(float x, float y)
        {
            return -PolygonSdf(x, y, new[] { new Vector2(8, 24), new Vector2(18, 24), new Vector2(32, 10), new Vector2(32, 54), new Vector2(18, 40), new Vector2(8, 40) });
        }

        private static float Wave(float x, float y, float radius)
        {
            if (x < 36f) return -10f;
            float d = Mathf.Abs(Dist(x, y, 30f, 32f) - radius);
            float ang = Mathf.Abs(Mathf.Atan2(y - 32f, x - 30f));
            if (ang > 0.85f) return -10f;
            return 2.6f - d;
        }

        /// <summary>Crea un sprite blanco a partir de una función de distancia (positivo = dentro).</summary>
        private static Sprite MakeSprite(int size, Func<float, float, float> sdf, Vector4 border = default)
        {
            var tex = new Texture2D(size, size, TextureFormat.RGBA32, false) { wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear };
            var px = new Color32[size * size];
            for (int y = 0; y < size; y++)
                for (int x = 0; x < size; x++)
                {
                    float d = sdf(x + 0.5f, y + 0.5f);
                    byte a = (byte)(Mathf.Clamp01(d + 0.5f) * 255f);
                    px[y * size + x] = new Color32(255, 255, 255, a);
                }
            tex.SetPixels32(px);
            tex.Apply();
            return Sprite.Create(tex, new Rect(0, 0, size, size), new Vector2(0.5f, 0.5f), 100f, 0, SpriteMeshType.FullRect, border);
        }

        private static float Dist(float x, float y, float cx, float cy) => Mathf.Sqrt((x - cx) * (x - cx) + (y - cy) * (y - cy));

        /// <summary>Distancia (positiva dentro) a un rectángulo redondeado centrado en (cx, cy).</summary>
        private static float RoundRect(float x, float y, float cx, float cy, float hw, float hh, float r)
        {
            float qx = Mathf.Abs(x - cx) - (hw - r);
            float qy = Mathf.Abs(y - cy) - (hh - r);
            float outside = Mathf.Sqrt(Mathf.Max(qx, 0f) * Mathf.Max(qx, 0f) + Mathf.Max(qy, 0f) * Mathf.Max(qy, 0f));
            float inside = Mathf.Min(Mathf.Max(qx, qy), 0f);
            return -(outside + inside - r);
        }

        private static float SegmentDist(Vector2 p, Vector2 a, Vector2 b)
        {
            Vector2 pa = p - a, ba = b - a;
            float h = Mathf.Clamp01(Vector2.Dot(pa, ba) / Vector2.Dot(ba, ba));
            return (pa - ba * h).magnitude;
        }

        /// <summary>Distancia con signo a un polígono (negativa dentro).</summary>
        private static float PolygonSdf(float x, float y, Vector2[] pts)
        {
            var p = new Vector2(x, y);
            float d = float.MaxValue;
            bool inside = false;
            for (int i = 0, j = pts.Length - 1; i < pts.Length; j = i++)
            {
                d = Mathf.Min(d, SegmentDist(p, pts[j], pts[i]));
                if ((pts[i].y > y) != (pts[j].y > y) &&
                    x < (pts[j].x - pts[i].x) * (y - pts[i].y) / (pts[j].y - pts[i].y) + pts[i].x)
                    inside = !inside;
            }
            return inside ? -d : d;
        }

        private static Vector2[] StarPoints(float cx, float cy, float outer, float inner)
        {
            var pts = new Vector2[10];
            for (int i = 0; i < 10; i++)
            {
                float a = Mathf.PI / 2f + i * Mathf.PI / 5f;
                float r = i % 2 == 0 ? outer : inner;
                pts[i] = new Vector2(cx + Mathf.Cos(a) * r, cy + Mathf.Sin(a) * r);
            }
            return pts;
        }
    }
}
