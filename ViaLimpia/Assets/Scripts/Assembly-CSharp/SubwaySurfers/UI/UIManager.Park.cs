using System;
using SubwaySurfers.Core;
using UnityEngine;
using UnityEngine.UI;
using ViaLimpia;
using ViaLimpia.Park;

namespace SubwaySurfers.UI
{
    /// <summary>
    /// Interfaz de "Mi Parque Wanka": botón en el menú, barra superior con la hora real,
    /// ficha del árbol seleccionado (crecimiento, regar, quitar) y el Vivero de plantas nativas.
    /// </summary>
    public partial class UIManager
    {
        private static readonly Color Teal = new Color(0.1f, 0.58f, 0.52f);

        private RectTransform _parkPanel, _viveroPanel;
        private Text _parkSubtitle, _parkCoins, _parkTimeBtnText;
        private RectTransform _parkCard;
        private Text _pcName, _pcScientific, _pcStage, _pcTime, _pcFact;
        private Image _pcBar;
        private Button _pcPlant, _pcWater, _pcRemove;
        private Text _pcWaterText;
        private Text _viveroInfo;
        private readonly Button[] _viveroBuy = new Button[PlantSpecies.All.Length];
        private float _parkRefresh;
        private bool _parkSubscribed;

        private static readonly string[] StageNames = { "Semilla", "Brote", "Arbolito", "Árbol joven", "Árbol adulto" };

        public bool IsParkOpen => _parkPanel != null && _parkPanel.gameObject.activeSelf;

        private void BuildPark()
        {
            // Botón en el menú.
            var btn = BigMenuButton("MiParque", _menuPanel, "MI PARQUE WANKA", Teal, Color.white, OpenPark, out _);
            SetAnchor((RectTransform)btn.transform, new Vector2(1f, 0.5f), new Vector2(-60f, -152f), new Vector2(430f, 74f));

            _parkPanel = Stretch("Parque", _canvas.transform);

            // Barra superior.
            var back = CreateButton("Volver", _parkPanel, "◀ MENÚ", Red, ClosePark, 24);
            SetAnchor((RectTransform)back.transform, new Vector2(0f, 1f), new Vector2(20f, -16f), new Vector2(170f, 56f));

            var title = CreateRect("Titulo", _parkPanel, new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -8f), new Vector2(760f, 60f));
            AddLogoOutline(CreateText("Texto", title, "MI PARQUE WANKA", 46, new Color(0.55f, 1f, 0.55f)));
            var sub = CreateRect("Sub", _parkPanel, new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -66f), new Vector2(900f, 30f));
            _parkSubtitle = CreateText("Texto", sub, "", 20, Color.white);

            var coinBox = CreateRect("Monedas", _parkPanel, new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(-20f, -16f), new Vector2(230f, 56f));
            var cb = coinBox.gameObject.AddComponent<Image>();
            cb.sprite = _roundSprite; cb.type = Image.Type.Sliced; cb.color = new Color(0f, 0f, 0f, 0.55f);
            var ci = CreateImage("Icono", coinBox, Green, _bagSprite, false);
            SetAnchor(ci.rectTransform, new Vector2(0f, 0.5f), new Vector2(10f, 0f), new Vector2(40f, 40f));
            ci.rectTransform.pivot = new Vector2(0f, 0.5f);
            _parkCoins = CreateText("Valor", coinBox, "0", 30, Color.white, TextAnchor.MiddleRight);
            _parkCoins.rectTransform.offsetMax = new Vector2(-16f, 0f);

            var timeBtn = CreateButton("Hora", _parkPanel, "HORA REAL", Purple, () =>
            {
                ParkManager.Instance?.CycleTime();
                RefreshParkUI();
            }, 18);
            SetAnchor((RectTransform)timeBtn.transform, new Vector2(1f, 1f), new Vector2(-20f, -82f), new Vector2(230f, 44f));
            _parkTimeBtnText = timeBtn.GetComponentInChildren<Text>();

