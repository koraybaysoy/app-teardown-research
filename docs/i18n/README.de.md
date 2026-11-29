<div align="center">

# App & Game Teardown Research Toolkit

**Lokales Wettbewerbs-Teardown-Toolkit für mobile Apps und Spiele mit AI-Coding-Agents. Wähle deinen Tech-Stack (Godot, Unity, Flutter, React Native), zerlege die Top 5 im App Store und bei Google Play Bild für Bild per YouTube-Gameplay, recherchiere reale Themen inklusive Marken-Referenzfotos und Schicht-Anatomie, sammle kostenlose CC0 UI/UX-, 3D- und SFX-Kits, baue nach Rückfrage einen Prototyp und erstelle nach deinem Feedback die fertige Vollversion.**

<p>
  <a href="../../README.md">English</a> ·
  <a href="README.tr.md">Türkçe</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.pt-BR.md">Português</a> ·
  <a href="README.ja.md">日本語</a> ·
  <strong>Deutsch</strong> ·
  <a href="README.ko.md">한국어</a>
</p>

<br>

<p>
  <img src="../../assets/dashboard-preview.png" alt="Lokale HTML-Dashboard-Vorschau mit Wettbewerbsmatrix, realer Themenstudie, Gameplay-Keyframe-Zeitachse und kostenlosen CC0-Kits" width="100%">
</p>
<p><sub>Eigenständiges lokales Dark-Mode-Dashboard (<code>dashboard.html</code>, ohne CDN, strikte CSP, dunkles und helles Theme), automatisch nach jedem Lauf erzeugt.</sub></p>

</div>

---

## Für Solo-Entwickler gebaut (Scope & Non-Goals)

Dieses Toolkit ist bewusst als **lokales First-Step-CLI und stdio-MCP-Werkzeug für Solo-Entwickler und Indie-Builder** konzipiert, das bei Bedarf auf der eigenen Maschine läuft. Es ist **kein** gehosteter Multi-Tenant-SaaS-Dienst und kein zentraler Scraping-Server für gleichzeitige Nutzer. Für Teams empfehlen sich getrennte lokale Instanzen, `--official-only`-Endpunkte, ein gemeinsamer Cache oder lizenzierte Marktdaten-APIs.

## Funktionsumfang

- **Ideen-Intake, Tech-Berater und Trennung von Mechanik und Thema (`plan-idea`):** Vergleicht 3 Stacks (Godot 4, Unity 6, Phaser oder Flutter, React Native, Native) vor dem Start. Trennt die Mechanik-Konkurrenzanalyse von der realen Themen- und Markenrecherche.
- **Reale Themen- und Marken-Referenz-Engine (`research-domain`):** Sammelt Definitionen, Herstellungsprozesse, Schichten/Anatomie und bekannte Marken (Wikipedia + DuckDuckGo) in `DOMAIN_ARASTIRMASI.md`, lädt passende Referenzfotos herunter und erstellt `domain_reference_sheet.png` sowie `domain_palette_card.png`.
- **Kostenlose UI/UX-, 3D/2D-, Audio- und SDK-Kits (`find-kits`):** Sammelt geprüfte `CC0`-, `MIT`- und `SIL OFL`-Pakete (Kenney, KayKit, Quaternius, Poly Pizza, Freesound CC0, Godot AdMob, RevenueCat) in `FREE_ASSET_VE_KIT_REHBERI.md`.
- **Top-5-Suche in beiden Stores (ohne API-Keys):** Durchsucht Google Play und Apple App Store nach Popularität, IAP-Staffeln, Werbung und anonymisierten Nutzerbewertungen.
- **YouTube-Clip, hybride Frame-Extraktion und HEX-Paletten (`yt-dlp` + `FFmpeg` + `Pillow`):** Lädt die ersten 4 Minuten herunter, extrahiert 24 Keyframes und erstellt 3x4-Storyboards sowie `color_palette_card.png`.
- **Prompt-Injection-isoliertes `agent_handoff.json` & interaktive Notizen (`dashboard.html`):** Erzeugt eine kompakte strukturierte `agent_handoff.json` ohne rohe Store-Texte; im Dashboard lassen sich Konkurrenz, Keyframes, Fotos und Kits anpinnen, als Markdown-Brief kopieren oder als `user_notes.json` (`rebuild --notes-file`) exportieren.
- **Prototyp-Gate, Spike-First & `LOW_EVIDENCE`-Fallback:** Unterstützt `--workflow-mode spike_first --questions` für gezielte Recherche nach einem schnellen Spike, schaltet bei dünner Datenlage auf Annahmen-Tests um und bietet eine **Throwaway vs. Keep / Refactor**-Checkliste vor der Vollversion.
- **Compliance-Modus und Medienbereinigung (`--official-only`, `purge-media`):** Beschränkt Anfragen optional auf offizielle/offen lizenzierte APIs (Apple iTunes, Wikipedia, Wikimedia Commons, Openverse), beachtet `robots.txt` und entfernt heruntergeladene Drittanbieter-Medien bei Erhalt aller Markdown-Berichte.

## Schnellstart

```bash
npx skills add https://github.com/koraybaysoy/app-teardown-research
git clone https://github.com/koraybaysoy/app-teardown-research.git
cd app-teardown-research
bash ./setup.sh   # Windows: .\setup.ps1
```

## Lizenz

[MIT](../../LICENSE)
