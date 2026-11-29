"""Evidence-backed Markdown & JSON report generators for per-app teardowns, domain research, free kits, and buildable blueprints."""

from __future__ import annotations

import csv
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from .analyzer import compute_evidence_confidence
from .idea_planner import get_tech_profile
from .models import CompetitorRecord, TeardownRun
from .utils import format_bytes, safe_join, sanitize_untrusted_text

_ALLOWED_NOTE_DECISIONS = {"adopt", "avoid", "question", "idea", "note"}
_ALLOWED_NOTE_TARGETS = {"competitor", "keyframe", "domain_ref", "free_kit", "general"}


def _safe_rel_artifact_path(path_str: str) -> str:
    """Allow only clean relative paths without traversal or URI schemes."""
    raw = (path_str or "").strip().replace("\\", "/")
    if not raw or ".." in raw or raw.startswith("/") or ":" in raw:
        return ""
    return raw


def sanitize_user_notes_payload(raw_payload: Any) -> dict[str, Any]:
    """Validate and normalize exported dashboard user_notes.json with strict length and key limits."""
    if not isinstance(raw_payload, dict):
        raise ValueError("user_notes.json must be a JSON object.")

    general_note = sanitize_untrusted_text(str(raw_payload.get("general_note") or ""), max_len=2000).strip()
    raw_items = raw_payload.get("notes")
    if not isinstance(raw_items, list):
        raw_items = []

    cleaned_notes: list[dict[str, str]] = []
    for idx, item in enumerate(raw_items[:200], start=1):
        if not isinstance(item, dict):
            continue
        note_text = sanitize_untrusted_text(str(item.get("note") or ""), max_len=1000).strip()
        label = sanitize_untrusted_text(str(item.get("label") or ""), max_len=160).strip()
        evidence_id = sanitize_untrusted_text(str(item.get("evidence_id") or ""), max_len=48).strip()
        if not note_text and not label and not evidence_id:
            continue
        raw_dec = str(item.get("decision") or "note").strip().lower()
        decision = raw_dec if raw_dec in _ALLOWED_NOTE_DECISIONS else "note"
        raw_tgt = str(item.get("target_type") or "general").strip().lower()
        target_type = raw_tgt if raw_tgt in _ALLOWED_NOTE_TARGETS else "general"
        note_id = sanitize_untrusted_text(str(item.get("id") or f"note-{idx:02d}"), max_len=64).strip() or f"note-{idx:02d}"
        updated_at = sanitize_untrusted_text(str(item.get("updated_at") or ""), max_len=48).strip()
        cleaned_notes.append({
            "id": note_id,
            "evidence_id": evidence_id,
            "target_type": target_type,
            "label": label,
            "decision": decision,
            "note": note_text,
            "updated_at": updated_at,
        })

    return {
        "schema_version": "1.4.0",
        "general_note": general_note,
        "notes": cleaned_notes,
    }


def save_sanitized_user_notes(raw_payload: Any, run_dir: Path) -> Path:
    """Validate and save user_notes.json safely inside run_dir."""
    normalized = sanitize_user_notes_payload(raw_payload)
    out_path = safe_join(run_dir, "user_notes.json")
    out_path.write_text(json.dumps(normalized, ensure_ascii=False, indent=2), encoding="utf-8")
    return out_path


def load_user_notes(run_dir: Path) -> dict[str, Any]:
    """Load and validate campaign user_notes.json if present; return empty structure otherwise."""
    notes_path = safe_join(run_dir, "user_notes.json")
    if not notes_path.exists() or not notes_path.is_file():
        return {"schema_version": "1.4.0", "general_note": "", "notes": []}
    try:
        if notes_path.stat().st_size > 262_144:
            return {"schema_version": "1.4.0", "general_note": "", "notes": []}
        raw = json.loads(notes_path.read_text(encoding="utf-8"))
        return sanitize_user_notes_payload(raw)
    except Exception:  # noqa: BLE001
        return {"schema_version": "1.4.0", "general_note": "", "notes": []}


def _resolve_evidence_confidence(run: TeardownRun) -> dict[str, Any]:
    """Return cross_analysis.evidence_confidence, computing a fallback if callers built TeardownRun manually."""
    ca = run.cross_analysis or {}
    existing = ca.get("evidence_confidence")
    if isinstance(existing, dict) and "level" in existing:
        return existing
    total_frames = sum(len(v.frames) for c in run.competitors for v in c.youtube_videos)
    avg_ev = (
        round(sum(c.signals.evidence_score for c in run.competitors) / len(run.competitors), 1)
        if run.competitors
        else 0.0
    )
    return compute_evidence_confidence(
        competitors=run.competitors,
        avg_evidence_score=avg_ev,
        total_gameplay_frames=total_frames,
        domain_evidence_count=len(run.domain_evidence),
        domain_reference_count=len(run.domain_references),
        official_only=run.official_only,
    )


