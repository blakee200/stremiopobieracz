// Okno Kinomatu i ikona w zasobniku. Cała aplikacja działa w Pythonie (stremio_picker.py) i jest stroną pod 127.0.0.1;
// ten program ją uruchamia i pokazuje we własnym oknie (WebView2, silnik Edge). Zamknięcie okna zostawia ją w tle.
//   Kinomat.exe                 otwiera okno
//   Kinomat.exe --start         razem z Windowsem: sama ikona w zasobniku
//   Kinomat.exe kinomat:ekran   kliknięte powiadomienie: okno na danym ekranie
//   Kinomat.exe --koniec        aplikacja wyłączyła się sama, więc ikona ma zniknąć
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Pipes;
using System.Net.Http;
using System.Net.Sockets;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

static class Stale
{
#if TEST
    public const string Nazwa = "Kinomat Test", Id = "KinomatTest", Protokol = "kinomat-test", Folder = "Kinomat Test";
    public const int Port = 8775, PortTv = 8776;
#else
    public const string Nazwa = "Kinomat", Id = "Kinomat", Protokol = "kinomat", Folder = "stremiopobieracz";
    public const int Port = 8765, PortTv = 8766;
#endif
    public static readonly string Adres = "http://127.0.0.1:" + Port + "/";
    public static readonly string Tu = AppDomain.CurrentDomain.BaseDirectory;
    public static readonly string Dane = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), Folder);
    public static readonly Color Tlo = Color.FromArgb(0x0f, 0x0e, 0x15);
}

static class Program
{
    [DllImport("user32.dll")] static extern bool AllowSetForegroundWindow(int proces);

    static string Rura => Stale.Id + "-" + Process.GetCurrentProcess().SessionId;

