<div align="center">

# App & Game Teardown Research Toolkit

**Análisis competitivo local de apps y juegos móviles para agentes de código AI. Elige tu stack tecnológico (Godot, Unity, Flutter, React Native), analiza el Top 5 en App Store y Google Play cuadro por cuadro desde YouTube, investiga el tema real con fotos de marcas icónicas y anatomía de capas, reúne kits gratuitos CC0 de UI/UX, 3D y SFX, construye un prototipo tras tu aprobación y desarrolla la versión completa cuando confirmes.**

<p>
  <a href="../../README.md">English</a> ·
  <a href="README.tr.md">Türkçe</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <strong>Español</strong> ·
  <a href="README.pt-BR.md">Português</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.ko.md">한국어</a>
</p>

<br>

<p>
  <img src="../../assets/dashboard-preview.png" alt="Vista previa del panel HTML local con matriz de competidores, estudio del tema real, línea de tiempo de fotogramas y kits CC0 gratuitos" width="100%">
</p>
<p><sub>Panel local autónomo en modo oscuro (<code>dashboard.html</code>, sin CDN, CSP estricta, temas oscuro y claro) generado automáticamente tras cada análisis.</sub></p>

</div>

---

## Pensado para desarrolladores solo (Alcance y Non-Goals)

Esta herramienta está diseñada a propósito como un **CLI local-first y servidor MCP stdio para desarrolladores independientes** que quieren investigar antes de escribir código en su propia máquina. **No es** un SaaS multi-tenant ni un backend de scraping concurrente; si un equipo necesita concurrencia compartida, cada desarrollador debe ejecutar su instancia local o pasar a `--official-only`, caché compartida o APIs comerciales con cuota.

## Qué hace

- **Plan de idea, asesor tecnológico y separación mecánica/dominio (`plan-idea`):** Compara 3 stacks (Godot 4, Unity 6, Phaser o Flutter, React Native, Native) para que elijas primero. Separa la búsqueda de competidores por mecánica de la investigación real del tema.
- **Motor de tema real y referencias visuales de marcas (`research-domain`):** Reúne qué es, cómo se hace, capas/anatomía y marcas famosas (Wikipedia + DuckDuckGo) en `DOMAIN_ARASTIRMASI.md`, descarga fotos de referencia y genera `domain_reference_sheet.png` y `domain_palette_card.png`.
- **Buscador de kits gratuitos (`find-kits`):** Reúne paquetes `CC0`, `MIT` y `SIL OFL` de UI/UX, modelos 3D/2D, audio SFX, fuentes y SDKs (Kenney, KayKit, Quaternius, Poly Pizza, Freesound CC0, Godot AdMob, RevenueCat) en `FREE_ASSET_VE_KIT_REHBERI.md`.
- **Descubrimiento Top 5 en ambas tiendas (sin claves API):** Busca en Google Play y Apple App Store por popularidad, IAP, anuncios y reseñas anonimizadas.
- **YouTube, extracción híbrida de fotogramas y paletas HEX (`yt-dlp` + `FFmpeg` + `Pillow`):** Descarga los primeros 4 minutos de gameplay o walkthrough, extrae 24 fotogramas clave, crea storyboards 3x4 y `color_palette_card.png`.
- **Entrega segura (`agent_handoff.json`) y notas interactivas en `dashboard.html`:** Genera un `agent_handoff.json` compacto aislado de texto crudo raspado; el panel local permite fijar notas (`Pin & Notes`) en competidores, fotogramas, referencias o kits, copiar un brief Markdown o exportar `user_notes.json` (`rebuild --notes-file`).
- **Prototype Gate, modo Spike-First y respaldo `LOW_EVIDENCE`:** Soporta `--workflow-mode spike_first --questions` para responder dudas tras un prototipo rápido, activa pruebas de supuestos cuando la evidencia es escasa e incluye una tabla **Throwaway vs. Keep / Refactor** antes de construir la versión completa.
- **Modo oficial y limpieza de medios (`--official-only`, `purge-media`):** Permite restringir las consultas a APIs oficiales y abiertas (Apple iTunes, Wikipedia, Wikimedia Commons, Openverse), respeta `robots.txt` y borra medios de terceros manteniendo intactos tus informes Markdown.

## Instalación rápida

```bash
npx skills add https://github.com/koraybaysoy/app-teardown-research
git clone https://github.com/koraybaysoy/app-teardown-research.git
cd app-teardown-research
bash ./setup.sh   # En Windows: .\setup.ps1
```

## Licencia

[MIT](../../LICENSE)