def build_agent_handoff(
    run: TeardownRun,
    run_dir: Path,
    user_notes: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build compact, prompt-injection-isolated agent_handoff.json excluding raw scraped descriptions, reviews, and web snippets."""
    ca = run.cross_analysis or {}
    brief = run.idea_brief
    confidence = _resolve_evidence_confidence(run)
    notes_obj = user_notes if isinstance(user_notes, dict) else load_user_notes(run_dir)
    tech_prof = get_tech_profile(brief.selected_tech) if brief and brief.selected_tech else None

    comp_entries: list[dict[str, Any]] = []
    for c in run.competitors:
        sig = c.signals
        storyboards: list[str] = []
        keyframe_ids: list[str] = []
        for v_idx, vid in enumerate(c.youtube_videos, start=1):
            for sb in vid.storyboard_paths:
                rel = _safe_rel_artifact_path(f"apps/{c.folder_name}/{sb}")
                if rel:
                    storyboards.append(rel)
            for kf in vid.frames:
                keyframe_ids.append(f"EV-FRAME-{v_idx:02d}-{kf.index:02d}")
        comp_entries.append({
            "folder_name": c.folder_name,
            "store": c.store,
            "app_id": c.app_id,
            "title": sanitize_untrusted_text(c.title, max_len=120),
            "product_mode": c.product_mode,
            "rating": c.rating,
            "ratings_count": c.ratings_count,
            "installs": c.installs,
            "monetization_model": sig.monetization_model,
            "evidence_score": sig.evidence_score,
            "has_subscription": sig.has_subscription,
            "has_remove_ads": sig.has_remove_ads,
            "has_battle_pass": sig.has_battle_pass,
            "detected_ad_formats": list(sig.detected_ad_formats),
            "retention_hooks": list(sig.retention_hooks),
            "friction_theme_keys": list(sig.ux_friction_themes.keys()),
            "praise_theme_keys": list(sig.praise_themes.keys()),
            "ad_complaint_ratio_pct": sig.ad_complaint_ratio_pct,
            "paywall_complaint_ratio_pct": sig.paywall_complaint_ratio_pct,
            "palette_hexes": [s.hex for s in c.combined_palette[:6]],
            "visual_files": {
                "palette_card": _safe_rel_artifact_path(f"apps/{c.folder_name}/{c.palette_card_path}") if c.palette_card_path else "",
                "screenshots_sheet": _safe_rel_artifact_path(f"apps/{c.folder_name}/{c.screenshots_sheet_path}") if c.screenshots_sheet_path else "",
                "storyboards": storyboards,
            },
            "evidence_ids": {
                "store": "EV-STORE-01",
                "keyframes": keyframe_ids,
                "web_sources": [w.evidence_id for w in c.web_evidence if w.evidence_id],
            },
            "report_files": {
                "teardown_report": _safe_rel_artifact_path(f"apps/{c.folder_name}/teardown_report.md"),
                "evidence_json": _safe_rel_artifact_path(f"apps/{c.folder_name}/evidence.json"),
            },
        })

    verified_counts = {
        "competitors": len(run.competitors),
        "gameplay_keyframes": confidence.get("total_gameplay_frames", 0),
        "domain_sources": len(run.domain_evidence),
        "domain_reference_images": len([r for r in run.domain_references if r.downloaded]),
        "free_asset_kits": len(run.free_asset_kits),
        "user_steering_notes": len(notes_obj.get("notes") or []),
    }

    return {
        "schema_version": "1.4.0",
        "security_boundary": "structured_artifacts_only_no_raw_scraped_text",
        "run_id": run.run_id,
        "campaign_name": run.campaign_name,
        "product_mode": str(ca.get("dominant_mode") or run.product_mode),
        "workflow_mode": run.workflow_mode,
        "official_only": run.official_only,
        "country": run.country,
        "lang": run.lang,
        "created_at": run.created_at,
        "tech_decision": {
            "selected_tech": brief.selected_tech if brief else "",
            "tech_name": tech_prof.name if tech_prof else "",
            "complexity": tech_prof.complexity if tech_prof else "",
            "license_cost": tech_prof.license_cost if tech_prof else "",
            "asset_formats": list(tech_prof.asset_formats) if tech_prof else [],
            "architecture_notes": list(tech_prof.architecture_notes) if tech_prof else [],
        },
        "idea_scope": {
            "core_subject": brief.core_subject if brief else "",
            "theme_label": brief.theme_label if brief else "",
            "mechanic_query": brief.mechanic_query if brief else run.query,
            "famous_brands": list(brief.famous_brands) if brief else [],
        },
        "spike_questions": list(run.spike_questions),
        "evidence_confidence": confidence,
        "verified_vs_assumptions": {
            "verified_artifact_counts": verified_counts,
            "missing_signals": list(confidence.get("reasons") or []),
            "recommended_prototype_mode": confidence.get("recommended_prototype_mode", "vertical_slice"),
            "assumption_guardrail": (
                "LOW_EVIDENCE active: mark missing mechanics, HUD layouts, and monetization timings explicitly as assumptions and scope Prototype Gate to a narrow 1-2 assumption test slice."
                if confidence.get("is_low_evidence")
                else "Anchor blueprint claims to verified Evidence IDs and flag any unverified choice explicitly as an assumption."
            ),
        },
        "color_tokens": {
            "competitor_hexes": list(ca.get("sample_dominant_hexes") or [])[:10],
            "real_world_subject_hexes": [s.hex for s in run.domain_palette[:8]],
            "color_temperature_mix": dict(ca.get("color_temperature_mix") or {}),
        },
        "domain_visuals": {
            "reference_sheet": _safe_rel_artifact_path(run.domain_reference_sheet_path),
            "palette_card": _safe_rel_artifact_path(run.domain_palette_card_path),
            "references": [
                {
                    "evidence_id": r.evidence_id,
                    "category": r.category,
                    "subject_label": sanitize_untrusted_text(r.subject_label, max_len=120),
                    "local_path": _safe_rel_artifact_path(r.local_path),
                    "dominant_colors": list(r.dominant_colors[:3]),
                }
                for r in run.domain_references
                if r.downloaded and r.local_path
            ],
            "domain_evidence_ids": [d.evidence_id for d in run.domain_evidence if d.evidence_id],
        },
        "free_kits": [
            {
                "evidence_id": k.evidence_id,
                "category": k.category,
                "name": k.name,
                "source": k.source,
                "license": k.license,
                "formats": list(k.formats),
                "url": k.url,
            }
            for k in run.free_asset_kits
        ],
        "competitors": comp_entries,
        "user_steering_notes": notes_obj,
        "deliverable_files": {
            "general_report": "GENEL_TEARDOWN_RAPORU.md",
            "domain_report": "DOMAIN_ARASTIRMASI.md",
            "free_kits_report": "FREE_ASSET_VE_KIT_REHBERI.md",
            "design_blueprint": "TASARIM_BLUEPRINT.md",
            "prototype_plan": "PROTOTIP_VE_TAM_SURUM_PLANI.md",
            "dashboard_html": "dashboard.html",
            "agent_handoff": "agent_handoff.json",
        },
    }


def build_evidence_ledger(record: CompetitorRecord) -> dict[str, Any]:
    """Create a complete machine-readable Evidence Ledger mapping every claimable artifact to an ID."""
    entries: list[dict[str, Any]] = [
        {
            "evidence_id": "EV-STORE-01",
            "type": "store_listing",
            "store": record.store,
            "url": record.store_url,
            "local_path": "store_metadata.md",
            "summary": f"{record.title} ({record.rating}★, {record.ratings_count} ratings, installs={record.installs or 'N/A'})",
        }
    ]
    if record.screenshots_sheet_path:
        entries.append({
            "evidence_id": "EV-SHOTS-01",
            "type": "store_screenshots_sheet",
            "local_path": record.screenshots_sheet_path,
            "count": len(record.screenshots),
        })
    if record.palette_card_path:
        entries.append({
            "evidence_id": "EV-PALETTE-01",
            "type": "color_palette_card",
            "local_path": record.palette_card_path,
            "hex_swatches": [s.hex for s in record.combined_palette],
        })
    for v_idx, vid in enumerate(record.youtube_videos, start=1):
        entries.append({
            "evidence_id": f"EV-VID-{v_idx:02d}",
            "type": "youtube_gameplay_video",
            "title": vid.title,
            "channel": vid.channel,
            "url": vid.url,
            "local_path": vid.local_path,
            "clip_duration_sec": vid.clip_duration_sec,
            "storyboards": vid.storyboard_paths,
            "frame_count": len(vid.frames),
        })
        for kf in vid.frames:
            entries.append({
                "evidence_id": f"EV-FRAME-{v_idx:02d}-{kf.index:02d}",
                "type": "video_keyframe",
                "timestamp": kf.timestamp_label,
                "source": kf.source,
                "phase": kf.phase_hint,
                "local_path": kf.local_path,
                "dominant_colors": kf.dominant_colors,
            })
    for w in record.web_evidence:
        entries.append({
            "evidence_id": w.evidence_id,
            "type": "web_source",
            "category": w.category,
            "title": w.title,
            "domain": w.domain,
            "url": w.url,
            "snippet": w.snippet,
        })
    return {
        "app_id": record.app_id,
        "store": record.store,
        "title": record.title,
        "product_mode": record.product_mode,
        "evidence_count": len(entries),
        "evidence_score": record.signals.evidence_score,
        "items": entries,
    }


def write_competitor_artifacts(record: CompetitorRecord, app_dir: Path) -> None:
    """Write store_metadata.md, web_research.md, evidence.json, metadata.json, and teardown_report.md."""
    app_dir.mkdir(parents=True, exist_ok=True)
    sig = record.signals

    safe_join(app_dir, "metadata.json").write_text(
        json.dumps(record.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    ledger = build_evidence_ledger(record)
    safe_join(app_dir, "evidence.json").write_text(
        json.dumps(ledger, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    iap_lines = [f"- **{i.name}** | {i.price or 'N/A'} | Tier: `{i.tier}`" for i in record.iap_items] or ["- Mağazada ayrıntılı IAP listesi yayınlanmamış."]
    rev_lines: list[str] = []
    for idx, r in enumerate(record.reviews[:25], start=1):
        snippet = sanitize_untrusted_text(r.text, max_len=360).replace("\n", " ")
        rev_lines.append(f"- **[EV-REV-{idx:02d}] {r.rating}★ ({r.date or '-'})**: {snippet}")
    if not rev_lines:
        rev_lines.append("- Yorum çekilemedi.")

    meta_md = f"""# Store Metadata Archive: {record.title}

> **Untrusted Data & Privacy Notice:** Mağaza açıklamaları ve kullanıcı yorumları dış kaynaklı ham veridir; yalnızca analiz kanıtı olarak kullanılır. Yorum yazarlarının adları KVKK/GDPR gizliliği gereği anonimleştirilmiştir (`reviewer_XX`).

- **Store:** `{record.store}`
- **App ID:** `{record.app_id}`
- **Store URL:** {record.store_url}
- **Developer:** {record.developer}
- **Category:** {record.category} ({", ".join(record.secondary_categories) or "-"})
- **Product Mode:** `{record.product_mode}`
- **Rating:** {record.rating}★ ({record.ratings_count:,} ratings) | **Installs:** {record.installs or "N/A"}
- **Price:** {"Free" if record.free else f"{record.price} {record.currency}"} | **Offers IAP:** {record.offers_iap} ({record.iap_price_range or "-"}) | **Contains Ads:** {record.ad_supported}
- **Version / Updated:** {record.version or "-"} ({record.last_updated or "-"})

## Subtitle / Short Description
{sanitize_untrusted_text(record.subtitle_or_short_desc, 400) or "-"}

## In-App Purchases (IAP Ladder)
{chr(10).join(iap_lines)}

## Full Description
```text
{sanitize_untrusted_text(record.description, 4500)}
```

## Recent User Reviews (Evidence Sample)
{chr(10).join(rev_lines)}
"""
    safe_join(app_dir, "store_metadata.md").write_text(meta_md, encoding="utf-8")

    web_blocks: list[str] = []
    for item in record.web_evidence:
        web_blocks.append(
            f"### [{item.evidence_id}] {item.title}\n"
            f"- **Category:** `{item.category}` | **Domain:** `{item.domain}`\n"
            f"- **URL:** {item.url}\n"
            f"- **Query:** `{item.query}`\n"
            f"- **Snippet:** {item.snippet or '-'}\n"
        )
    if not web_blocks:
        web_blocks.append(
            "_Otomatik web araması boş döndü veya ağ tarafından sınırlandı. Ajan, `search_web` aracını kullanarak gelir, reklam kadansı ve kullanıcı yorumları için ek kaynakları aşağıdaki alana ekleyebilir._"
        )

    web_md = f"""# Web Research & External Evidence: {record.title}

Bu dosya `{record.title}` için toplanan harici internet kanıtlarını (gelir tahminleri, monetizasyon analizleri, oyun/UX teardown yazıları) saklar.

## Collected Web Evidence ({len(record.web_evidence)} sources)

{chr(10).join(web_blocks)}

<!-- AGENT_WEB_ENRICHMENT_START -->
## Agent Deep Web Verification Notes
_Ajan, canlı `search_web` aramalarıyla elde ettiği ek gelir, reklam ağı, kullanıcı edinimi (UA) veya teardown verilerini kaynak URL'leriyle buraya ekler._
<!-- AGENT_WEB_ENRICHMENT_END -->
"""
    safe_join(app_dir, "web_research.md").write_text(web_md, encoding="utf-8")

    palette_rows = [
        f"| `{s.hex}` | `rgb{s.rgb}` | {s.ratio_pct:.1f}% | {s.luminance:.2f} | {s.temperature} |"
        for s in record.combined_palette
    ] or ["| - | - | - | - | - |"]

    vid_sections: list[str] = []
    frame_rows: list[str] = []
    for v_idx, v in enumerate(record.youtube_videos, start=1):
        sb_links = ", ".join(f"`{p}`" for p in v.storyboard_paths) or "-"
        vid_sections.append(
            f"- **[EV-VID-{v_idx:02d}] {v.title or 'Video'}** ({v.channel or '-'}, {v.view_count:,} izlenme, klip: {v.clip_duration_sec:.1f}s / toplam: {v.duration_sec:.0f}s)\n"
            f"  - YouTube: {v.url}\n"
            f"  - Lokal Video: `{v.local_path or '-'}` ({format_bytes(v.file_size_bytes)})\n"
            f"  - Storyboard'lar: {sb_links}\n"
            f"  - Çıkarılan Kare Sayısı: **{len(v.frames)}**"
        )
        for kf in v.frames:
            frame_rows.append(
                f"| `EV-FRAME-{v_idx:02d}-{kf.index:02d}` | `{kf.timestamp_label}` | `{kf.phase_hint}` | `{kf.source}` | `{', '.join(kf.dominant_colors[:3])}` | `{kf.local_path}` |"
            )

    if not vid_sections:
        vid_sections.append("- YouTube gameplay/walkthrough videosu indirilemedi.")
    if not frame_rows:
        frame_rows.append("| - | - | - | - | - | - |")

    friction_md = ", ".join(f"`{k}` ({v})" for k, v in sig.ux_friction_themes.items()) or "Belirgin tekrarlayan şikayet tespit edilmedi"
    praise_md = ", ".join(f"`{k}` ({v})" for k, v in sig.praise_themes.items()) or "Belirgin övgü kalıbı tespit edilmedi"
    ret_md = ", ".join(f"`{h}`" for h in sig.retention_hooks) or "Otomatik sinyal yok (karelerden kontrol et)"
    ads_md = ", ".join(f"`{a}`" for a in sig.detected_ad_formats) or "Otomatik reklam formatı tespit edilmedi"

    mode_label = "Mobil Oyun Teardown (Game Mode)" if record.product_mode == "game" else "Mobil Uygulama Teardown (App Mode)"

    teardown_md = f"""# Ürün & Rakip Teardown Raporu: {record.title}

- **Analiz Modu:** {mode_label}
- **Mağaza:** `{record.store}` | **ID:** `{record.app_id}` | **Geliştirici:** {record.developer}
- **Puan & Popülerlik:** {record.rating}★ ({record.ratings_count:,} oy) | İndirme: {record.installs or "N/A"} | Popülerlik Skoru: `{sig.popularity_score}`
- **Kanıt Tamlık Skoru:** **{sig.evidence_score}/100** (`evidence.json`)
- **Otomatik Tespit Edilen Gelir Modeli:** `{sig.monetization_model}`
- **IAP Fiyat Aralığı:** {record.iap_price_range or "-"} | **Abonelik:** `{sig.has_subscription}` | **Reklamsız Paket:** `{sig.has_remove_ads}` | **Battle/Season Pass:** `{sig.has_battle_pass}`

## 1. İndirilen Kanıt & Medya Envanteri
- **Mağaza Arşivi:** `store_metadata.md` (`EV-STORE-01`)
- **Mağaza Ekran Görüntüsü Sheet:** `{record.screenshots_sheet_path or "-"}` (`EV-SHOTS-01`)
- **Renk Paleti Kartı:** `{record.palette_card_path or "-"}` (`EV-PALETTE-01`)
- **Web Araştırma Kanıtları:** `web_research.md` ({len(record.web_evidence)} kaynak)
{chr(10).join(vid_sections)}

## 2. Otomatik Sinyal Özeti (Mağaza + Yorum + Medya)
- **Tespit Edilen Reklam Formatları:** {ads_md}
- **Reklam Şikayeti Oranı (Yorumlar):** %{sig.ad_complaint_ratio_pct} | **Paywall/Fiyat Şikayeti Oranı:** %{sig.paywall_complaint_ratio_pct}
- **Tespit Edilen Retention Mekanikleri:** {ret_md}
- **Yorumlardaki Sürtünme (Friction) Temaları:** {friction_md}
- **Yorumlardaki Güçlü Yönler (Praise):** {praise_md}

## 3. Çıkarılan Renk Paleti (HEX Kanıt Tablosu)
| HEX | RGB | Baskınlık | Parlaklık (0-1) | Sıcaklık |
| :--- | :--- | ---: | ---: | :--- |
{chr(10).join(palette_rows)}

## 4. Kare Kare Video Zaman Çizelgesi (Kanıt İndeksi)
| Evidence ID | Zaman | Faz Tahmini | Kaynak | Baskın Renkler | Dosya Yolu |
| :--- | :--- | :--- | :--- | :--- | :--- |
{chr(10).join(frame_rows)}

<!-- AGENT_TEARDOWN_ANALYSIS_START -->
## 5. Derin Multimodal Ürün & Kare Kare Analiz (Ajan İncelemesi Bekliyor)

> **Ajan Talimatı:** Yukarıdaki storyboard'ları, kritik kareleri (`gameplay_frames/`), `store_screenshots_sheet.png`, `color_palette_card.png` ve `web_research.md` dosyalarını bizzat inceleyerek aşağıdaki 7 başlığı kanıt ID'leriyle (`[EV-FRAME-01-03]`, `[EV-WEB-01]`, `[EV-REV-02]`) doldur.

### 5.1 UI/UX Dizilimi & Bilgi Mimarisi
- *(Ekran yönü, HUD / tab bar yerleşimi, başparmak erişim bölgesi, safe-area kullanımı, menü hiyerarşisi ve görsel yoğunluk.)*

### 5.2 Oynanış Mekaniği / Core Loop & Game Feel (veya Temel Kullanıcı Akışı)
- *(İlk 10 saniye aksiyonu, temel döngü, kontrol şeması, mikro geri bildirim / juice, zorluk veya değer eğrisi.)*

### 5.3 Renk Paleti, Tipografi & Sanat Yönü
- *(Arka plan vs odak nesnesi kontrastı, etkileşimli CTA renkleri, renk sıcaklığı ve görsel okunabilirlik.)*

### 5.4 Göze Çarpan Kısımlar (Visual Hooks & Wow Moments)
- *(Kullanıcıyı ilk 30 saniyede yakalayan özgün tasarım/mekanik kararları ve dönüşüm tetikleyicileri.)*

### 5.5 Satın Alım (IAP / Paywall) & Reklam Dizilimi
- *(İlk reklam/paywall ne zaman çıkıyor? Interstitial, rewarded, banner veya abonelik ekranlarının akıştaki yeri ve fiyat çıpalama taktikleri.)*

### 5.6 Kullanıcıyı Elde Tutma Stratejisi (Retention & Habit Loops)
- *(FTUE/onboarding, D1/D7/D30 geri dönüş kancaları, günlük ödül/görev/meta-progression veya alışkanlık döngüleri.)*

### 5.7 Gelir Stratejisi & Net Çıkarımlar
- *(Gelir motorunun özeti, kopyalanacak 3 en iyi pratik ve bu rakibin açık bıraktığı 3 tasarım fırsatı.)*
<!-- AGENT_TEARDOWN_ANALYSIS_END -->
"""
    safe_join(app_dir, "teardown_report.md").write_text(teardown_md, encoding="utf-8")


def write_domain_and_kits_reports(run: TeardownRun, run_dir: Path) -> None:
    """Write DOMAIN_ARASTIRMASI.md, FREE_ASSET_VE_KIT_REHBERI.md, and JSON evidence files."""
    ev_dir = safe_join(run_dir, "evidence")
    ev_dir.mkdir(parents=True, exist_ok=True)

    brief = run.idea_brief
    idea_text = brief.raw_idea if brief and brief.raw_idea else (run.query or run.campaign_name)
    theme_text = brief.theme_label if brief and brief.theme_label else run.query
    subject_text = (brief.core_subject if brief and brief.core_subject else theme_text) or run.campaign_name
    brands_list = brief.famous_brands if brief and brief.famous_brands else []
    topics_list = brief.domain_topics if brief else []

    # 1. Domain / Subject-Matter Research & Visual Reference Ledger JSONs
    safe_join(ev_dir, "domain_sources.json").write_text(
        json.dumps([d.__dict__ for d in run.domain_evidence], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    safe_join(ev_dir, "domain_references.json").write_text(
        json.dumps({
            "core_subject": subject_text,
            "famous_brands": brands_list,
            "reference_sheet_path": run.domain_reference_sheet_path,
            "palette_card_path": run.domain_palette_card_path,
            "domain_palette": [asdict(s) for s in run.domain_palette],
            "references": [r.__dict__ for r in run.domain_references],
        }, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    ref_cat_labels = {
        "anatomy_layers": "Katman / Anatomi",
        "how_its_made": "Nasıl Yapılır / Süreç",
        "real_world_equivalent": "Gerçek Hayat Karşılığı",
        "famous_brand": "Ünlü Marka Referansı",
    }

    ref_rows: list[str] = []
    for ref in run.domain_references:
        cat_lbl = ref_cat_labels.get(ref.category, ref.category)
        dims = f"{ref.width}x{ref.height}" if ref.width and ref.height else "-"
        hex_str = " ".join(f"`{h}`" for h in ref.dominant_colors[:3]) or "-"
        src_link = f"[{ref.domain or ref.source_engine}]({ref.page_url or ref.source_url})" if (ref.page_url or ref.source_url) else "-"
        local_cell = f"`{ref.local_path}`" if ref.local_path else "-"
        lbl = (ref.subject_label or ref.title or "-").replace("|", "/")
        ref_rows.append(
            f"| `{ref.evidence_id}` | {cat_lbl} | **{lbl}** | {dims} | {hex_str} | {src_link} (`{ref.source_engine}`) | {local_cell} |"
        )
    if not ref_rows:
        ref_rows.append("| - | - | Referans görseli indirilmedi (`--no-domain-images` veya ağ kısıtı). | - | - | - | - |")

    domain_palette_rows = [
        f"| `{s.hex}` | `rgb{s.rgb}` | {s.ratio_pct:.1f}% | {s.luminance:.2f} | {s.temperature} |"
        for s in run.domain_palette
    ] or ["| - | - | - | - | - |"]

    dom_cat_order = [
        ("what_is_it", "2.1 Nedir & Gerçek Hayat Karşılığı"),
        ("real_world_equivalent", "2.2 Gerçek Dünya Bağlamı & Kullanım"),
        ("how_its_made", "2.3 Nasıl Yapılır? Adım Adım Üretim / Hazırlama Süreci"),
        ("anatomy_layers", "2.4 Katmanlar, Parçalar & Anatomi Sırası"),
        ("famous_brands", "2.5 Ünlü Gerçek Hayat Markaları & İkonik Örnekler"),
        ("general", "2.6 Ek Konu Kaynakları"),
    ]
    dom_sections: list[str] = []
    matched_ids: set[str] = set()
    for cat_key, heading in dom_cat_order:
        subset = [d for d in run.domain_evidence if (d.category or "general") == cat_key]
        if not subset:
            continue
        dom_sections.append(f"### {heading}\n")
        for item in subset:
            matched_ids.add(item.evidence_id)
            dom_sections.append(
                f"#### [{item.evidence_id}] {item.title}\n"
                f"- **Konu / Sorgu:** `{item.topic}` | **Motor:** `{item.source_engine}`\n"
                f"- **Kaynak:** `{item.domain}` | **URL:** {item.url}\n"
                f"- **Özet:** {item.snippet or '-'}\n"
            )
    # Catch any custom category
    leftovers = [d for d in run.domain_evidence if d.evidence_id not in matched_ids]
    if leftovers:
        dom_sections.append("### 2.7 Diğer Kaynaklar\n")
        for item in leftovers:
            dom_sections.append(
                f"#### [{item.evidence_id}] {item.title}\n"
                f"- **Konu / Sorgu:** `{item.topic}`\n"
                f"- **Kaynak:** `{item.domain}` | **URL:** {item.url}\n"
                f"- **Özet:** {item.snippet or '-'}\n"
            )

    if not dom_sections:
        dom_sections.append(
            "_Otomatik domain araması boş döndü veya konu belirtilmedi. Ajan, canlı `search_web` aracıyla ürün temasının gerçek dünya tanımını, yapım aşamalarını, katman/parça sırasını ve ünlü markalarını araştırıp aşağıya işler._"
        )

    domain_md = f"""# Alan, Gerçek Hayat & Görsel Referans (Domain) Araştırması: {subject_text}

Bu doküman, rakip uygulama analizinden ayrı olarak tasarlanacak fikrin **gerçek hayattaki karşılığını** derinlemesine inceler: **nedir, nasıl yapılır, hangi katman/parçalardan oluşur, ünlü gerçek hayat markaları bunu nasıl sunar ve görsel olarak nasıl görünür?**

- **Kullanıcı Fikri:** {idea_text}
- **Gerçek Hayat Ana Konusu (Core Subject):** `{subject_text}`
- **Tema / Asset Ekseni:** `{theme_text}`
- **İncelenen Ünlü Gerçek Hayat Markaları:** {", ".join(f"`{b}`" for b in brands_list) or "-"}
- **Rakip Mekanik Sorgusu (Kategori Ekseni):** `{brief.mechanic_query if brief else run.query}`
- **Araştırılan Domain Başlıkları:** {", ".join(f"`{t}`" for t in topics_list) or "-"}
- **İndirilen Görsel Referans Sayısı:** **{len(run.domain_references)}** (`evidence/domain_references.json`)
- **Görsel Moodboard Panosu:** `{run.domain_reference_sheet_path or "-"}`
- **Gerçek Hayat Renk Kartelası:** `{run.domain_palette_card_path or "-"}`

> **Telif & Marka Uyarısı:** İndirilen gerçek hayat ve ünlü marka fotoğrafları (`EV-REF-XX`) yalnızca **görsel inceleme, katman/anatomi, silüet, oran ve renk referansı** amacıyla arşivlenir. Ünlü markaların logolarını, ambalajlarını veya telifli fotoğraflarını oyuna/uygulamaya doğrudan kopyalama; her zaman özgün stilize varlıklar üret.

## 1. İndirilen Gerçek Hayat & Ünlü Marka Referans Görselleri (`EV-REF-XX`)

| Evidence ID | Kategori | Konu / Marka | Boyut | Baskın Renkler | Kaynak | Lokal Dosya |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
{chr(10).join(ref_rows)}

### Gerçek Hayat Referans Renk Paleti (HEX Kanıt Tablosu)
| HEX | RGB | Baskınlık | Parlaklık (0-1) | Sıcaklık |
| :--- | :--- | ---: | ---: | :--- |
{chr(10).join(domain_palette_rows)}

## 2. Toplanan Gerçek Dünya Bilgi Kanıtları ({len(run.domain_evidence)} kaynak)

{chr(10).join(dom_sections)}

<!-- AGENT_DOMAIN_SYNTHESIS_START -->
## 3. Ajan Domain Sentezi: Gerçek Hayattan Oyun / Uygulama Tasarımına

> **Ajan Talimatı:** Önce `{run.domain_reference_sheet_path or "assets/domain_references/domain_reference_sheet.png"}`, `{run.domain_palette_card_path or "assets/domain_references/domain_palette_card.png"}` ve kritik `EV-REF-XX` referans görsellerini `read_file` ile bizzat incele. Ardından yukarıdaki `EV-DOM-XX` kaynakları ve gerekirse canlı `search_web` sonuçlarıyla aşağıdaki 5 başlığı somut kanıt ID'leriyle doldur:

### 3.1 Nedir ve Gerçek Hayatta Neye Denk Gelir?
- *(Ürünün gerçek dünyadaki tanımı, kullanıcının zihnindeki hazır beklenti ve oyunda/uygulamada hangi somut gerçek deneyimi simüle ettiği.)*

### 3.2 Nasıl Yapılır? Adım Adım Gerçek Süreç -> Oyun/Uygulama Akışı
- *(Gerçek dünyadaki hazırlama/üretim aşamalarının — ör. köfte pişirme, peynir eritme, sos sürme, istifleme veya demleme/harmanlama — doğrudan oyun fazlarına veya uygulama adımlarına eşleşmesi.)*

### 3.3 Katmanlar, Parçalar & Anatomi Sırası
- *(Örn. Hamburger katman sırası: Alt ekmek -> Sos -> Marul bariyeri -> Köfte -> Eritilmiş peynir -> Domates -> Turşu -> Soğan -> Üst susamlı ekmek; yanlış/eksik katman veya pişme derecesi puan kuralı.)*

### 3.4 Ünlü Markalar İncelemesi (`EV-REF-XX` Görsel Gözlemleri)
- *(İndirilen ünlü marka fotoğraflarından çıkarılan somut görsel ipuçları: ör. Big Mac üç katlı ekmek ve orta katman silüeti, Whopper ızgara izi ve geniş çap, Shake Shack brioche parlaklığı ve eriyen peynir sarkması — telif ihlali yapmadan özgün stilize oyuna uyarlanacak görsel prensipler.)*

### 3.5 İçerik İlerleme Tablosu & Görsel/İşitsel Gerçekçilik İpuçları
- *(Başlangıç -> Orta -> İleri seviye yeni malzeme/tarif/katman açılış sırası + gerçek hayat renk paleti, doku/parıltı ve foley ses ipuçları.)*
<!-- AGENT_DOMAIN_SYNTHESIS_END -->
"""
    safe_join(run_dir, "DOMAIN_ARASTIRMASI.md").write_text(domain_md, encoding="utf-8")

    # 2. Free UI/UX, 3D/2D Model, Audio/SFX, Font & Engine SDK Kits
    safe_join(ev_dir, "free_kits.json").write_text(
        json.dumps([k.__dict__ for k in run.free_asset_kits], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    cat_titles = [
        ("ui_ux", "1. Ücretsiz UI / UX Kitleri & İkon Paketleri"),
        ("models_sprites", "2. Ücretsiz 3D / 2D Model & Sprite Paketleri"),
        ("audio_sfx", "3. Ücretsiz Ses Efekti (SFX) & Müzik Kitleri"),
        ("fonts", "4. Ücretsiz Font Eşleşmeleri"),
        ("engine_sdk", "5. Seçilen Teknoloji İçin Ücretsiz Eklenti, Shader & Monetizasyon SDK'ları"),
    ]

    kit_sections: list[str] = []
    for cat_key, heading in cat_titles:
        subset = [k for k in run.free_asset_kits if k.category == cat_key]
        kit_sections.append(f"## {heading}\n")
        if not subset:
            kit_sections.append("_Bu kategoride henüz kayıt yok._\n")
            continue
        kit_sections.append("| ID | Kit / Kaynak Adı | Lisans | Format | Kullanım & Uyumluluk | Bağlantı |")
        kit_sections.append("| :--- | :--- | :--- | :--- | :--- | :--- |")
        for k in subset:
            fmts = ", ".join(k.formats) or "-"
            note = k.usage_note.replace("|", "/").replace("\n", " ")
            kit_sections.append(
                f"| `{k.evidence_id}` | **{k.name}** ({k.source}) | `{k.license}` | {fmts} | {note} | [Aç]({k.url}) |"
            )
        kit_sections.append("")

    chosen_tech = brief.selected_tech if brief and brief.selected_tech else "(Henüz sabitlenmedi)"
    kits_md = f"""# Ücretsiz Üretim Asset, UI/UX, Model & Ses Kitleri Rehberi

- **Proje Fikri:** {idea_text}
- **Tema / Sanat Ekseni:** `{theme_text}`
- **Seçilen Teknoloji:** `{chosen_tech}`
- **Toplam Doğrulanmış / Bulunan Kit:** **{len(run.free_asset_kits)}** (`evidence/free_kits.json`)

> **Lisans Notu:** `CC0 1.0`, `MIT`, `Apache 2.0`, `BSD` ve `SIL OFL` paketler ticari mobil oyun/uygulamalarda güvenle kullanılabilir. `CC BY` paketleri uygulama içi Credits/Hakkında ekranında atıf gerektirir. Canlı web aramasından (`web_search`) gelen paketlerde **`CC BY-NC` (ticari kullanılamaz)** veya **`CC BY-SA` (paylaşım zorunluluğu)** bulunmadığını indirme sayfasından yayın öncesi mutlaka doğrula.

{chr(10).join(kit_sections)}

<!-- AGENT_EXTRA_KITS_START -->
## Ajan Tarafından Eklenen Temaya Özel Ücretsiz Kaynaklar & Asset Eşleştirme Haritası
> **Ajan Talimatı:** Canlı `search_web` ile bulduğun ek ücretsiz UI/UX, 3D/2D model veya ses efekt kitlerini buraya ekle ve her oyun/uygulama olayının (ör. kapıdan geçme sesi, katman ekleme pop sesi, kazanma fanfarı, buton paketi, ana karakter/malzeme modeli) hangi kit dosyasından karşılanacağını eşleştir.
<!-- AGENT_EXTRA_KITS_END -->
"""
    safe_join(run_dir, "FREE_ASSET_VE_KIT_REHBERI.md").write_text(kits_md, encoding="utf-8")


def write_campaign_reports(run: TeardownRun, run_dir: Path) -> None:
    """Write GENEL_TEARDOWN_RAPORU.md, DOMAIN_ARASTIRMASI.md, FREE_ASSET_VE_KIT_REHBERI.md, TASARIM_BLUEPRINT.md, PROTOTIP_VE_TAM_SURUM_PLANI.md, agent_handoff.json, and indices."""
    ca = run.cross_analysis
    comps = run.competitors
    brief = run.idea_brief
    confidence = _resolve_evidence_confidence(run)
    if "evidence_confidence" not in ca:
        ca["evidence_confidence"] = confidence
    user_notes = load_user_notes(run_dir)
    conf_level = str(confidence.get("level") or "medium").upper()
    is_low_ev = bool(confidence.get("is_low_evidence"))
    conf_badge = "LOW_EVIDENCE (Varsayım Test Modu)" if is_low_ev else f"{conf_level} (Kanıt Destekli)"

    # 1. run_config.json, apps_index.json, and prompt-injection-isolated agent_handoff.json
    safe_join(run_dir, "run_config.json").write_text(
        json.dumps({
            "run_id": run.run_id,
            "campaign_name": run.campaign_name,
            "query": run.query,
            "product_mode": run.product_mode,
            "stores": run.stores,
            "country": run.country,
            "lang": run.lang,
            "limit_per_store": run.limit_per_store,
            "max_video_sec": run.max_video_sec,
            "max_frames": run.max_frames,
            "created_at": run.created_at,
            "official_only": run.official_only,
            "workflow_mode": run.workflow_mode,
            "spike_questions": run.spike_questions,
            "evidence_confidence": confidence,
            "competitor_count": len(comps),
            "idea": brief.raw_idea if brief else "",
            "selected_tech": brief.selected_tech if brief else "",
            "theme_label": brief.theme_label if brief else "",
            "core_subject": brief.core_subject if brief else "",
            "famous_brands": brief.famous_brands if brief else [],
            "domain_topics": brief.domain_topics if brief else [],
            "domain_reference_images_count": len(run.domain_references),
            "domain_reference_sheet_path": run.domain_reference_sheet_path,
            "domain_palette_card_path": run.domain_palette_card_path,
        }, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    safe_join(run_dir, "apps_index.json").write_text(
        json.dumps(run.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    handoff_payload = build_agent_handoff(run, run_dir, user_notes=user_notes)
    safe_join(run_dir, "agent_handoff.json").write_text(
        json.dumps(handoff_payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # 2. apps_index.csv
    csv_path = safe_join(run_dir, "apps_index.csv")
    with csv_path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow([
            "store", "app_id", "title", "developer", "category", "mode",
            "rating", "ratings_count", "installs", "monetization_model",
            "iap_range", "ad_formats", "retention_hooks", "video_frames",
            "web_sources", "evidence_score", "folder_name",
        ])
        for c in comps:
            writer.writerow([
                c.store, c.app_id, c.title, c.developer, c.category, c.product_mode,
                c.rating, c.ratings_count, c.installs, c.signals.monetization_model,
                c.iap_price_range, "; ".join(c.signals.detected_ad_formats),
                "; ".join(c.signals.retention_hooks),
                sum(len(v.frames) for v in c.youtube_videos),
                len(c.web_evidence), c.signals.evidence_score, c.folder_name,
            ])

    # 3. Domain Research & Free Asset Kits reports
    write_domain_and_kits_reports(run, run_dir)

    # 4. GENEL_TEARDOWN_RAPORU.md
    matrix_rows: list[str] = []
    for c in comps:
        frames_cnt = sum(len(v.frames) for v in c.youtube_videos)
        hex_preview = " ".join(f"`{s.hex}`" for s in c.combined_palette[:3]) or "-"
        matrix_rows.append(
            f"| [{c.title}](apps/{c.folder_name}/teardown_report.md) | `{c.store}` | `{c.product_mode}` | {c.rating}★ ({c.ratings_count:,}) | {c.signals.monetization_model} | {frames_cnt} kare | {len(c.web_evidence)} kaynak | {hex_preview} | **{c.signals.evidence_score}/100** |"
        )
    if not matrix_rows:
        matrix_rows.append("| - | - | - | - | - | - | - | - | - |")

    def _dict_bullets(d: dict[str, Any], empty_msg: str) -> str:
        if not d:
            return f"- {empty_msg}"
        return "\n".join(f"- **{k}:** {v}" for k, v in d.items())

    low_ev_alert = ""
    if is_low_ev:
        reasons_str = ", ".join(f"`{r}`" for r in (confidence.get("reasons") or [])) or "`thin_evidence`"
        actions_md = "\n".join(f"- {a}" for a in (confidence.get("recovery_actions") or []))
        low_ev_alert = (
            f"\n> **LOW_EVIDENCE Uyarısı:** Kanıt kapsamı zayıf ({reasons_str}). "
            "Eksik metrikleri kesin gerçekmiş gibi yazma; `TASARIM_BLUEPRINT.md` içinde açıkça **Varsayım (Assumption)** olarak işaretle ve Prototype Gate'i dar bir varsayım testine odakla.\n"
            f"{actions_md}\n"
        )

    genel_md = f"""# Genel Rakip Teardown & Ürün Zekası Raporu: {run.campaign_name}

- **Proje Fikri:** {brief.raw_idea if brief and brief.raw_idea else "-"}
- **Seçilen Teknoloji:** `{brief.selected_tech if brief and brief.selected_tech else "Belirtilmedi"}` | **İş Akışı Modu:** `{run.workflow_mode}`
- **Rakip Mekanik Sorgusu:** `{run.query or "Direct Targets"}`
- **Bölge / Dil:** `{run.country.upper()} / {run.lang}` | **Baskın Mod:** `{ca.get("dominant_mode", run.product_mode)}` | **Uyumluluk Modu:** `{"official-only (Resmi API'ler)" if run.official_only else "standard (Lokal Araştırma)"}`
- **Kanıt Güveni (Evidence Confidence):** **{conf_badge}** (Ortalama Skor: `{confidence.get("avg_evidence_score", 0)}/100`)
- **Analiz Edilen Rakip:** **{len(comps)}** | **Toplam Video Karesi:** **{ca.get("total_gameplay_frames", 0)}** | **Web Kanıtı:** **{ca.get("total_web_evidence_sources", 0)}** | **Domain Kanıtı:** **{len(run.domain_evidence)}** | **Gerçek Hayat / Marka Referans Görseli:** **{len(run.domain_references)}** | **Ücretsiz Kit:** **{len(run.free_asset_kits)}**
- **İlgili Raporlar:** `agent_handoff.json` | `DOMAIN_ARASTIRMASI.md` | `FREE_ASSET_VE_KIT_REHBERI.md` | `TASARIM_BLUEPRINT.md` | `PROTOTIP_VE_TAM_SURUM_PLANI.md` | `dashboard.html`{f" | `{run.domain_reference_sheet_path}`" if run.domain_reference_sheet_path else ""}
- **Medya Hijyeni:** İnceleme tamamlandıktan sonra indirilen 3. parti medya dosyalarını silip yalnızca raporları korumak için: `app-teardown purge-media "{run_dir.name}"`
{low_ev_alert}
## 1. Rakip Karşılaştırma Matrisi
| Uygulama / Oyun | Mağaza | Mod | Puan & Hacim | Gelir Modeli | Kare Kanıtı | Web Kanıtı | Baskın Palet | Kanıt Skoru |
| :--- | :--- | :--- | :--- | :--- | ---: | ---: | :--- | ---: |
{chr(10).join(matrix_rows)}

## 2. Kategori Monetizasyon & Reklam Dağılımı
### Gelir Modelleri
{_dict_bullets(ca.get("monetization_breakdown", {}), "Veri yok")}

### Tespit Edilen Reklam Formatları
{_dict_bullets(ca.get("ad_format_adoption", {}), "Veri yok")}

## 3. Kullanıcıyı Elde Tutma (Retention) Sütunları
{_dict_bullets(ca.get("retention_pillars", {}), "Veri yok")}

## 4. Yorumlardan Çıkan Ortak Sürtünmeler (Açık Fırsatlar) & Övgü Faktörleri
### En Çok Şikayet Edilen Alanlar (Farklılaşma Fırsatı)
{_dict_bullets(ca.get("shared_ux_frictions", {}), "Veri yok")}

### Kullanıcıları Bağlayan Güçlü Yönler
{_dict_bullets(ca.get("top_praise_drivers", {}), "Veri yok")}

## 5. Görsel Sıcaklık & Renk Kümelemesi
- **Renk Sıcaklığı Dağılımı:** {ca.get("color_temperature_mix", {})}
- **Kategoride Sık Görülen HEX Tonları:** {", ".join(f"`{h}`" for h in ca.get("sample_dominant_hexes", [])) or "-"}

<!-- AGENT_MASTER_SYNTHESIS_START -->
## 6. Çapraz Ürün Sentezi (Ajan Multimodal İnceleme Sonrası)

> **Ajan Talimatı:** Her rakibin `teardown_report.md` dosyasını kare kare tamamladıktan sonra kategorideki kazanan UI/UX düzenini, oynanış/akış kalıplarını, ideal reklam/paywall zamanlamasını, retention döngülerini ve pazarda boş bırakılan tasarım fırsatlarını kanıt referanslarıyla sentezle.
<!-- AGENT_MASTER_SYNTHESIS_END -->
"""
    safe_join(run_dir, "GENEL_TEARDOWN_RAPORU.md").write_text(genel_md, encoding="utf-8")

    # 5. TASARIM_BLUEPRINT.md (End-to-end buildable Game/App Design & Tech Blueprint)
    tech_prof = get_tech_profile(brief.selected_tech) if brief and brief.selected_tech else None
    tech_block = ""
    if tech_prof:
        arch_bullets = "\n".join(f"- {line}" for line in tech_prof.architecture_notes)
        tech_block = f"""### Seçilen Teknoloji Yığını: {tech_prof.name}
- **Lisans / Maliyet:** {tech_prof.license_cost} | **Karmaşıklık:** {tech_prof.complexity}
- **Desteklenen Asset Formatları:** {", ".join(tech_prof.asset_formats)}
- **Önerilen Teknik Mimari İskeleti:**
{arch_bullets}
"""
    else:
        tech_block = "- *(Seçilen teknoloji belirtilmedi; `plan-idea` çıktısındaki seçeneklere göre kullanıcıyla netleştir ve mimari iskeleti buraya yaz.)*\n"

    kit_preview_lines = [
        f"- **[{k.evidence_id}] ({k.category}) {k.name}** (`{k.license}`): {k.usage_note} -> {k.url}"
        for k in run.free_asset_kits[:16]
    ] or ["- `FREE_ASSET_VE_KIT_REHBERI.md` dosyasındaki kitleri buraya eşleştir."]

    spike_block = ""
    if run.spike_questions:
        sq_rows = "\n".join(
            f"| Q{idx} | {q.replace('|', '/')} | *(Ajan kanıt ID'si veya varsayım durumu ile yanıtlar)* |"
            for idx, q in enumerate(run.spike_questions, start=1)
        )
        spike_block = (
            "\n### Spike-First Prototip Soruları (Bu Teardown'ın Yanıtlayacağı Sorular)\n"
            "| ID | Prototipten Doğan Soru | Kanıtlı Yanıt / Karar (`EV-*`) |\n"
            "| :--- | :--- | :--- |\n"
            f"{sq_rows}\n"
        )

    user_notes_block = ""
    pinned_notes = user_notes.get("notes") or []
    gen_note = user_notes.get("general_note") or ""
    if pinned_notes or gen_note:
        note_lines: list[str] = []
        if gen_note:
            note_lines.append(f"- **Genel Yönlendirme Notu:** {gen_note}")
        for n in pinned_notes:
            ev_tag = f"`{n['evidence_id']}` " if n.get("evidence_id") else ""
            lbl = f"**{n['label']}** " if n.get("label") else ""
            dec = str(n.get("decision") or "note").upper()
            note_lines.append(f"- **[{dec}]** {ev_tag}{lbl}: {n.get('note') or '-'}")
        user_notes_block = (
            "\n### Kullanıcı Dashboard Yönlendirme Notları (`user_notes.json`)\n"
            + "\n".join(note_lines)
            + "\n"
        )

    missing_signals = confidence.get("reasons") or []
    assumptions_rows = [
        f"| Rakip Örneklemi | {'Doğrulandı (' + str(len(comps)) + ' rakip)' if len(comps) >= 2 else 'Zayıf / Eksik (' + str(len(comps)) + ' rakip)'} | {'EV-STORE-01' if comps else 'Varsayım — ek rakip ekle'} |",
        f"| Oynanış / UI Kare Kanıtı | {'Doğrulandı (' + str(ca.get('total_gameplay_frames', 0)) + ' kare)' if ca.get('total_gameplay_frames', 0) > 0 else 'Eksik (0 kare)'} | {'EV-FRAME-*' if ca.get('total_gameplay_frames', 0) > 0 else 'Varsayım — yerel klip için extract-video kullan'} |",
        f"| Gerçek Hayat Konu & Görsel Referans | {'Doğrulandı (' + str(len(run.domain_evidence)) + ' kaynak, ' + str(len(run.domain_references)) + ' foto)' if (run.domain_evidence or run.domain_references) else 'Eksik'} | {'EV-DOM-* / EV-REF-*' if (run.domain_evidence or run.domain_references) else 'Varsayım — research-domain çalıştır'} |",
        f"| Ücretsiz Asset & SDK Kitleri | {'Doğrulandı (' + str(len(run.free_asset_kits)) + ' kit)' if run.free_asset_kits else 'Eksik'} | {'EV-KIT-*' if run.free_asset_kits else 'Varsayım'} |",
    ]
    missing_summary = ", ".join(f"`{m}`" for m in missing_signals) or "Belirgin kanıt açığı yok"

    blueprint_md = f"""# Uçtan Uca Uygulama / Oyun Tasarım Blueprint'i: {run.campaign_name}

Bu doküman; incelenen **{len(comps)} popüler rakibin** mağaza verileri, YouTube kare analizleri, **domain konu araştırması** (`DOMAIN_ARASTIRMASI.md`), **ücretsiz üretim kitleri** (`FREE_ASSET_VE_KIT_REHBERI.md`) ve ham dış veriden izole edilmiş **`agent_handoff.json`** birleştirilerek sıfırdan üretime alınabilecek tasarım planını sunar.

## 0. Fikir, Araştırma Ayrımı & Teknoloji Kararı
- **Ham Ürün Fikri:** {brief.raw_idea if brief and brief.raw_idea else (run.query or run.campaign_name)}
- **İş Akışı Modu:** `{run.workflow_mode}` | **Kanıt Güveni:** **{conf_badge}** (Ortalama Skor: `{confidence.get("avg_evidence_score", 0)}/100`)
- **Ajan Aktarım Dosyası (Prompt-Injection İzoleli):** `agent_handoff.json`
- **Rakip Benchmark Ekseni (Mekanik):** `{brief.mechanic_query if brief else run.query}`
- **Gerçek Hayat Ana Konusu (Subject):** `{brief.core_subject if brief and brief.core_subject else (brief.theme_label if brief else "-")}`
- **İncelenen Ünlü Gerçek Hayat Markaları:** {", ".join(f"`{b}`" for b in (brief.famous_brands if brief else [])) or "-"}
- **Gerçek Hayat Görsel Referans Panosu:** `{run.domain_reference_sheet_path or "-"}` ({len(run.domain_references)} fotoğraf) | **Gerçek Hayat Renk Kartelası:** `{run.domain_palette_card_path or "-"}`

{tech_block}{spike_block}{user_notes_block}

<!-- AGENT_BLUEPRINT_START -->
## 1. Konumlandırma, Farklılaşma Tezi & Doğrulanmış Kanıt vs. Varsayımlar
- **Hedef Kategori & Mod:** `{ca.get("dominant_mode", run.product_mode)}`
- **Rakiplerin Ortak Zayıf Noktaları (Bizim Avantajımız):** {", ".join(ca.get("shared_ux_frictions", {}).keys()) or "(Ajan incelemesi sonrası doldurulacak)"}
- **Eksik Kanıt Sinyalleri:** {missing_summary}
- **Tek Cümlelik Ürün Vaadi:** *(Ajan, kullanıcının fikrine ve rakip boşluklarına göre doldurur.)*

### Doğrulanmış Kanıt vs. Doğrulanmamış Varsayımlar (Verified vs. Unverified Assumptions)
| Boyut | Durum | Kanıt / Varsayım Notu |
| :--- | :--- | :--- |
{chr(10).join(assumptions_rows)}
| *(Ajan Ek Varsayımı)* | Varsayım | *(Kanıtı olmayan mekanik, HUD veya fiyat kararını burada açıkça işaretle ve Prototype Gate'te test et.)* |

## 2. Gerçek Hayat Konusu, Domain Kuralları & Marka Referansları (`DOMAIN_ARASTIRMASI.md` + `EV-REF-XX`)
- **Nedir & Gerçek Hayat Karşılığı:** *(Ürünün gerçek dünyadaki tanımı ve hangi somut gerçek deneyime denk geldiği.)*
- **Nasıl Yapılır? Süreç & Katman/Anatomi Kuralları:** *(Örn. hamburger katman dizilimi, pişirme evreleri, doğru/yanlış kapı etkileri, sipariş eşleştirme puanı veya uygulama konu kuralları.)*
- **Ünlü Markalardan Çıkarılan Özgün Görsel İpuçları:** *(İndirilen `EV-REF-XX` marka fotoğraflarından öğrenilen silüet, katman görünürlüğü, doku ve sunum prensipleri; marka telifini kopyalamadan özgün stilize uyarlama.)*
- **İçerik İlerleme Tablosu (Seviye 1 -> Seviye 20+):**

## 3. Çekirdek Döngü (Core Loop), Mekanikler & MVP Kapsamı
- **İlk 30 Saniye (FTUE / Aha Anı):**
- **Temel Oynanış / Kullanım Döngüsü:**
- **Göze Çarpan "Wow" Mekanikleri & Game Feel / UX Detayları:**
- **MVP'ye Dahil Edilecekler vs v1.1'e Bırakılacaklar:**

## 4. Ekran Ekran UI/UX & Navigasyon Mimarisi
- **Ekran Yönü & Safe-Area Politikası:**
- **Ana Ekran / HUD Yerleşimi (Üst Bar, Odak Alanı, Alt Bar / Başparmak Bölgesi):**
- **Ekran Akışı (Splash -> Onboarding -> Core Screen -> Reward/Result -> Shop/Paywall -> Meta):**

## 5. Renk Paleti & Görsel Tasarım Sistemi
- **Rakip Kategorideki Mevcut Renk Yoğunlaşması:** {", ".join(f"`{h}`" for h in ca.get("sample_dominant_hexes", [])[:6]) or "-"}
- **Gerçek Hayat Konu / Marka Referans Paleti:** {", ".join(f"`{s.hex}`" for s in run.domain_palette[:6]) or "-"}
- **Önerilen Ayrışma Paleti (Primary / Secondary / Accent / Surface / Danger / Reward HEX Tokenları):**

## 6. Ücretsiz UI/UX, 3D/2D Model, Ses & Eklenti Reçetesi (`FREE_ASSET_VE_KIT_REHBERI.md`)
{chr(10).join(kit_preview_lines)}

## 7. Gelir, Satın Alım (IAP/Paywall) & Reklam Dizilimi
- **Önerilen Gelir Modeli:** `{ca.get("dominant_monetization", "Hybrid")}`
- **Reklam Yerleşim Haritası (Interstitial zamanlama, Rewarded değer teklifi, Banner kuralı):**
- **IAP / Abonelik Fiyat Merdiveni (Entry / Anchor / Pro / Remove-Ads / Pass):**
- **Paywall Tetikleme Anları (Değer anı sonrası, agresiflik sınırı):**

## 8. Kullanıcıyı Elde Tutma Stratejisi (D1 / D7 / D30)
- **D1 (İlk Gün):**
- **D7 (İlk Hafta):**
- **D30 (Uzun Vadeli Meta & Live-Ops / Alışkanlık Döngüsü):**

## 9. Seçilen Teknolojiye Özel Uygulama Yol Haritası (Sprint Planı)
- **Sprint 1 (Hızlı Çalışan Prototip & Core Loop):** *(Ayrıntılar ve kullanıcı geri bildirim kapısı için `PROTOTIP_VE_TAM_SURUM_PLANI.md` dosyasına bak.)*
- **Sprint 2 (Domain İçeriği, Ücretsiz 3D/2D Modeller & HUD/UI Kit Entegrasyonu):**
- **Sprint 3 (Game Feel/Juice, Ücretsiz SFX/Ses Katmanı & Seviye Dengeleme):**
- **Sprint 4 (Reklam/IAP SDK Entegrasyonu, Telemetri & Mağaza Yayın Hazırlığı):**
<!-- AGENT_BLUEPRINT_END -->
"""
    safe_join(run_dir, "TASARIM_BLUEPRINT.md").write_text(blueprint_md, encoding="utf-8")

    # 6. PROTOTIP_VE_TAM_SURUM_PLANI.md (Prototype Gate -> Feedback Loop -> Full-Version Build Blueprint)
    resolved_mode = str(ca.get("dominant_mode") or run.product_mode or "game")
    tech_name = tech_prof.name if tech_prof else (brief.selected_tech.upper() if brief and brief.selected_tech else "Seçilen Teknoloji")
    subject_label = brief.core_subject if brief and brief.core_subject else (brief.theme_label if brief and brief.theme_label else run.query or run.campaign_name)

    if resolved_mode == "game":
        proto_scope_bullets = (
            "- **Giriş / Başlık Ekranı:** Oyun adı, tek dokunuşla `Oyna` CTA butonu ve blueprint HEX renk teması.\n"
            "- **1 Oynanabilir Çekirdek Döngü Sahnesi (Vertical Slice):** Temel kontrol (dokun/sürükle), çekirdek mekanik (ör. kapılardan geçme / üretim / eşleştirme) ve gerçek hayat domain kuralının çalışan 1 seviyesi.\n"
            "- **Temel HUD & Geri Bildirim:** Puan/ilerleme sayacı, basit doğru/yanlış aksiyon geri bildirimi ve bölüm sonu Kazanma / Tekrar Oyna ekranı.\n"
            "- **Hızlı Görsel Temsil:** Ağır 3D/2D sanat yerine temiz stilize temel şekiller veya 1-2 ücretsiz starter kit modeli ile mekanik hissinin anında test edilmesi."
        )
        delta_rows = (
            "| Çekirdek Oynanış & Bölümler | 1 oynanabilir örnek bölüm + temel mekanik döngü | 20+ dengeli seviye, zorluk eğrisi, yeni engel/kapı/sipariş çeşitleri ve boss/bonus turları |\n"
            "| Gerçek Hayat Domain İçeriği | Temel katman/süreç kuralının sade gösterimi | `DOMAIN_ARASTIRMASI.md` ve `EV-REF-XX` tabanlı tüm katmanlar, tarifler, nadir malzemeler ve özgün marka ilhamlı çeşitlilik |\n"
            "| Görsel Sanat, UI/UX & Animasyon | Temiz prototip şekilleri + blueprint HEX iskeleti | `FREE_ASSET_VE_KIT_REHBERI.md` (`EV-KIT-XX`) 3D/2D modelleri, parlatılmış Safe-Area HUD, parçacık efektleri, shader ve ekran geçişleri |\n"
            "| Game Feel (Juice) & Ses/Foley | Temel hareket ve basit görsel tepki | Squash & stretch, kamera sarsıntısı, hit-stop, foley SFX (ızgara/pop/kasa/fanfar) ve dinamik ses miksajı |\n"
            "| Monetizasyon (Reklam & IAP) | Yok (yalnızca yer tutucu alan) | Rewarded video (2x ödül/devam), dengeli interstitial kadansı, Remove-Ads / Starter / VIP IAP veya mağaza vitrini |\n"
            "| Retention & Kalıcılık | Oturum içi geçici skor | Yerel/bulut Save-Load, günlük ödül/görev/streak, meta-progression (yükseltme/dükkan/koleksiyon) |\n"
            "| QA, Performans & Yayın | Lokal çalıştırma ve temel akış testi | 60 FPS optimizasyonu, çoklu ekran oranı/Safe-Area QA, otomatik testler, ikon ve mağaza build paketi |"
        )
    else:
        proto_scope_bullets = (
            "- **Kısa Onboarding & Karşılama:** Uygulamanın tek cümlelik değer vaadi ve ilk aksiyona 15 saniyede geçiş.\n"
            "- **Ana Ekran & Temel Navigasyon:** Blueprint HEX tasarım sistemi, alt tab bar / navigasyon iskeleti ve başparmak bölgesinde ana CTA.\n"
            "- **1 Çalışan Çekirdek Kullanıcı Akışı:** Gerçek etkileşimli yerel state ile ana görev/kayıt/hesaplama/takip akışının baştan sona çalışması.\n"
            "- **Örnek Sonuç & Paywall Önizlemesi:** Kullanıcı akışı tamamlandığında görünen özet/ilerleme ekranı ve planlanan abonelik ekranı maketi (gerçek ödeme bağlı olmadan)."
        )
        delta_rows = (
            "| Çekirdek Kullanıcı Akışı | 1 ana etkileşimli akış + yerel geçici veri | Tüm ekranlar, uç durumlar (boş durum, hata, yükleme), arama/filtreleme ve tam domain hesaplama kuralları |\n"
            "| Gerçek Hayat Domain Mantığı | Temel kural ve hesaplama örneği | `DOMAIN_ARASTIRMASI.md` kaynaklı tüm bilimsel/pratik akışlar, kişiselleştirme ve akıllı öneriler |\n"
            "| Görsel Tasarım Sistemi & UI/UX | Blueprint HEX token'ları + temel bileşenler | Tam tasarım sistemi, mikro animasyonlar (Lottie/Rive), karanlık/aydınlık mod, Safe-Area ve erişilebilirlik |\n"
            "| Bildirim & Alışkanlık Döngüsü | Mock önizleme | Yerel/push hatırlatıcılar, streak kurtarma, haftalık özet raporları ve widget desteği |\n"
            "| Gelir & Paywall Mimarisi | Tıklanabilir paywall ekranı maketi | RevenueCat / StoreKit / Play Billing entegrasyonu, ücretsiz deneme, fiyat çıpalama ve değer anı tetikleyicileri |\n"
            "| Veri Kalıcılığı & Hesap | Bellek içi / basit lokal kayıt | Güvenli kalıcı veritabanı, yedekleme/senkronizasyon, gizlilik/ayar ekranları |\n"
            "| QA, Performans & Yayın | Lokal çalıştırma ve temel smoke test | Birim/widget testleri, çoklu cihaz yerleşim QA'i, hata yakalama ve iOS/Android mağaza yayın paketi |"
        )

    low_ev_proto_banner = ""
    if is_low_ev:
        low_ev_proto_banner = (
            "\n> **LOW_EVIDENCE Modu Aktif (Varsayım Test Prototipi / Assumption Spike):** "
            "Rakip veya video kanıtı zayıf olduğu için bu prototip tam bir vertical slice gibi davranmamalıdır. "
            "Kapsamı yalnızca en riskli 1-2 varsayımı (ör. kontrol hissi, temel akış netliği veya HUD okunabilirliği) doğrulayacak en küçük deneysel slice'a daralt; "
            "ek görsel kanıt gerekirse kendi kısa ekran kaydını `app-teardown extract-video` ile ekle veya `dashboard.html` üzerinden notlarını dışa aktar.\n"
        )

    proto_notes_md = ""
    if pinned_notes or gen_note:
        lines_p = [f"- **Genel Yönlendirme:** {gen_note}"] if gen_note else []
        for n in pinned_notes:
            ev_t = f"`{n['evidence_id']}` " if n.get("evidence_id") else ""
            lines_p.append(f"- **[{str(n.get('decision') or 'note').upper()}]** {ev_t}{n.get('label') or ''}: {n.get('note') or '-'}")
        proto_notes_md = "\n### Dashboard'dan Aktarılan Kullanıcı Notları (`user_notes.json`)\n" + "\n".join(lines_p) + "\n"

    proto_md = f"""# Prototip & Tam Sürüm Yol Haritası (Geri Bildirim Kapısı): {run.campaign_name}

Bu doküman, araştırma ve tasarım raporları tamamlandıktan sonra **hızlı çalışan prototip -> kullanıcı geri bildirimi -> Throwaway vs. Keep/Refactor kararı -> tam sürüm uçtan uca geliştirme** akışını yönetir.

- **Proje Fikri:** {brief.raw_idea if brief and brief.raw_idea else (run.query or run.campaign_name)}
- **Seçilen Teknoloji:** `{tech_name}` | **İş Akışı Modu:** `{run.workflow_mode}`
- **Ürün Modu:** `{resolved_mode}` | **Gerçek Hayat Konusu:** `{subject_label}`
- **Kanıt Güveni:** **{conf_badge}** | **Önerilen Prototip Tipi:** `{confidence.get("recommended_prototype_mode", "vertical_slice")}`
- **İlgili Raporlar:** `agent_handoff.json` | `GENEL_TEARDOWN_RAPORU.md` | `DOMAIN_ARASTIRMASI.md` | `FREE_ASSET_VE_KIT_REHBERI.md` | `TASARIM_BLUEPRINT.md`
{low_ev_proto_banner}{proto_notes_md}

---

## 1. Hızlı Prototip Kapsamı ("Kısaca Uygulama Nasıl Olacak?")

Araştırma bittiğinde önce kullanıcıya prototip oluşturmak isteyip istemediği sorulur. Onay geldiğinde aşağıdaki sade, çalışan prototip inşa edilir:

{proto_scope_bullets}

<!-- AGENT_PROTOTYPE_STATUS_START -->
### Prototip Durumu & Çalıştırma Bilgisi
- **Durum:** *(Araştırma sonrası kullanıcı prototip onayı bekleniyor.)*
- **Proje Klasörü:** *(Prototip oluşturulunca klasör yolu yazılır.)*
- **Çalıştırma Komutu:** *(Kullanıcının tek komutta açıp deneyebileceği komut buraya yazılır.)*
- **Prototipte Şu An Deneyebileceğin Özellikler:** *(Prototip bitince somut maddelerle doldurulur.)*
<!-- AGENT_PROTOTYPE_STATUS_END -->

---

## 2. Prototip vs Tam Sürüm Karşılaştırması ("Tamamlanınca Bunlar Olacak")

Prototip tamamlandıktan sonra kullanıcıya tam sürümde eklenecek her katman açıkça gösterilir:

| Alan | Hızlı Prototipte Olan | Tam Sürümde Eklenecekler (Tamamlanınca) |
| :--- | :--- | :--- |
{delta_rows}

---

## 3. Prototip Kod Kararı: Çöpe At / Yeniden Yaz / Koru (Throwaway vs. Keep / Refactor Checklist)

Çöpe atılmak üzere yapılan hızlı bir prototipin fark edilmeden dağınık bir üretim koduna dönüşmesini engellemek için, tam sürüme geçmeden önce her katman için bilinçli karar işaretlenir:

| Katman | Prototip Durumu | Karar (`Throwaway` / `Refactor` / `Keep`) | Tam Sürüm Eylemi |
| :--- | :--- | :--- | :--- |
| Çekirdek Döngü / Sahne İskeleti | Hızlı tek sahne veya düz script | `Refactor` | Modüler bileşen / veri odaklı yapıya böl |
| UI / HUD Yerleşimi | Temel düzen ve geçici butonlar | `Refactor` | Safe-Area ve responsive UI kitine geçir |
| Veri / State & Kayıt Katmanı | Bellek içi geçici state | `Throwaway` | Kalıcı Save-Load / temiz şema ile sıfırdan yaz |
| Geçici Sanat, Model & Ses | Basit şekiller veya placeholder | `Throwaway` | `EV-KIT-XX` ve özgün stilize varlıklarla değiştir |
| Monetizasyon & SDK Yer Tutucuları | Mock buton / paywall maketi | `Throwaway` | Gerçek SDK / billing akışını izole servis olarak kur |

---

## 4. Kullanıcı Geri Bildirim & Revizyon Kapısı (Tam Sürümden Önce ZORUNLU)

Prototip teslim edildikten sonra **tam sürüm kodlamasına geçmeden önce** kullanıcıya şu sorular sorulur:

1. **Prototip Hissi & Akış:** Prototipte beğendiğin veya "şu kısım şöyle olsa daha iyi olur" dediğin mekanik, ekran yerleşimi, kontrol veya renk var mı?
2. **Yeni Fikir & Eklemeler:** Tam sürüm listesine özellikle eklememi istediğin yeni özellik, mod, katman, ekran veya gelir fikri var mı?
3. **Kapsam & Kod Kararı:** Tam sürüm planından çıkarmak istediğin özellik veya sıfırdan temiz kurmamı istediğin prototip katmanı var mı?
4. **Sonraki Adım Kararı:** Önce prototipte hızlı bir revizyon turu mu yapalım, yoksa **"her şey tamam, tam sürümü baştan sona yap"** onayıyla tam üretime mi geçelim?

<!-- AGENT_USER_FEEDBACK_START -->
### Kaydedilen Kullanıcı Geri Bildirimleri & Kararlar
- *(Kullanıcının prototip sonrası ilettiği eklemeler, değişiklikler ve onay tarihi buraya işlenir.)*
<!-- AGENT_USER_FEEDBACK_END -->

---

## 5. Tam Sürüm Uçtan Uca İnşa Kontrol Listesi (Onay Sonrası)

Kullanıcı **"her şey tamam, yap"** onayı verdiğinde ajan tüm uygulamayı/oyunu baştan sona inşa eder:

- [ ] Onaylanan prototip geri bildirimleri, Throwaway/Refactor kararları ve `TASARIM_BLUEPRINT.md` kuralları tam mimariye işlendi
- [ ] `DOMAIN_ARASTIRMASI.md` ve `EV-REF-XX` gerçek hayat/marka görsel çıkarımları özgün stilize içerik olarak üretildi
- [ ] `FREE_ASSET_VE_KIT_REHBERI.md` (`EV-KIT-XX`) UI/UX, model, ses ve font varlıkları entegre edildi
- [ ] Tüm ekranlar, çekirdek + meta döngü, ses/juice, kalıcı kayıt (Save/Load), monetizasyon ve retention katmanları tamamlandı
- [ ] Derleme/test doğrulaması ve görsel ekran QA kontrolleri (`read_file`) geçildi
"""
    safe_join(run_dir, "PROTOTIP_VE_TAM_SURUM_PLANI.md").write_text(proto_md, encoding="utf-8")