    [STAThread]
    static void Main(string[] args)
    {
        var polecenie = args.Length > 0 ? args[0] : "";
        using (new Mutex(true, @"Local\" + Stale.Id + "-okno", out var pierwszy))
        {
            if (!pierwszy) { Przekaz(polecenie); return; }
            if (polecenie == "--koniec") return;
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            var app = new Zasobnik(polecenie);
            new Thread(() => Sluchaj(app)) { IsBackground = true }.Start();
            Application.Run(app);
        }
    }

    static void Przekaz(string polecenie)
    {
        AllowSetForegroundWindow(-1);       // okno otwiera działający już proces, a kliknięcie dostał ten
        try
        {
            using (var r = new NamedPipeClientStream(".", Rura, PipeDirection.Out))
            {
                r.Connect(5000);
                var b = Encoding.UTF8.GetBytes(polecenie);
                r.Write(b, 0, b.Length);
            }
        }
        catch (Exception e) when (e is IOException || e is TimeoutException || e is UnauthorizedAccessException) { }
    }

    static void Sluchaj(Zasobnik app)
    {
        while (true)
            try
            {
                using (var r = new NamedPipeServerStream(Rura, PipeDirection.In, 1))
                {
                    r.WaitForConnection();
                    using (var t = new StreamReader(r, Encoding.UTF8)) app.Polecenie(t.ReadToEnd());
                }
            }
            catch (IOException) { Thread.Sleep(200); }
    }
}

/// <summary>Uruchomiona aplikacja w Pythonie.</summary>
static class Serwer
{
    static readonly HttpClient Http = new HttpClient(new HttpClientHandler { UseProxy = false }) { Timeout = TimeSpan.FromSeconds(15) };

    static Serwer() { Http.DefaultRequestHeaders.Add("X-Picker", "1"); }

    public static void Uruchom()
    {
        var p = new ProcessStartInfo(Path.Combine(Stale.Tu, "python", "pythonw.exe"), "\"" + Path.Combine(Stale.Tu, "stremio_picker.py") + "\"")
        { UseShellExecute = false, WorkingDirectory = Stale.Tu };
        p.EnvironmentVariables["PICKER_OKNO"] = Stale.Protokol;
        p.EnvironmentVariables["PICKER_PORT"] = Stale.Port.ToString();
        p.EnvironmentVariables["PICKER_TV_PORT"] = Stale.PortTv.ToString();
        p.EnvironmentVariables["PICKER_DANE"] = Stale.Dane;
#if TEST
        p.EnvironmentVariables["PICKER_TEST"] = "1";
#endif
        // cudze ustawienia Pythona nie mogą zmieniać tego z instalatora
        p.EnvironmentVariables.Remove("PYTHONHOME");
        p.EnvironmentVariables.Remove("PYTHONPATH");
        Process.Start(p)?.Dispose();
    }

    public static async Task<bool> Dziala()
    {
        using (var t = new TcpClient())
            try { await t.ConnectAsync("127.0.0.1", Stale.Port); return true; }
            catch (SocketException) { return false; }
    }

    /// <summary>"" = wyłącza się, inaczej powód odmowy</summary>
    public static async Task<string> Wylacz()
    {
        try
        {
            using (var o = await Http.PostAsync(Stale.Adres + "api/quit", new StringContent("{}")))
            {
                if (o.IsSuccessStatusCode) return "";
                var m = Regex.Match(await o.Content.ReadAsStringAsync(), "\"error\": \"((?:[^\"\\\\]|\\\\.)*)\"");
                return m.Success ? Regex.Replace(m.Groups[1].Value, @"\\(.)", "$1") : "Aplikacja nie pozwoliła się wyłączyć.";
            }
        }
        catch (HttpRequestException) { return ""; }     // już nie działa
        catch (TaskCanceledException) { return "Aplikacja nie odpowiada. Spróbuj za chwilę."; }
    }
}

class Zasobnik : ApplicationContext
{
    static readonly Regex Ekran = new Regex("^" + Stale.Protokol + ":/*([a-z/-]*)$");      // każda strona w internecie może wywołać taki adres
    readonly NotifyIcon ikona;
    readonly Control watek = new Control();
    readonly System.Windows.Forms.Timer straz = new System.Windows.Forms.Timer { Interval = 5000 };
    DateTime dzialal = DateTime.UtcNow;
    Okno okno;
    bool wylaczam;

    public Zasobnik(string polecenie)
    {
        _ = watek.Handle;       // uchwyt musi powstać w tym wątku, bo przez niego przychodzą polecenia
        var menu = new ContextMenuStrip();
        var otworz = menu.Items.Add("Otwórz " + Stale.Nazwa, null, (s, e) => Pokaz(null));
        otworz.Font = new Font(otworz.Font, FontStyle.Bold);
        menu.Items.Add("Pobieranie", null, (s, e) => Pokaz("pobieranie"));
        menu.Items.Add("Ustawienia", null, (s, e) => Pokaz("ustawienia"));
        menu.Items.Add("Otwórz w przeglądarce", null, (s, e) => Okno.WPrzegladarce(Stale.Adres));
        menu.Items.Add(new ToolStripSeparator());
        menu.Items.Add("Wyłącz", null, async (s, e) => await Wylacz());
        ikona = new NotifyIcon { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath), Text = Stale.Nazwa, ContextMenuStrip = menu, Visible = true };
        ikona.MouseClick += (s, e) => { if (e.Button == MouseButtons.Left) Pokaz(null); };
        straz.Tick += async (s, e) => await Pilnuj();
        watek.BeginInvoke((Action)(async () =>
        {
            if (!await Serwer.Dziala())
                try { Serwer.Uruchom(); }
                catch (Exception e)
                {
                    MessageBox.Show("Nie udało się uruchomić aplikacji. Zainstaluj ją ponownie.\n\n" + e.Message, Stale.Nazwa, MessageBoxButtons.OK, MessageBoxIcon.Error);
                    Zakoncz();
                    return;
                }
            dzialal = DateTime.UtcNow;
            straz.Start();
            if (polecenie != "--start") Wykonaj(polecenie);
        }));
    }

    public void Polecenie(string p) => watek.BeginInvoke((Action)(() => Wykonaj(p)));

    void Wykonaj(string p)
    {
        if (p == "--koniec") { Zakoncz(); return; }
        if (p == "--start") return;
        var m = Ekran.Match(p);
        Pokaz(m.Success && m.Groups[1].Value != "" ? m.Groups[1].Value : null);
    }

    void Pokaz(string ekran)
    {
        if (wylaczam) return;
        if (okno == null || okno.Zamykane)
        {
            okno = new Okno(ekran);
            okno.Schowane += Podpowiedz;
            okno.Show();
        }
        else okno.Przejdz(ekran);
        okno.NaWierzch();
    }

    /// <summary>Raz mówimy, że zamknięte okno nie wyłącza aplikacji.</summary>
    void Podpowiedz()
    {
        var znak = Path.Combine(Stale.Dane, "zasobnik.txt");
        if (wylaczam || File.Exists(znak)) return;
        ikona.ShowBalloonTip(8000, Stale.Nazwa + " działa dalej", "Pobieranie trwa w tle. Kliknij ikonę przy zegarze, żeby otworzyć okno, a prawym przyciskiem, żeby wyłączyć.", ToolTipIcon.Info);
        try { File.WriteAllText(znak, ""); } catch (Exception e) when (e is IOException || e is UnauthorizedAccessException) { }
    }

    async Task Wylacz()
    {
        if (wylaczam) return;
        var powod = await Serwer.Wylacz();
        if (powod != "") { MessageBox.Show(powod, Stale.Nazwa, MessageBoxButtons.OK, MessageBoxIcon.Information); return; }
        wylaczam = true;
        okno?.Zniszcz();
        for (var i = 0; i < 40 && await Serwer.Dziala(); i++) await Task.Delay(500);     // ponowne uruchomienie musi zastać wolny port
        Zakoncz();
    }

    /// <summary>Po aktualizacji aplikacja znika na kilka sekund. Gdy nie wraca przez minutę, ikona nie ma czego pilnować.</summary>
    async Task Pilnuj()
    {
        if (wylaczam) return;
        if (await Serwer.Dziala()) dzialal = DateTime.UtcNow;
        else if (DateTime.UtcNow - dzialal > TimeSpan.FromSeconds(60)) Zakoncz();
    }

    void Zakoncz()
    {
        wylaczam = true;
        straz.Stop();
        okno?.Zniszcz();
        ikona.Visible = false;
        ikona.Dispose();
        ExitThread();
    }
}

class Okno : Form
{
    [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr okno, int co, ref int wartosc, int rozmiar);
    [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr okno);

