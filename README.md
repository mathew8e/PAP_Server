# PAP Server (Static Web Hoster)

Krátký nástroj pro hostování statických souborů lokálně přes jednoduché GUI (Tkinter). Umožňuje vybrat složku s webem, zvolit port, spustit/stopnout server a otevřít stránku v prohlížeči.

---

## ✅ Požadavky

-   Python 3.8+ (testováno na Windows)
-   Žádné další závislosti (používá standardní knihovny)

---

## ▶️ Spuštění

1. Spusťte aplikaci:

    ```bash
    python pap_server.py
    ```

2. Použití v GUI:

-   Klikněte **Vybrat složku s webem** a vyberte kořenovou složku vašeho webu.
-   (Volitelně) změňte **Port** (výchozí je 8000).
-   Klikněte **Start serveru** pro spuštění.
-   Otevřít web: **Otevřít v prohlížeči**.
-   Ukončit server: **Stop serveru** nebo zavřít okno (aplikace ukončí server bezpečně).

---

## 🛠️ Balení (PyInstaller)

Pro vytvoření samostatného spustitelného souboru (Windows) doporučuji použít PyInstaller:

```bash
pyinstaller --onefile --windowed --icon=icon.ico --add-data "icon.ico;." pap_server.py
```

Poznámka: u `--add-data` je na Windows oddělovač `;`, na macOS/Linux použijte `:`.

---

## 🎨 Ikona

-   Aplikace načte `icon.ico`, pokud je ve stejné složce jako `pap_server.py`. To funguje i po zabalení s PyInstaller (`--icon` a `--add-data`).
-   Alternativně lze nahradit `ICON_PNG` base64 řetězec v souboru pro vloženou ikonu.
-   Pokud potřebujete převést PNG do ICO, použijte nástroje jako ImageMagick nebo online konvertory.

---

## ❗ Řešení problémů

-   Pokud se server nespustí: zkontrolujte, zda port není obsazen (`netstat -ano` / `Get-NetTCPConnection`) a zda máte oprávnění.
-   Pokud aplikace zamrzne při zastavování: aktualizujte na poslední verzi ze zdroje (tato verze už provádí bezpečné, neblokující zastavení serveru).
-   Firewall: povolte příchozí spojení na vámi zvoleném portu, pokud chcete přístup z jiných zařízení.

---

## 💬 Příspěvky

Pokud chcete další funkce (např. logy, náhled souborů, HTTPS), klidně mi napište issue nebo PR.

---

© 2026 — Volné použití, bez záruky