            // Ayuda.
            var help = CreateRect("Ayuda", _parkPanel, new Vector2(0f, 0f), new Vector2(0f, 0f), new Vector2(0f, 0f), new Vector2(20f, 16f), new Vector2(760f, 30f));
            CreateText("Texto", help, "Arrastra para girar · Rueda para acercar · Clic en una parcela para plantar", 18, Color.white, TextAnchor.MiddleLeft, false);

            // Botón Vivero.
            var vivero = CreateButton("Vivero", _parkPanel, "VIVERO", Green, () => OpenVivero(), 30);
            SetAnchor((RectTransform)vivero.transform, new Vector2(1f, 0f), new Vector2(-20f, 20f), new Vector2(240f, 76f));

            BuildParkCard();
            BuildVivero();
            _parkPanel.gameObject.SetActive(false);
        }

        private void BuildParkCard()
        {
            _parkCard = CreateRect("Ficha", _parkPanel, new Vector2(1f, 0.5f), new Vector2(1f, 0.5f), new Vector2(1f, 0.5f), new Vector2(-20f, 10f), new Vector2(370f, 430f));
            var bg = _parkCard.gameObject.AddComponent<Image>();
            bg.sprite = _roundSprite; bg.type = Image.Type.Sliced; bg.color = PanelBg;
            var ol = _parkCard.gameObject.AddComponent<Outline>();
            ol.effectColor = new Color(0.55f, 1f, 0.55f, 0.9f); ol.effectDistance = new Vector2(3f, -3f);

            RectTransform Row(string n, float y, float h) =>
                CreateRect(n, _parkCard, new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, y), new Vector2(-30f, h));

            _pcName = CreateText("Nombre", Row("N", -14f, 44f), "", 34, new Color(0.6f, 1f, 0.6f));
            _pcScientific = CreateText("Cientifico", Row("C", -56f, 26f), "", 18, new Color(0.8f, 0.85f, 1f), TextAnchor.MiddleCenter, false);
            _pcScientific.fontStyle = FontStyle.Italic;
            _pcStage = CreateText("Etapa", Row("E", -88f, 30f), "", 22, Yellow);

            var bar = Row("Barra", -126f, 22f);
            var barBg = bar.gameObject.AddComponent<Image>();
            barBg.sprite = _roundSprite; barBg.type = Image.Type.Sliced; barBg.color = new Color(1f, 1f, 1f, 0.15f);
            _pcBar = CreateImage("Relleno", bar, Green, _roundSprite);
            _pcBar.type = Image.Type.Filled; _pcBar.fillMethod = Image.FillMethod.Horizontal;
            _pcBar.rectTransform.offsetMin = new Vector2(3f, 3f); _pcBar.rectTransform.offsetMax = new Vector2(-3f, -3f);

            _pcTime = CreateText("Tiempo", Row("T", -156f, 28f), "", 20, Color.white);
            _pcFact = CreateText("Dato", Row("D", -190f, 110f), "", 18, new Color(0.8f, 1f, 0.75f), TextAnchor.UpperCenter, false);

            _pcPlant = CreateButton("Plantar", _parkCard, "PLANTAR AQUÍ", Green, () => OpenVivero(), 24);
            SetAnchor((RectTransform)_pcPlant.transform, new Vector2(0.5f, 0f), new Vector2(0f, 84f), new Vector2(300f, 60f));
            ((RectTransform)_pcPlant.transform).pivot = new Vector2(0.5f, 0f);

            _pcWater = CreateButton("Regar", _parkCard, "REGAR", Blue, WaterSelected, 24);
            SetAnchor((RectTransform)_pcWater.transform, new Vector2(0.5f, 0f), new Vector2(0f, 84f), new Vector2(300f, 60f));
            ((RectTransform)_pcWater.transform).pivot = new Vector2(0.5f, 0f);
            _pcWaterText = _pcWater.GetComponentInChildren<Text>();

            _pcRemove = CreateButton("Quitar", _parkCard, "QUITAR", new Color(0.45f, 0.3f, 0.25f), RemoveSelected, 20);
            SetAnchor((RectTransform)_pcRemove.transform, new Vector2(0.5f, 0f), new Vector2(0f, 20f), new Vector2(200f, 48f));
            ((RectTransform)_pcRemove.transform).pivot = new Vector2(0.5f, 0f);

            _parkCard.gameObject.SetActive(false);
        }

        private void BuildVivero()
        {
            _viveroPanel = CreateWindow("Vivero", "VIVERO DE PLANTAS NATIVAS", new Vector2(1120f, 640f));
            var card = Card(_viveroPanel);
            var info = CreateRect("Info", card, new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -70f), new Vector2(-40f, 30f));
            _viveroInfo = CreateText("Texto", info, "", 20, Yellow);

            for (int i = 0; i < PlantSpecies.All.Length; i++)
            {
                var sp = PlantSpecies.All[i];
                int col = i % 4, row = i / 4;
                var c = CreateRect("Planta_" + sp.Id, card, new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(0f, 1f),
                    new Vector2(24f + col * 270f, -110f - row * 258f), new Vector2(256f, 244f));
                var cbg = c.gameObject.AddComponent<Image>();
                cbg.sprite = _roundSprite; cbg.type = Image.Type.Sliced; cbg.color = new Color(1f, 1f, 1f, 0.07f);

                // Ícono: copa de la especie con un punto de su flor.
                var icon = CreateRect("Icono", c, new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -10f), new Vector2(76f, 76f));
                var leaf = icon.gameObject.AddComponent<Image>();
                leaf.sprite = _circleSprite; leaf.color = sp.Leaves;
                var flower = CreateRect("Flor", icon, new Vector2(0.72f, 0.72f), new Vector2(0.72f, 0.72f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(26f, 26f));
                var fl = flower.gameObject.AddComponent<Image>();
                fl.sprite = _circleSprite; fl.color = sp.Flower;
                var trunk = CreateRect("Tronco", icon, new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0.5f, 1f), new Vector2(0f, 6f), new Vector2(10f, 18f));
                trunk.gameObject.AddComponent<Image>().color = sp.Trunk;

                CreateText("Nombre", CreateRect("N", c, new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -92f), new Vector2(-10f, 32f)), sp.Name, 24, Color.white);
                CreateText("Crece", CreateRect("G", c, new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -124f), new Vector2(-10f, 24f)),
                    "Crece en " + PlantSpecies.FormatHours(sp.GrowHours), 17, new Color(0.75f, 0.9f, 1f), TextAnchor.MiddleCenter, false);
                CreateText("Precio", CreateRect("P", c, new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -150f), new Vector2(-10f, 26f)),
                    sp.Price + " monedas", 20, Yellow);

                int idx = i;
                var buy = CreateButton("Comprar", c, "PLANTAR", Green, () => BuyAndPlant(idx), 20);
                SetAnchor((RectTransform)buy.transform, new Vector2(0.5f, 0f), new Vector2(0f, 12f), new Vector2(200f, 50f));
                ((RectTransform)buy.transform).pivot = new Vector2(0.5f, 0f);
                _viveroBuy[i] = buy;
            }
        }

        // ------------------------------------------------------------------
        private void SubscribePark()
        {
            if (_parkSubscribed || ParkManager.Instance == null) return;
            ParkManager.Instance.OnPlotSelected += OnPlotSelected;
            ParkManager.Instance.OnTreeGrewUp += OnTreeGrewUp;
            _parkSubscribed = true;
        }

        public void OpenPark()
        {
            var park = ParkManager.Instance;
            if (park == null) return;
            SubscribePark();
            CloseAllWindows();
            _mapPanel.gameObject.SetActive(false);
            _menuPanel.gameObject.SetActive(false);
            _parkPanel.gameObject.SetActive(true);
            _parkPanel.SetAsLastSibling();
            park.Enter();
            RefreshParkUI();
            FadeFromBlack(0.5f);
            AudioManager.Instance?.Play(SfxType.Whoosh, 0.5f);
        }

        public void ClosePark()
        {
            if (_viveroPanel != null) _viveroPanel.gameObject.SetActive(false);
            _parkPanel.gameObject.SetActive(false);
            ParkManager.Instance?.Exit();
            var gm = GameManager.Instance;
            bool menu = gm == null || gm.CurrentState == GameState.MainMenu;
            _menuPanel.gameObject.SetActive(menu);
            if (menu) RefreshMenu();
            IsModalOpen = false;
            FadeFromBlack(0.35f);
        }

        private void OpenVivero()
        {
            var park = ParkManager.Instance;
            if (park == null) return;
            if (park.SelectedPlot < 0 || ParkSave.At(park.SelectedPlot) != null)
            {
                int free = park.FirstEmptyPlot();
                if (free < 0) { ShowToast("¡Tu parque está lleno! Ya no hay parcelas libres."); return; }
                park.SelectPlot(free);
            }
            _viveroPanel.gameObject.SetActive(true);
            _viveroPanel.SetAsLastSibling();
            IsModalOpen = true;
            RefreshVivero();
            StartCoroutine(PopIn(Card(_viveroPanel), 0.2f));
        }

        private void CloseVivero()
        {
            if (_viveroPanel != null) _viveroPanel.gameObject.SetActive(false);
            IsModalOpen = false;
        }

        private void BuyAndPlant(int speciesIndex)
        {
            var park = ParkManager.Instance;
            var gm = GameManager.Instance;
            if (park == null || gm == null) return;
            var sp = PlantSpecies.All[speciesIndex];
            int plot = park.SelectedPlot >= 0 && ParkSave.At(park.SelectedPlot) == null ? park.SelectedPlot : park.FirstEmptyPlot();
            if (plot < 0) { ShowToast("No hay parcelas libres."); return; }
            if (!gm.TrySpendCoins(sp.Price))
            {
                ShowToast("Te faltan " + (sp.Price - gm.TotalCoins) + " monedas. ¡Recoge más basura en las vías!");
                return;
            }
            ParkSave.Plant(plot, sp);
            CloseVivero();
            park.RefreshAll(true);
            park.SelectPlot(plot);
            AudioManager.Instance?.Play(SfxType.PowerUp, 0.6f);
            ShowToast("¡Plantaste un " + sp.Name + "! Crecerá en " + PlantSpecies.FormatHours(sp.GrowHours) + ".");
            RefreshParkUI();
        }

        private void WaterSelected()
        {
            var park = ParkManager.Instance;
            if (park == null) return;
            var t = ParkSave.At(park.SelectedPlot);
            if (t == null) return;
            if (ParkSave.Water(t))
            {
                AudioManager.Instance?.Play(SfxType.Trash, 0.7f, 0.8f);
                ShowToast("¡Regaste tu " + t.Species.Name + "! Crece más rápido.");
                park.RefreshAll(true);
            }
            RefreshParkUI();
        }

        private void RemoveSelected()
        {
            var park = ParkManager.Instance;
            if (park == null) return;
            var t = ParkSave.At(park.SelectedPlot);
            if (t == null) return;
            ShowConfirm("¿Quitar tu " + t.Species.Name + " de la parcela?\nNo se devuelven las monedas.", () =>
            {
                ParkSave.Remove(t);
                park.RefreshAll(false);
                RefreshParkUI();
            });
        }

        private void OnPlotSelected(int plot) => RefreshParkUI();

        private void OnTreeGrewUp(PlantedTree t)
        {
            int reward = Mathf.Max(20, t.Species.Price / 2);
            GameManager.Instance?.AddTotalCoins(reward);
            ShowToast("¡Tu " + t.Species.Name + " ya es un árbol adulto! +" + reward + " monedas", 3.5f);
            RefreshParkUI();
        }

        // ------------------------------------------------------------------
        private void UpdatePark()
        {
            if (!IsParkOpen) return;
            _parkRefresh -= Time.unscaledDeltaTime;
            if (_parkRefresh <= 0f)
            {
                _parkRefresh = 0.5f;
                RefreshParkUI();
            }
        }

        private void RefreshParkUI()
        {
            var park = ParkManager.Instance;
            var gm = GameManager.Instance;
            if (park == null || _parkPanel == null) return;

            string when = park.ForcedTime ? "Vista: " + LevelThemes.TimeLabel(park.ShownTime)
                                          : "Hora real " + DateTime.Now.ToString("HH:mm") + " · " + LevelThemes.TimeLabel(park.ShownTime);
            _parkSubtitle.text = when + "   ·   Árboles adultos: " + ParkSave.AdultCount + " / " + ParkSave.PlotCount +
                                 "   ·   Plantados: " + ParkSave.Trees.Count;
            _parkTimeBtnText.text = park.ForcedTime ? "VER: " + LevelThemes.TimeLabel(park.ShownTime).ToUpperInvariant() : "VER: HORA REAL";
            if (gm != null) _parkCoins.text = gm.TotalCoins.ToString("N0");

            int plot = park.SelectedPlot;
            _parkCard.gameObject.SetActive(plot >= 0);
            if (plot >= 0)
            {
                var t = ParkSave.At(plot);
                bool empty = t == null || t.Species == null;
                _pcPlant.gameObject.SetActive(empty);
                _pcWater.gameObject.SetActive(!empty);
                _pcRemove.gameObject.SetActive(!empty);
                if (empty)
                {
                    _pcName.text = "Parcela " + (plot + 1);
                    _pcScientific.text = "Libre";
                    _pcStage.text = "Lista para plantar";
                    _pcBar.fillAmount = 0f;
                    _pcTime.text = "";
                    _pcFact.text = "Elige un árbol nativo del Perú en el Vivero. Crecerá con el tiempo real, ¡aunque no estés jugando!";
                }
                else
                {
                    var sp = t.Species;
                    _pcName.text = sp.Name;
                    _pcScientific.text = sp.Scientific;
                    _pcStage.text = StageNames[t.Stage];
                    _pcBar.fillAmount = t.Progress;
                    _pcBar.color = t.Stage >= 4 ? Gold : Green;
                    _pcTime.text = t.Stage >= 4 ? "¡Completamente crecido!" : "Adulto en " + FormatSeconds(t.SecondsLeft);
                    _pcFact.text = sp.Fact;
                    _pcWater.interactable = t.CanWater;
                    _pcWaterText.text = t.Stage >= 4 ? "YA CRECIÓ" : t.CanWater ? "REGAR" : "REGAR EN " + FormatSeconds(t.WaterCooldownLeft);
                }
            }
            if (_viveroPanel != null && _viveroPanel.gameObject.activeSelf) RefreshVivero();
        }

        private void RefreshVivero()
        {
            var gm = GameManager.Instance;
            var park = ParkManager.Instance;
            int coins = gm != null ? gm.TotalCoins : 0;
            int plot = park != null ? park.SelectedPlot : -1;
            _viveroInfo.text = "Tienes " + coins.ToString("N0") + " monedas   ·   Se plantará en la parcela " + (plot + 1) +
                               "   ·   Los árboles crecen con el tiempo real";
            for (int i = 0; i < _viveroBuy.Length; i++)
                if (_viveroBuy[i] != null) _viveroBuy[i].interactable = coins >= PlantSpecies.All[i].Price;
        }

        private static string FormatSeconds(float s)
        {
            int total = Mathf.CeilToInt(s);
            int h = total / 3600, m = (total % 3600) / 60, sec = total % 60;
            if (h > 0) return h + " h " + m + " min";
            if (m > 0) return m + " min";
            return sec + " s";
        }

        /// <summary>Teclas dentro del parque. Devuelve true si el parque está abierto (para no usar las del menú).</summary>
        private bool HandleParkKeys()
        {
            if (!IsParkOpen) return false;
            if (Input.GetKeyDown(KeyCode.Escape))
            {
                if (_confirmPanel != null && _confirmPanel.gameObject.activeSelf) { _confirmPanel.gameObject.SetActive(false); IsModalOpen = false; }
                else if (_viveroPanel != null && _viveroPanel.gameObject.activeSelf) CloseVivero();
                else ClosePark();
            }
            else if (Input.GetKeyDown(KeyCode.V)) OpenVivero();
            return true;
        }
    }
}