    static readonly string Uklad = Path.Combine(Stale.Dane, "okno.txt");
    readonly WebView2 strona = new WebView2 { Dock = DockStyle.Fill, DefaultBackgroundColor = Stale.Tlo, Visible = false };
    readonly Label napis = new Label { Dock = DockStyle.Fill, TextAlign = ContentAlignment.MiddleCenter, ForeColor = Color.FromArgb(0xf4, 0xf2, 0xfa), Text = "Uruchamiam…" };
    string ekran;
    bool gotowa, koniec;
    (FormBorderStyle ramka, FormWindowState stan, Rectangle miejsce)? przedPelnym;

    public event Action Schowane;
    public bool Zamykane => koniec || IsDisposed;

    public Okno(string ekran)
    {
        this.ekran = ekran;
        Text = Stale.Nazwa;
        Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        BackColor = Stale.Tlo;
        AutoScaleMode = AutoScaleMode.Dpi;
        napis.Font = new Font("Segoe UI", 13);
        MinimumSize = new Size(480, 360);
        Controls.Add(napis);
        Controls.Add(strona);
        Ustaw();
        Shown += async (s, e) => await Wczytaj();
    }

    protected override void OnHandleCreated(EventArgs e)
    {
        base.OnHandleCreated(e);
        var ciemny = 1;
        DwmSetWindowAttribute(Handle, 20, ref ciemny, 4);       // ciemny pasek tytułu; starsze Windowsy to pomijają
    }

    // ---------- miejsce na ekranie ----------
    void Ustaw()
    {
        var ekranGlowny = Screen.PrimaryScreen.WorkingArea;
        StartPosition = FormStartPosition.Manual;
        var r = new Size(Math.Min(1440, ekranGlowny.Width * 9 / 10), Math.Min(900, ekranGlowny.Height * 9 / 10));
        Bounds = new Rectangle(ekranGlowny.X + (ekranGlowny.Width - r.Width) / 2, ekranGlowny.Y + (ekranGlowny.Height - r.Height) / 2, r.Width, r.Height);
        try
        {
            var x = Array.ConvertAll(File.ReadAllText(Uklad).Split(' '), int.Parse);
            var b = new Rectangle(x[0], x[1], x[2], x[3]);
            // monitor mógł zostać odłączony
            if (Array.Exists(Screen.AllScreens, s => Rectangle.Intersect(s.WorkingArea, b).Width > 200 && Rectangle.Intersect(s.WorkingArea, b).Height > 200)) Bounds = b;
            if (x[4] == 1) WindowState = FormWindowState.Maximized;
        }
        catch (Exception e) when (e is IOException || e is UnauthorizedAccessException || e is FormatException || e is OverflowException || e is IndexOutOfRangeException) { }
    }

    void Zapamietaj()
    {
        var b = przedPelnym?.miejsce ?? (WindowState == FormWindowState.Normal ? Bounds : RestoreBounds);
        var duze = (przedPelnym?.stan ?? WindowState) == FormWindowState.Maximized;
        try
        {
            Directory.CreateDirectory(Stale.Dane);
            File.WriteAllText(Uklad, $"{b.X} {b.Y} {b.Width} {b.Height} {(duze ? 1 : 0)}");
        }
        catch (Exception e) when (e is IOException || e is UnauthorizedAccessException) { }
    }

    public void NaWierzch()
    {
        if (WindowState == FormWindowState.Minimized) WindowState = przedPelnym == null ? FormWindowState.Normal : FormWindowState.Maximized;
        Activate();
        SetForegroundWindow(Handle);
    }

    void PelnyEkran(bool wlacz)
    {
        if (wlacz == (przedPelnym != null)) return;
        if (wlacz)
        {
            przedPelnym = (FormBorderStyle, WindowState, WindowState == FormWindowState.Normal ? Bounds : RestoreBounds);
            var caly = Screen.FromControl(this).Bounds;
            FormBorderStyle = FormBorderStyle.None;
            WindowState = FormWindowState.Normal;
            Bounds = caly;
        }
        else
        {
            var p = przedPelnym.Value;
            przedPelnym = null;
            FormBorderStyle = p.ramka;
            Bounds = p.miejsce;
            WindowState = p.stan;
        }
    }

    // ---------- strona ----------
    async Task Wczytaj()
    {
        try
        {
            // następny odcinek włącza się sam, więc film musi móc ruszyć bez kliknięcia
            var ustawienia = "--autoplay-policy=no-user-gesture-required";
#if TEST
            ustawienia += " " + Environment.GetEnvironmentVariable("KINOMAT_WEBVIEW");      // test_windows.py podłącza się tak do strony
#endif
            var opcje = new CoreWebView2EnvironmentOptions(ustawienia) { Language = "pl" };
            await strona.EnsureCoreWebView2Async(await CoreWebView2Environment.CreateAsync(null, Path.Combine(Stale.Dane, "okno"), opcje));
        }
        catch (Exception e)
        {
            if (koniec || IsDisposed) return;
            // bez WebView2 zostaje przeglądarka, jak dotąd
            if (await Czekaj()) WPrzegladarce(Stale.Adres + (ekran == null ? "" : "#" + ekran));
            Powiedz("Na tym komputerze nie działa składnik WebView2, więc Kinomat otworzył się w przeglądarce.\n\n" + e.Message);
            return;
        }
        if (koniec || IsDisposed) return;
        var w = strona.CoreWebView2;
        w.Settings.AreDevToolsEnabled = false;
        w.Settings.IsStatusBarEnabled = false;
        w.ContainsFullScreenElementChanged += (s, e) => PelnyEkran(w.ContainsFullScreenElement);
        w.DocumentTitleChanged += (s, e) => Text = Tytul(w.DocumentTitle);
        w.NavigationStarting += (s, e) =>
        {
            if (e.Uri == "about:blank" || e.Uri.StartsWith(Stale.Adres, StringComparison.Ordinal)) return;
            e.Cancel = true;
            WPrzegladarce(e.Uri);
        };
        w.NewWindowRequested += (s, e) => { e.Handled = true; WPrzegladarce(e.Uri); };
        w.NavigationCompleted += (s, e) =>
        {
            if (koniec) { Zniszcz(); return; }
            if (!e.IsSuccess) return;
            napis.Visible = false;
            strona.Visible = true;
            strona.Focus();         // skróty odtwarzacza i kontroler działają od razu
        };
        w.ProcessFailed += (s, e) =>
        {
            if (e.ProcessFailedKind == CoreWebView2ProcessFailedKind.RenderProcessExited) w.Reload();
            else if (e.ProcessFailedKind == CoreWebView2ProcessFailedKind.BrowserProcessExited) BeginInvoke((Action)Zniszcz);
        };
        if (!await Czekaj())
        {
            Powiedz("Aplikacja się nie uruchomiła. Wyłącz ją przy zegarze i otwórz jeszcze raz.\nSzczegóły są w pliku " + Path.Combine(Stale.Dane, "dziennik.txt"));
            return;
        }
        if (koniec || IsDisposed) return;
        gotowa = true;
        w.Navigate(Stale.Adres + (ekran == null ? "" : "#" + ekran));
    }

    static string Tytul(string t) => string.IsNullOrEmpty(t) || t == "about:blank" ? Stale.Nazwa : Stale.Nazwa == "Kinomat" ? t : t.Replace("Kinomat", Stale.Nazwa);

    void Powiedz(string tekst)
    {
        if (IsDisposed) return;
        napis.Text = tekst;
        napis.Visible = true;
        strona.Visible = false;
    }

    async Task<bool> Czekaj()
    {
        for (var i = 0; i < 240 && !koniec; i++)
        {
            if (await Serwer.Dziala()) return true;
            await Task.Delay(250);
        }
        return false;
    }

    public void Przejdz(string nowy)
    {
        if (nowy == null) return;
        ekran = nowy;
        if (gotowa) _ = strona.CoreWebView2.ExecuteScriptAsync("location.hash='#" + nowy + "'");      // znaki sprawdził Zasobnik.Ekran
    }

    public static void WPrzegladarce(string adres)
    {
        if (!Uri.TryCreate(adres, UriKind.Absolute, out var u) || u.Scheme != "http" && u.Scheme != "https") return;
        try { Process.Start(new ProcessStartInfo(u.AbsoluteUri) { UseShellExecute = true })?.Dispose(); }
        catch (System.ComponentModel.Win32Exception) { }
    }

    // ---------- zamykanie ----------
    protected override void OnFormClosing(FormClosingEventArgs e)
    {
        base.OnFormClosing(e);
        if (!koniec) Zapamietaj();
        if (koniec || e.CloseReason != CloseReason.UserClosing || !gotowa) { koniec = true; return; }
        // Najpierw pusta strona: odtwarzacz zapisuje wtedy, gdzie skończyło się oglądanie. Potem okno znika i zwalnia pamięć.
        e.Cancel = true;
        koniec = true;
        Hide();
        Schowane?.Invoke();
        strona.CoreWebView2.Navigate("about:blank");
        var zapas = new System.Windows.Forms.Timer { Interval = 5000 };
        zapas.Tick += (s, x) => { zapas.Dispose(); Zniszcz(); };
        zapas.Start();
    }

    public void Zniszcz()
    {
        if (IsDisposed) return;
        koniec = true;
        Close();
        Dispose();
    }
}
