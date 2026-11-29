"""Secure, zero-CDN, XSS-safe minimalist Dark Mode Teardown Workbench inspired by Linear and Raycast."""

from __future__ import annotations

import json
from pathlib import Path

from .models import TeardownRun
from .report_generator import load_user_notes
from .utils import safe_join


def _safe_json_for_script_tag(obj: object) -> str:
    """Serialize JSON safely for embedding inside <script type='application/json'>."""
    raw = json.dumps(obj, ensure_ascii=False)
    return (
        raw.replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


_DASHBOARD_CSS = """/* App Teardown Workbench - Minimalist Dark Mode (Linear + Raycast inspired) */
:root {
  --rail: #0a0b0f;
  --bg: #0e1016;
  --surface: #13161f;
  --surface-hover: #191d28;
  --bar-bg: rgba(255, 255, 255, 0.05);
  --border: rgba(255, 255, 255, 0.07);
  --border-hover: rgba(255, 255, 255, 0.14);
  --ink: #f1f5f9;
  --ink-dim: #94a3b8;
  --muted: #64748b;
  --accent: #f1f5f9;
  --accent-fg: #0a0b0f;
  --emerald: #10b981;
  --amber: #f59e0b;
  --rose: #f43f5e;
  --radius: 12px;
}

body.light {
  --rail: #f4f4f5;
  --bg: #fafafa;
  --surface: #ffffff;
  --surface-hover: #f4f4f5;
  --bar-bg: #f4f4f5;
  --border: #e4e4e7;
  --border-hover: #d4d4d8;
  --ink: #09090b;
  --ink-dim: #52525b;
  --muted: #71717a;
  --accent: #18181b;
  --accent-fg: #fafafa;
  --emerald: #059669;
  --amber: #d97706;
  --rose: #e11d48;
}

* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  background: var(--bg);
  color: var(--ink);
  font-size: 14px;
  line-height: 1.5;
  -webkit-font-smoothing: antialiased;
}
.hidden { display: none !important; }
.sr-copy-buf { position: fixed; left: -9999px; top: 0; opacity: 0; pointer-events: none; }

/* Slim Left Rail + Spacious Canvas (Linear style) */
.shell {
  display: grid;
  grid-template-columns: 204px minmax(0, 1fr);
  min-height: 100vh;
}
aside.rail {
  background: var(--rail);
  border-right: 1px solid var(--border);
  padding: 20px 14px;
  position: sticky;
  top: 0;
  height: 100vh;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 24px;
}
.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 2px 8px;
}
.brand-mark {
  width: 24px;
  height: 24px;
  border-radius: 6px;
  background: var(--accent);
  color: var(--accent-fg);
  display: grid;
  place-items: center;
  font-weight: 700;
  font-size: 11px;
  flex-shrink: 0;
}
.brand-name { font-size: 13.5px; font-weight: 600; letter-spacing: -0.01em; }
.rail-label {
  font-size: 11px;
  font-weight: 500;
  color: var(--muted);
  padding: 0 8px 8px 8px;
}
.rail-nav { list-style: none; padding: 0; margin: 0; display: flex; flex-direction: column; gap: 2px; }
.rail-link {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 7px 10px;
  border-radius: 7px;
  color: var(--ink-dim);
  text-decoration: none;
  font-size: 13px;
  font-weight: 500;
  width: 100%;
  background: transparent;
  border: none;
  cursor: pointer;
  font-family: inherit;
  text-align: left;
}
.rail-link:hover { color: var(--ink); background: var(--surface); }
.rail-link.active { color: var(--ink); background: var(--surface); }
.rail-cnt { font-size: 11.5px; color: var(--muted); font-variant-numeric: tabular-nums; }
.rail-foot {
  margin-top: auto;
  padding: 10px 8px 0 8px;
  border-top: 1px solid var(--border);
  font-size: 11.5px;
  color: var(--muted);
  display: flex;
  align-items: center;
  gap: 8px;
}
.status-dot { width: 7px; height: 7px; border-radius: 50%; background: var(--emerald); flex-shrink: 0; }

/* Main Column */
.workspace { display: flex; flex-direction: column; min-width: 0; }
header.topbar {
  position: sticky;
  top: 0;
  z-index: 20;
  background: var(--bg);
  border-bottom: 1px solid var(--border);
  height: 58px;
  padding: 0 32px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}
.top-left { display: flex; align-items: center; gap: 12px; min-width: 0; }
.top-left h1 {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
  letter-spacing: -0.015em;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.top-meta { font-size: 12px; color: var(--muted); font-family: ui-monospace, monospace; white-space: nowrap; }
.top-actions { display: flex; align-items: center; gap: 10px; }
.btn {
  display: inline-flex;
  align-items: center;
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--ink);
  border-radius: 8px;
  padding: 6px 12px;
  font-size: 12.5px;
  font-weight: 500;
  cursor: pointer;
  text-decoration: none;
}
.btn:hover { border-color: var(--border-hover); background: var(--surface-hover); }
.btn-primary { background: var(--accent); color: var(--accent-fg); border-color: var(--accent); font-weight: 600; }
.btn-primary:hover { opacity: 0.9; background: var(--accent); }

.canvas {
  max-width: 1280px;
  width: 100%;
  margin: 0 auto;
  padding: 28px 32px 64px 32px;
  display: flex;
  flex-direction: column;
  gap: 24px;
}

/* 4 Calm KPI Tiles */
.kpi-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 16px; }
.kpi-tile {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 20px 22px;
}
.kpi-label { font-size: 12.5px; color: var(--muted); font-weight: 500; }
.kpi-row { display: flex; align-items: baseline; justify-content: space-between; margin-top: 10px; gap: 8px; }
.kpi-val { font-size: 30px; font-weight: 600; letter-spacing: -0.03em; font-variant-numeric: tabular-nums; }
.kpi-sub { font-size: 12px; color: var(--muted); font-variant-numeric: tabular-nums; }

/* Panels */
.panel {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 22px 24px;
}
.panel-hd {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 18px;
}
.panel-hd h2 { margin: 0; font-size: 14.5px; font-weight: 600; letter-spacing: -0.01em; }
.panel-meta { font-size: 12px; color: var(--muted); font-variant-numeric: tabular-nums; }
.grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }

/* Clean Borderless Rows (Competitors & Kits) */
.rows { display: flex; flex-direction: column; }
.row-item {
  display: grid;
  grid-template-columns: 1fr 70px 104px 52px 58px;
  align-items: center;
  gap: 12px;
  padding: 12px 0;
  border-bottom: 1px solid var(--border);
}
.row-item:first-child { padding-top: 0; }
.row-item:last-child { border-bottom: none; padding-bottom: 0; }
.row-id { display: flex; align-items: center; gap: 12px; min-width: 0; }
.row-id img { width: 32px; height: 32px; border-radius: 8px; object-fit: cover; cursor: pointer; flex-shrink: 0; }
.row-title { font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.row-muted { font-size: 12px; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.row-num { font-weight: 600; text-align: right; font-variant-numeric: tabular-nums; }

.dots { display: flex; gap: 4px; justify-content: flex-end; }
.dot { width: 10px; height: 10px; border-radius: 50%; border: 1px solid rgba(255, 255, 255, 0.16); display: inline-block; }

/* Domain References & Moodboard */
.ref-overview { display: flex; flex-wrap: wrap; gap: 14px; margin-bottom: 16px; }
.ref-overview img { max-height: 220px; max-width: 100%; border-radius: 9px; cursor: pointer; }
.ref-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(195px, 1fr)); gap: 14px; }
.ref-card {
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 10px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.ref-card img { width: 100%; height: 140px; object-fit: cover; border-radius: 7px; cursor: pointer; }
.ref-title { font-size: 12.5px; font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.ref-meta { font-size: 11px; color: var(--muted); display: flex; justify-content: space-between; font-family: ui-monospace, monospace; }

/* Kits & Domain Evidence */
.kits-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 12px; }
.kit-card {
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.kit-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
.kit-card a { color: var(--ink); text-decoration: none; font-weight: 500; font-size: 13px; }
.kit-card a:hover { text-decoration: underline; }
.kit-lic { font-size: 11px; color: var(--emerald); font-family: ui-monospace, monospace; }

.web-list { list-style: none; padding: 0; margin: 0; display: flex; flex-direction: column; }
.web-item { padding: 11px 0; border-bottom: 1px solid var(--border); font-size: 13px; }
.web-item:first-child { padding-top: 0; }
.web-item:last-child { border-bottom: none; padding-bottom: 0; }
.web-item a { color: var(--ink); text-decoration: none; font-weight: 500; }
.web-item a:hover { text-decoration: underline; }
.web-snippet { font-size: 12px; color: var(--muted); margin-top: 3px; }

/* Controls */
.controls { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; }
.controls select, .controls input {
  background: var(--surface);
  color: var(--ink);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 7px 12px;
  font-size: 13px;
}
.controls input { min-width: 220px; }
.controls select:focus, .controls input:focus { outline: 1px solid var(--ink-dim); }

/* Competitor Detail Cards */
.app-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 22px 24px;
  margin-bottom: 16px;
}
.app-head { display: flex; align-items: center; justify-content: space-between; gap: 16px; margin-bottom: 18px; }
.app-ident { display: flex; align-items: center; gap: 14px; min-width: 0; }
.app-ident img { width: 48px; height: 48px; border-radius: 11px; object-fit: cover; cursor: pointer; }
.app-title { margin: 0; font-size: 15.5px; font-weight: 600; }
.app-sub { font-size: 12.5px; color: var(--muted); margin-top: 2px; }
.app-score { font-size: 20px; font-weight: 600; font-variant-numeric: tabular-nums; }

.filmstrip { display: flex; gap: 12px; overflow-x: auto; padding-bottom: 8px; }
.frame-tile {
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: 9px;
  padding: 7px;
  flex-shrink: 0;
  width: 152px;
}
.frame-tile img { width: 100%; height: 120px; object-fit: cover; border-radius: 6px; cursor: pointer; display: block; }
.frame-meta {
  font-size: 11px;
  color: var(--muted);
  margin-top: 6px;
  display: flex;
  justify-content: space-between;
  font-family: ui-monospace, monospace;
}
.video-row { display: flex; flex-wrap: wrap; gap: 14px; margin-bottom: 14px; }
.video-row video { max-height: 240px; max-width: 440px; border-radius: 9px; background: #000; }
.video-row img.storyboard { max-height: 240px; border-radius: 9px; cursor: pointer; }
.gallery { display: flex; gap: 10px; overflow-x: auto; padding-bottom: 6px; margin-top: 14px; }
.gallery img { height: 200px; width: auto; border-radius: 8px; cursor: pointer; flex-shrink: 0; }
.links-row { display: flex; flex-wrap: wrap; gap: 16px; margin-top: 16px; font-size: 12.5px; }
.links-row a { color: var(--ink-dim); text-decoration: none; }
.links-row a:hover { color: var(--ink); text-decoration: underline; }

/* Lightbox */
.lightbox {
  position: fixed;
  inset: 0;
  background: rgba(6, 8, 12, 0.92);
  display: none;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  z-index: 9999;
  padding: 24px;
}
.lightbox.open { display: flex; }
.lightbox img { max-width: 94vw; max-height: 85vh; border-radius: 10px; }
.lightbox-caption { color: #cbd5e1; margin-top: 12px; font-size: 13px; }

/* Low-Evidence Banner & Spike Questions */
.alert-banner {
  background: rgba(245, 158, 11, 0.08);
  border: 1px solid rgba(245, 158, 11, 0.28);
  border-radius: var(--radius);
  padding: 14px 18px;
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
}
.alert-banner-title { font-size: 13px; font-weight: 600; color: var(--amber); margin-bottom: 3px; }
.alert-banner-body { font-size: 12.5px; color: var(--ink-dim); }
.spike-list { list-style: none; padding: 0; margin: 0; display: flex; flex-direction: column; gap: 8px; }
.spike-item {
  font-size: 13px;
  color: var(--ink);
  padding: 8px 12px;
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: 8px;
}
.spike-id { font-family: ui-monospace, monospace; font-size: 11px; color: var(--muted); margin-right: 8px; }

/* Pin Micro-Buttons */
.pin-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  background: transparent;
  color: var(--muted);
  border: 1px solid var(--border);
  border-radius: 6px;
  padding: 2px 7px;
  font-size: 11px;
  font-weight: 500;
  cursor: pointer;
  font-family: inherit;
}
.pin-btn:hover { color: var(--ink); border-color: var(--border-hover); background: var(--surface-hover); }
.pin-btn.pinned { color: var(--emerald); border-color: rgba(16, 185, 129, 0.4); background: rgba(16, 185, 129, 0.08); }
.app-head-right { display: flex; align-items: center; gap: 10px; }
.ref-foot { display: flex; justify-content: space-between; align-items: center; gap: 6px; }
.kit-foot { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-top: 4px; }

/* Slide-Over Agent Notes Drawer */
.drawer-backdrop {
  position: fixed;
  inset: 0;
  background: rgba(6, 8, 12, 0.56);
  z-index: 900;
  display: none;
}
.drawer-backdrop.open { display: block; }
.notes-drawer {
  position: fixed;
  top: 0;
  right: 0;
  width: 400px;
  max-width: 92vw;
  height: 100vh;
  background: var(--rail);
  border-left: 1px solid var(--border);
  z-index: 950;
  display: flex;
  flex-direction: column;
  transform: translateX(100%);
  transition: transform 0.18s ease-out;
}
.notes-drawer.open { transform: translateX(0); }
.drawer-hd {
  padding: 16px 20px;
  border-bottom: 1px solid var(--border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}
.drawer-hd h2 { margin: 0; font-size: 14.5px; font-weight: 600; }
.drawer-body {
  flex: 1;
  overflow-y: auto;
  padding: 16px 20px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.drawer-label { font-size: 11.5px; font-weight: 500; color: var(--muted); margin-bottom: 6px; display: block; }
.drawer-textarea {
  width: 100%;
  min-height: 70px;
  background: var(--surface);
  color: var(--ink);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 9px 11px;
  font-size: 12.5px;
  font-family: inherit;
  resize: vertical;
}
.drawer-textarea:focus { outline: 1px solid var(--ink-dim); }
.notes-list { display: flex; flex-direction: column; gap: 10px; }
.notes-empty { font-size: 12.5px; color: var(--muted); padding: 14px; border: 1px dashed var(--border); border-radius: 9px; text-align: center; }
.note-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 9px;
  padding: 11px 12px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.note-card-hd { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.note-card-title { font-size: 12.5px; font-weight: 500; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.note-ev { font-size: 10.5px; font-family: ui-monospace, monospace; color: var(--emerald); }
.note-card-controls { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.note-select {
  background: var(--bg);
  color: var(--ink);
  border: 1px solid var(--border);
  border-radius: 6px;
  padding: 3px 8px;
  font-size: 11.5px;
  font-family: inherit;
}
.note-remove {
  background: transparent;
  border: none;
  color: var(--muted);
  font-size: 11.5px;
  cursor: pointer;
  padding: 2px 6px;
}
.note-remove:hover { color: var(--rose); }
.drawer-foot {
  padding: 14px 20px;
  border-top: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.drawer-actions { display: flex; flex-wrap: wrap; gap: 8px; }
.drawer-status { font-size: 11.5px; color: var(--emerald); min-height: 16px; }

@media (max-width: 960px) {
  .shell { grid-template-columns: 1fr; }
  aside.rail { position: static; height: auto; border-right: none; border-bottom: 1px solid var(--border); }
  .kpi-grid { grid-template-columns: repeat(2, 1fr); }
  .grid-2 { grid-template-columns: 1fr; }
}
"""

_DASHBOARD_JS = """/* App Teardown Workbench - Minimalist safe DOM renderer (createElement and textContent only) */
(function () {
  "use strict";

  function el(tag, attrs, text) {
    var node = document.createElement(tag);
    if (attrs) {
      Object.keys(attrs).forEach(function (k) {
        if (k === "class") {
          node.className = attrs[k];
        } else if (k === "style" && typeof attrs[k] === "object") {
          Object.assign(node.style, attrs[k]);
        } else if (attrs[k] !== undefined && attrs[k] !== null) {
          node.setAttribute(k, String(attrs[k]));
        }
      });
    }
    if (text !== undefined && text !== null) {
      node.textContent = String(text);
    }
    return node;
  }

  function safeRelUrl(path) {
    if (!path || typeof path !== "string") return "";
    if (path.indexOf("..") !== -1 || /^[a-zA-Z]+:/.test(path)) return "";
    return path;
  }

  function safeExternalUrl(url) {
    if (!url || typeof url !== "string") return "";
    if (url.indexOf("https://") === 0 || url.indexOf("http://") === 0) return url;
    return "";
  }

  var dataNode = document.getElementById("teardown-data");
  if (!dataNode) return;
  var runData = JSON.parse(dataNode.textContent || "{}");
  var comps = Array.isArray(runData.competitors) ? runData.competitors : [];
  var ca = runData.cross_analysis || {};
  var brief = runData.idea_brief || null;
  var domainEv = Array.isArray(runData.domain_evidence) ? runData.domain_evidence : [];
  var domainRefs = Array.isArray(runData.domain_references) ? runData.domain_references : [];
  var freeKits = Array.isArray(runData.free_asset_kits) ? runData.free_asset_kits : [];
  var spikeQuestions = Array.isArray(runData.spike_questions) ? runData.spike_questions : [];
  var confidence = (ca && ca.evidence_confidence) ? ca.evidence_confidence : null;

  // Local Pin & Notes State (non-sensitive local research notes only, no auth/PII)
  var storageKey = "app_teardown_notes_v1::" + String(runData.run_id || runData.campaign_name || "default");
  var initialNotes = (runData._initial_user_notes && typeof runData._initial_user_notes === "object")
    ? runData._initial_user_notes
    : { general_note: "", notes: [] };
  var notesState = {
    general_note: String(initialNotes.general_note || "").slice(0, 2000),
    notes: Array.isArray(initialNotes.notes) ? initialNotes.notes.slice(0, 200) : []
  };
  try {
    var savedRaw = window.localStorage ? window.localStorage.getItem(storageKey) : null;
    if (savedRaw) {
      var parsed = JSON.parse(savedRaw);
      if (parsed && typeof parsed === "object") {
        notesState.general_note = String(parsed.general_note || notesState.general_note || "").slice(0, 2000);
        if (Array.isArray(parsed.notes)) {
          notesState.notes = parsed.notes.slice(0, 200);
        }
      }
    }
  } catch (e) {
    // Ignore storage access errors under strict file:// policies
  }

  function persistNotes() {
    try {
      if (window.localStorage) {
        window.localStorage.setItem(storageKey, JSON.stringify(notesState));
      }
    } catch (e) {
      // Ignore storage quota / privacy mode errors
    }
    syncNoteBadges();
  }

  function findNoteById(id) {
    for (var i = 0; i < notesState.notes.length; i++) {
      if (notesState.notes[i] && notesState.notes[i].id === id) return notesState.notes[i];
    }
    return null;
  }

  var drawerEl = document.getElementById("notes-drawer");
  var backdropEl = document.getElementById("drawer-backdrop");
  var notesListEl = document.getElementById("notes-list");
  var generalNoteInput = document.getElementById("general-note-input");
  var drawerStatusEl = document.getElementById("drawer-status");
  var notesToggleBtn = document.getElementById("notes-toggle");
  var navCountNotes = document.getElementById("nav-count-notes");
  var railNotesBtn = document.getElementById("rail-notes-btn");
  var drawerCloseBtn = document.getElementById("drawer-close");
  var copyBriefBtn = document.getElementById("copy-brief-btn");
  var exportNotesBtn = document.getElementById("export-notes-btn");
  var clearNotesBtn = document.getElementById("clear-notes-btn");
  var statusTimer = null;
  var clearArmTimer = null;
  var clearArmed = false;

  function showDrawerStatus(msg) {
    if (!drawerStatusEl) return;
    drawerStatusEl.textContent = msg;
    if (statusTimer) clearTimeout(statusTimer);
    statusTimer = setTimeout(function () {
      if (drawerStatusEl) drawerStatusEl.textContent = "";
    }, 3000);
  }

  function syncNoteBadges() {
    var cnt = notesState.notes.length;
    if (notesToggleBtn) notesToggleBtn.textContent = "Notes (" + cnt + ")";
    if (navCountNotes) navCountNotes.textContent = String(cnt);
    var btns = document.querySelectorAll(".pin-btn");
    for (var i = 0; i < btns.length; i++) {
      var bid = btns[i].getAttribute("data-pin-id");
      var pinned = Boolean(bid && findNoteById(bid));
      btns[i].classList.toggle("pinned", pinned);
      btns[i].textContent = pinned ? "Pinned" : "+ Pin";
    }
  }

  function openNotesDrawer(focusId) {
    if (!drawerEl || !backdropEl) return;
    renderNotesDrawer(focusId);
    drawerEl.classList.add("open");
    drawerEl.setAttribute("aria-hidden", "false");
    backdropEl.classList.add("open");
  }

  function closeNotesDrawer() {
    if (!drawerEl || !backdropEl) return;
    drawerEl.classList.remove("open");
    drawerEl.setAttribute("aria-hidden", "true");
    backdropEl.classList.remove("open");
  }

  function pinItem(item) {
    var existing = findNoteById(item.id);
    if (!existing) {
      notesState.notes.unshift({
        id: String(item.id).slice(0, 64),
        evidence_id: String(item.evidence_id || "").slice(0, 48),
        target_type: String(item.target_type || "general"),
        label: String(item.label || "").slice(0, 160),
        decision: "adopt",
        note: "",
        updated_at: new Date().toISOString()
      });
      persistNotes();
    }
    openNotesDrawer(item.id);
  }

  function makePinBtn(item) {
    var pinned = Boolean(findNoteById(item.id));
    var b = el("button", {
      type: "button",
      class: pinned ? "pin-btn pinned" : "pin-btn",
      "data-pin-id": item.id
    }, pinned ? "Pinned" : "+ Pin");
    b.addEventListener("click", function (ev) {
      ev.stopPropagation();
      pinItem(item);
    });
    return b;
  }

  function renderNotesDrawer(focusId) {
    if (!notesListEl) return;
    if (generalNoteInput && generalNoteInput.value !== notesState.general_note) {
      generalNoteInput.value = notesState.general_note;
    }
    notesListEl.replaceChildren();
    if (notesState.notes.length === 0) {
      notesListEl.appendChild(el("div", { class: "notes-empty" },
        "Pin any competitor, keyframe, subject photo, or free kit to capture your own notes and export them to your AI agent."
      ));
      syncNoteBadges();
      return;
    }
    var focusTa = null;
    notesState.notes.forEach(function (entry) {
      var card = el("div", { class: "note-card" });
      var hd = el("div", { class: "note-card-hd" });
      hd.appendChild(el("span", { class: "note-card-title", title: entry.label || entry.id }, entry.label || entry.id));
      if (entry.evidence_id) {
        hd.appendChild(el("span", { class: "note-ev" }, entry.evidence_id));
      }
      card.appendChild(hd);

      var ctrl = el("div", { class: "note-card-controls" });
      var sel = el("select", { class: "note-select", "aria-label": "Decision" });
      [["adopt", "Adopt"], ["avoid", "Avoid"], ["question", "Question"], ["idea", "Idea"], ["note", "Note"]].forEach(function (opt) {
        var o = el("option", { value: opt[0] }, opt[1]);
        if (entry.decision === opt[0]) o.selected = true;
        sel.appendChild(o);
      });
      sel.addEventListener("change", function () {
        entry.decision = sel.value;
        entry.updated_at = new Date().toISOString();
        persistNotes();
      });
      ctrl.appendChild(sel);

      var rm = el("button", { type: "button", class: "note-remove" }, "Remove");
      rm.addEventListener("click", function () {
        notesState.notes = notesState.notes.filter(function (n) { return n.id !== entry.id; });
        persistNotes();
        renderNotesDrawer();
      });
      ctrl.appendChild(rm);
      card.appendChild(ctrl);

      var ta = el("textarea", {
        class: "drawer-textarea",
        rows: "2",
        maxlength: "1000",
        placeholder: "Write what to adopt, avoid, or test..."
      });
      ta.value = entry.note || "";
      ta.addEventListener("input", function () {
        entry.note = ta.value.slice(0, 1000);
        entry.updated_at = new Date().toISOString();
        persistNotes();
      });
      if (focusId && entry.id === focusId) focusTa = ta;
      card.appendChild(ta);
      notesListEl.appendChild(card);
    });
    syncNoteBadges();
    if (focusTa) {
      setTimeout(function () { focusTa.focus(); }, 40);
    }
  }

  function buildAgentBriefMarkdown() {
    var lines = [
      "# Human Steering Notes (" + (runData.campaign_name || runData.run_id || "teardown") + ")",
      "- Tech Stack: " + (brief && brief.selected_tech ? brief.selected_tech : "unspecified"),
      "- Workflow Mode: " + (runData.workflow_mode || "standard"),
      "- Evidence Confidence: " + (confidence ? String(confidence.level || "medium").toUpperCase() : "MEDIUM"),
      ""
    ];
    if (notesState.general_note.trim()) {
      lines.push("## Overall Direction");
      lines.push(notesState.general_note.trim());
      lines.push("");
    }
    lines.push("## Pinned Findings (" + notesState.notes.length + ")");
    if (notesState.notes.length === 0) {
      lines.push("- No pinned items yet.");
    } else {
      notesState.notes.forEach(function (n) {
        var ev = n.evidence_id ? "[" + n.evidence_id + "] " : "";
        var dec = String(n.decision || "note").toUpperCase();
        lines.push("- **[" + dec + "]** " + ev + (n.label || n.id) + ": " + (n.note || "(pinned for reference)"));
      });
    }
    return lines.join("\\n");
  }

  if (generalNoteInput) {
    generalNoteInput.value = notesState.general_note;
    generalNoteInput.addEventListener("input", function () {
      notesState.general_note = generalNoteInput.value.slice(0, 2000);
      persistNotes();
    });
  }
  if (notesToggleBtn) notesToggleBtn.addEventListener("click", function () { openNotesDrawer(); });
  if (railNotesBtn) railNotesBtn.addEventListener("click", function () { openNotesDrawer(); });
  if (drawerCloseBtn) drawerCloseBtn.addEventListener("click", closeNotesDrawer);
  if (backdropEl) backdropEl.addEventListener("click", closeNotesDrawer);
  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape") closeNotesDrawer();
  });

  if (copyBriefBtn) {
    copyBriefBtn.addEventListener("click", function () {
      var md = buildAgentBriefMarkdown();
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(md).then(function () {
          showDrawerStatus("Copied Markdown brief for your AI agent.");
        }, function () {
          showDrawerStatus("Clipboard blocked; use Export user_notes.json instead.");
        });
      } else {
        var tmp = el("textarea", { class: "sr-copy-buf" });
        tmp.value = md;
        document.body.appendChild(tmp);
        tmp.select();
        try {
          document.execCommand("copy");
          showDrawerStatus("Copied Markdown brief for your AI agent.");
        } catch (e) {
          showDrawerStatus("Copy unavailable; use Export user_notes.json.");
        }
        document.body.removeChild(tmp);
      }
    });
  }

  if (exportNotesBtn) {
    exportNotesBtn.addEventListener("click", function () {
      var payload = {
        schema_version: "1.4.0",
        run_id: runData.run_id || "",
        exported_at: new Date().toISOString(),
        general_note: notesState.general_note,
        notes: notesState.notes
      };
      try {
        var blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json;charset=utf-8" });
        var url = URL.createObjectURL(blob);
        var a = el("a", { href: url, download: "user_notes.json" });
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
        showDrawerStatus("Downloaded user_notes.json (run rebuild --notes-file to merge).");
      } catch (e) {
        showDrawerStatus("Download failed in this browser context.");
      }
    });
  }

  if (clearNotesBtn) {
    clearNotesBtn.addEventListener("click", function () {
      if (!clearArmed) {
        clearArmed = true;
        clearNotesBtn.textContent = "Confirm clear?";
        if (clearArmTimer) clearTimeout(clearArmTimer);
        clearArmTimer = setTimeout(function () {
          clearArmed = false;
          clearNotesBtn.textContent = "Clear";
        }, 4000);
        return;
      }
      clearArmed = false;
      if (clearArmTimer) clearTimeout(clearArmTimer);
      clearNotesBtn.textContent = "Clear";
      notesState = { general_note: "", notes: [] };
      if (generalNoteInput) generalNoteInput.value = "";
      persistNotes();
      renderNotesDrawer();
      showDrawerStatus("Cleared local notes for this campaign.");
    });
  }

  // Theme Toggle (Dark default -> optional Light)
  var themeToggle = document.getElementById("theme-toggle");
  if (themeToggle) {
    themeToggle.addEventListener("click", function () {
      var isLight = document.body.classList.toggle("light");
      themeToggle.textContent = isLight ? "Dark" : "Light";
    });
  }

  // Lightbox
  var lightbox = document.getElementById("lightbox");
  var lightboxImg = document.getElementById("lightbox-img");
  var lightboxCaption = document.getElementById("lightbox-caption");
  function openLightbox(src, caption) {
    if (!src) return;
    lightboxImg.setAttribute("src", src);
    lightboxImg.setAttribute("alt", caption || "Preview");
    lightboxCaption.textContent = caption || "";
    lightbox.classList.add("open");
  }
  lightbox.addEventListener("click", function () {
    lightbox.classList.remove("open");
    lightboxImg.removeAttribute("src");
  });

  // Header & Sidebar Counters
  document.getElementById("hero-title").textContent = runData.campaign_name || runData.query || "Teardown";
  document.getElementById("top-meta").textContent =
    (brief && brief.selected_tech ? brief.selected_tech.toUpperCase() + " · " : "") +
    String(runData.country || "us").toUpperCase() + "/" + String(runData.lang || "en").toUpperCase() +
    (runData.official_only ? " · official" : "");

  var cntComps = document.getElementById("nav-count-comps");
  var cntRefs = document.getElementById("nav-count-refs");
  var cntKits = document.getElementById("nav-count-kits");
  if (cntComps) cntComps.textContent = String(comps.length);
  if (cntRefs) cntRefs.textContent = String(domainRefs.length);
  if (cntKits) cntKits.textContent = String(freeKits.length);

  var railStatus = document.getElementById("rail-status");
  if (railStatus) {
    railStatus.textContent = runData.official_only ? "Official APIs only" : "Local MCP ready";
  }

  // 4 Calm KPI Tiles
  var kpiGrid = document.getElementById("kpi-grid");
  var evConfSub = confidence && confidence.is_low_evidence
    ? "LOW_EVIDENCE"
    : (freeKits.length + " kits");
  [
    ["Competitors", String(ca.total_competitors || comps.length), String(ca.dominant_monetization || "-")],
    ["Keyframes", String(ca.total_gameplay_frames || 0), "SCN / TIM"],
    ["Subject Refs", String(domainRefs.length), domainEv.length + " sources"],
    ["Evidence Score", String(ca.avg_evidence_score || 0), evConfSub]
  ].forEach(function (item) {
    var tile = el("div", { class: "kpi-tile" });
    tile.appendChild(el("div", { class: "kpi-label" }, item[0]));
    var row = el("div", { class: "kpi-row" });
    row.appendChild(el("div", { class: "kpi-val" }, item[1]));
    row.appendChild(el("div", { class: "kpi-sub" }, item[2]));
    tile.appendChild(row);
    kpiGrid.appendChild(tile);
  });

  // Low-Evidence Banner (only shown when evidence is thin)
  var lowEvBanner = document.getElementById("low-evidence-banner");
  if (lowEvBanner && confidence && confidence.is_low_evidence) {
    lowEvBanner.classList.remove("hidden");
    var leftBox = el("div");
    leftBox.appendChild(el("div", { class: "alert-banner-title" }, "Thin Evidence Mode (LOW_EVIDENCE)"));
    var reasonsText = Array.isArray(confidence.reasons) && confidence.reasons.length
      ? confidence.reasons.join(", ")
      : "limited competitor or video evidence";
    leftBox.appendChild(el("div", { class: "alert-banner-body" },
      "Missing signals: " + reasonsText + ". Scope the Prototype Gate to a small 1-2 assumption spike, add your own notes, or run extract-video on a local clip."
    ));
    lowEvBanner.appendChild(leftBox);
    var addNoteBtn = el("button", { type: "button", class: "btn" }, "Add Notes");
    addNoteBtn.addEventListener("click", function () { openNotesDrawer(); });
    lowEvBanner.appendChild(addNoteBtn);
  }

  // Spike-First Questions Panel (only shown when --questions were passed)
  var spikePanel = document.getElementById("spike-questions-panel");
  var spikeList = document.getElementById("spike-questions-list");
  if (spikePanel && spikeList && spikeQuestions.length > 0) {
    spikePanel.classList.remove("hidden");
    spikeQuestions.forEach(function (q, idx) {
      var li = el("li", { class: "spike-item" });
      li.appendChild(el("span", { class: "spike-id" }, "Q" + (idx + 1)));
      li.appendChild(el("span", null, q));
      spikeList.appendChild(li);
    });
  }

  // Brief / Reports Links (PROTOTIP_VE_TAM_SURUM_PLANI.md)
  var briefPanel = document.getElementById("idea-panel");
  var briefLinks = document.getElementById("idea-links");
  if (brief && briefPanel && briefLinks) {
    briefPanel.classList.remove("hidden");
    [
      "agent_handoff.json",
      "TASARIM_BLUEPRINT.md",
      "PROTOTIP_VE_TAM_SURUM_PLANI.md",
      "DOMAIN_ARASTIRMASI.md",
      "FREE_ASSET_VE_KIT_REHBERI.md",
      "GENEL_TEARDOWN_RAPORU.md"
    ].forEach(function (doc) {
      briefLinks.appendChild(el("a", { href: doc }, doc));
    });
  }

  // Borderless Competitor Rows
  var compRows = document.getElementById("matrix-rows");
  var matrixPanel = document.getElementById("matrix-panel");
  if (comps.length > 0 && compRows && matrixPanel) {
    matrixPanel.classList.remove("hidden");
    comps.forEach(function (comp) {
      var sig = comp.signals || {};
      var row = el("div", { class: "row-item" });
      var idBox = el("div", { class: "row-id" });
      var iconRel = comp.icon_asset && comp.icon_asset.local_path
        ? safeRelUrl("apps/" + comp.folder_name + "/" + comp.icon_asset.local_path)
        : "";
      if (iconRel) {
        var im = el("img", { src: iconRel, alt: comp.title, loading: "lazy" });
        im.addEventListener("click", function () { openLightbox(iconRel, comp.title); });
        idBox.appendChild(im);
      }
      idBox.appendChild(el("span", { class: "row-title" }, comp.title));
      row.appendChild(idBox);

      row.appendChild(el("span", { class: "row-muted" }, comp.store === "apple_app_store" ? "iOS" : "Play"));
      row.appendChild(el("span", { class: "row-muted" }, sig.monetization_model || "-"));
      row.appendChild(el("span", { class: "row-num" }, String(sig.evidence_score || 0)));

      var dots = el("div", { class: "dots" });
      (comp.combined_palette || []).slice(0, 3).forEach(function (sw) {
        if (sw && /^#[0-9A-Fa-f]{6}$/.test(sw.hex)) {
          dots.appendChild(el("span", { class: "dot", title: sw.hex, style: { backgroundColor: sw.hex } }));
        }
      });
      row.appendChild(dots);
      compRows.appendChild(row);
    });
  }

  // Domain Visual References
  var domainRefsPanel = document.getElementById("domain-refs-panel");
  var domainRefsOverview = document.getElementById("domain-refs-overview");
  var domainRefsGrid = document.getElementById("domain-refs-grid");
  var refCatFilter = document.getElementById("ref-cat-filter");
  function renderDomainRefs() {
    domainRefsGrid.replaceChildren();
    var cVal = refCatFilter.value;
    domainRefs.filter(function (r) {
      return r.downloaded && r.local_path && (cVal === "all" || r.category === cVal);
    }).forEach(function (r) {
      var rel = safeRelUrl(r.local_path);
      if (!rel) return;
      var card = el("div", { class: "ref-card" });
      var img = el("img", { src: rel, alt: r.subject_label || r.title || "Reference", loading: "lazy" });
      img.addEventListener("click", function () { openLightbox(rel, r.evidence_id + " · " + (r.subject_label || r.title || "")); });
      card.appendChild(img);
      card.appendChild(el("div", { class: "ref-title" }, r.subject_label || r.title));
      var meta = el("div", { class: "ref-foot" });
      var metaLeft = el("div", { class: "ref-meta" });
      metaLeft.appendChild(el("span", null, r.evidence_id + " · " + r.category));
      meta.appendChild(metaLeft);
      meta.appendChild(makePinBtn({
        id: "ref:" + (r.evidence_id || r.local_path),
        evidence_id: r.evidence_id || "",
        target_type: "domain_ref",
        label: r.subject_label || r.title || "Subject Reference"
      }));
      card.appendChild(meta);
      domainRefsGrid.appendChild(card);
    });
  }
  if (domainRefs.length > 0) {
    domainRefsPanel.classList.remove("hidden");
    var sheetRel = safeRelUrl(runData.domain_reference_sheet_path || "");
    if (sheetRel) {
      var shImg = el("img", { src: sheetRel, alt: "Reference Moodboard", loading: "lazy" });
      shImg.addEventListener("click", function () { openLightbox(sheetRel, "Subject Reference Sheet"); });
      domainRefsOverview.appendChild(shImg);
    }
    var domPalRel = safeRelUrl(runData.domain_palette_card_path || "");
    if (domPalRel) {
      var dpImg = el("img", { src: domPalRel, alt: "Subject Palette", loading: "lazy" });
      dpImg.addEventListener("click", function () { openLightbox(domPalRel, "Real-World Subject Palette"); });
      domainRefsOverview.appendChild(dpImg);
    }
    refCatFilter.addEventListener("change", renderDomainRefs);
    renderDomainRefs();
  }

  // Domain Text Evidence
  var domainPanel = document.getElementById("domain-panel");
  var domainList = document.getElementById("domain-list");
  if (domainEv.length > 0) {
    domainPanel.classList.remove("hidden");
    domainEv.forEach(function (d) {
      var li = el("li", { class: "web-item" });
      var u = safeExternalUrl(d.url);
      if (u) li.appendChild(el("a", { href: u, target: "_blank", rel: "noopener noreferrer" }, d.evidence_id + " · " + (d.title || d.domain)));
      else li.appendChild(el("span", null, d.evidence_id + " · " + (d.title || d.domain)));
      if (d.snippet) li.appendChild(el("div", { class: "web-snippet" }, d.snippet));
      domainList.appendChild(li);
    });
  }

  // Free Asset Kits
  var kitsPanel = document.getElementById("kits-panel");
  var kitsGrid = document.getElementById("kits-grid");
  var kitCatFilter = document.getElementById("kit-cat-filter");
  function renderKits() {
    kitsGrid.replaceChildren();
    var cVal = kitCatFilter.value;
    freeKits.filter(function (k) { return cVal === "all" || k.category === cVal; }).forEach(function (k) {
      var card = el("div", { class: "kit-card" });
      var hd = el("div", { class: "kit-head" });
      var u = safeExternalUrl(k.url);
      if (u) hd.appendChild(el("a", { href: u, target: "_blank", rel: "noopener noreferrer" }, k.name + " ↗"));
      else hd.appendChild(el("span", null, k.name));
      hd.appendChild(el("span", { class: "kit-lic" }, k.license || "Free"));
      card.appendChild(hd);
      if (k.usage_note) card.appendChild(el("div", { class: "web-snippet" }, k.usage_note));
      var kfoot = el("div", { class: "kit-foot" });
      kfoot.appendChild(el("span", { class: "ref-meta" }, k.evidence_id || k.category));
      kfoot.appendChild(makePinBtn({
        id: "kit:" + (k.evidence_id || k.name),
        evidence_id: k.evidence_id || "",
        target_type: "free_kit",
        label: k.name + " (" + (k.license || "Free") + ")"
      }));
      card.appendChild(kfoot);
      kitsGrid.appendChild(card);
    });
  }
  if (freeKits.length > 0) {
    kitsPanel.classList.remove("hidden");
    kitCatFilter.addEventListener("change", renderKits);
    renderKits();
  }

  // Filterable Competitor Detail Cards
  var storeFilter = document.getElementById("store-filter");
  var sortBy = document.getElementById("sort-by");
  var searchBox = document.getElementById("search-box");
  var container = document.getElementById("apps-container");

  function render() {
    container.replaceChildren();
    var sVal = storeFilter.value;
    var sortVal = sortBy.value;
    var q = (searchBox.value || "").toLowerCase().trim();

    var list = comps.filter(function (c) {
      if (sVal !== "all" && c.store !== sVal) return false;
      if (q && (c.title + " " + c.developer + " " + c.category).toLowerCase().indexOf(q) === -1) return false;
      return true;
    });
    list.sort(function (a, b) {
      if (sortVal === "evidence") return ((b.signals && b.signals.evidence_score) || 0) - ((a.signals && a.signals.evidence_score) || 0);
      if (sortVal === "rating") return (b.rating || 0) - (a.rating || 0);
      return ((b.signals && b.signals.popularity_score) || 0) - ((a.signals && a.signals.popularity_score) || 0);
    });

    list.forEach(function (comp) {
      var sig = comp.signals || {};
      var card = el("article", { class: "app-card" });
      var head = el("div", { class: "app-head" });
      var ident = el("div", { class: "app-ident" });
      var iconRel = comp.icon_asset && comp.icon_asset.local_path
        ? safeRelUrl("apps/" + comp.folder_name + "/" + comp.icon_asset.local_path)
        : "";
      if (iconRel) {
        var iconImg = el("img", { src: iconRel, alt: comp.title, loading: "lazy" });
        iconImg.addEventListener("click", function () { openLightbox(iconRel, comp.title); });
        ident.appendChild(iconImg);
      }
      var info = el("div");
      info.appendChild(el("h3", { class: "app-title" }, comp.title));
      info.appendChild(el("div", { class: "app-sub" },
        (comp.store === "apple_app_store" ? "App Store" : "Google Play") + " · " +
        (sig.monetization_model || "-") + " · " + (comp.rating || 0) + " ★"
      ));
      ident.appendChild(info);
      head.appendChild(ident);
      var hRight = el("div", { class: "app-head-right" });
      hRight.appendChild(makePinBtn({
        id: "comp:" + comp.folder_name,
        evidence_id: "EV-STORE-01",
        target_type: "competitor",
        label: comp.title + " (" + (comp.store === "apple_app_store" ? "iOS" : "Play") + ")"
      }));
      hRight.appendChild(el("div", { class: "app-score" }, String(sig.evidence_score || 0)));
      head.appendChild(hRight);
      card.appendChild(head);

      (comp.youtube_videos || []).forEach(function (vid, vIdx) {
        var vrow = el("div", { class: "video-row" });
        if (vid.downloaded && vid.local_path) {
          var vRel = safeRelUrl("apps/" + comp.folder_name + "/" + vid.local_path);
          if (vRel) vrow.appendChild(el("video", { controls: "controls", preload: "metadata", src: vRel }));
        }
        (vid.storyboard_paths || []).forEach(function (sb) {
          var sbRel = safeRelUrl("apps/" + comp.folder_name + "/" + sb);
          if (sbRel) {
            var sbImg = el("img", { class: "storyboard", src: sbRel, alt: "Storyboard", loading: "lazy" });
            sbImg.addEventListener("click", function () { openLightbox(sbRel, comp.title + " Storyboard"); });
            vrow.appendChild(sbImg);
          }
        });
        if (vrow.childNodes.length > 0) card.appendChild(vrow);

        var frames = vid.frames || [];
        if (frames.length > 0) {
          var strip = el("div", { class: "filmstrip" });
          var vidNum = String(vIdx + 1).padStart(2, "0");
          frames.forEach(function (kf) {
            var fRel = safeRelUrl("apps/" + comp.folder_name + "/" + kf.local_path);
            if (!fRel) return;
            var kfEvId = "EV-FRAME-" + vidNum + "-" + String(kf.index).padStart(2, "0");
            var tile = el("div", { class: "frame-tile" });
            var fimg = el("img", { src: fRel, alt: "Frame " + kf.index, loading: "lazy" });
            fimg.addEventListener("click", function () { openLightbox(fRel, comp.title + " · " + kfEvId + " @" + kf.timestamp_label); });
            tile.appendChild(fimg);
            var fmeta = el("div", { class: "frame-meta" });
            fmeta.appendChild(el("span", null, kf.timestamp_label + " · " + (kf.source === "scene_change" ? "SCN" : "TIM")));
            fmeta.appendChild(makePinBtn({
              id: "kf:" + comp.folder_name + ":" + kfEvId,
              evidence_id: kfEvId,
              target_type: "keyframe",
              label: comp.title + " @" + kf.timestamp_label
            }));
            tile.appendChild(fmeta);
            strip.appendChild(tile);
          });
          card.appendChild(strip);
        }
      });

      var shots = (comp.screenshots || []).filter(function (s) { return s.downloaded && s.local_path; });
      if (shots.length > 0) {
        var gal = el("div", { class: "gallery" });
        shots.forEach(function (s, idx) {
          var sRel = safeRelUrl("apps/" + comp.folder_name + "/" + s.local_path);
          if (!sRel) return;
          var simg = el("img", { src: sRel, alt: comp.title + " #" + (idx + 1), loading: "lazy" });
          simg.addEventListener("click", function () { openLightbox(sRel, comp.title + " #" + (idx + 1)); });
          gal.appendChild(simg);
        });
        card.appendChild(gal);
      }

      var links = el("div", { class: "links-row" });
      links.appendChild(el("a", { href: safeRelUrl("apps/" + comp.folder_name + "/teardown_report.md") }, "teardown_report.md"));
      links.appendChild(el("a", { href: safeRelUrl("apps/" + comp.folder_name + "/evidence.json") }, "evidence.json"));
      links.appendChild(el("a", { href: safeRelUrl("apps/" + comp.folder_name + "/web_research.md") }, "web_research.md"));
      var storeExt = safeExternalUrl(comp.store_url);
      if (storeExt) links.appendChild(el("a", { href: storeExt, target: "_blank", rel: "noopener noreferrer" }, "Store ↗"));
      card.appendChild(links);

      container.appendChild(card);
    });
  }

  storeFilter.addEventListener("change", render);
  sortBy.addEventListener("change", render);
  searchBox.addEventListener("input", render);
  render();
  syncNoteBadges();
})();
"""


def write_dashboard(run: TeardownRun, run_dir: Path) -> Path:
    """Write self-contained dashboard.html, dashboard.css, and dashboard.js inside run_dir."""
    css_path = safe_join(run_dir, "dashboard.css")
    js_path = safe_join(run_dir, "dashboard.js")
    html_path = safe_join(run_dir, "dashboard.html")

    css_path.write_text(_DASHBOARD_CSS, encoding="utf-8")
    js_path.write_text(_DASHBOARD_JS, encoding="utf-8")

    payload = run.to_dict()
    payload["_initial_user_notes"] = load_user_notes(run_dir)
    safe_payload = _safe_json_for_script_tag(payload)
    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta http-equiv="Content-Security-Policy" content="default-src 'self'; img-src 'self' data:; media-src 'self'; style-src 'self'; script-src 'self'; object-src 'none'; base-uri 'none';">
  <title>App Teardown Workbench</title>
  <link rel="stylesheet" href="dashboard.css">
</head>
<body>
  <div class="shell">
    <aside class="rail">
      <div class="brand">
        <div class="brand-mark">AT</div>
        <div class="brand-name">App Teardown</div>
      </div>

      <div>
        <div class="rail-label">Workspace</div>
        <ul class="rail-nav">
          <li><a class="rail-link active" href="#overview"><span>Overview</span></a></li>
          <li><a class="rail-link" href="#matrix-panel"><span>Competitors</span><span class="rail-cnt" id="nav-count-comps">0</span></a></li>
          <li><a class="rail-link" href="#domain-refs-panel"><span>Subject Refs</span><span class="rail-cnt" id="nav-count-refs">0</span></a></li>
          <li><a class="rail-link" href="#kits-panel"><span>Free Kits</span><span class="rail-cnt" id="nav-count-kits">0</span></a></li>
          <li><a class="rail-link" href="#competitors-section"><span>Keyframes</span></a></li>
          <li><button type="button" class="rail-link" id="rail-notes-btn"><span>Pinned Notes</span><span class="rail-cnt" id="nav-count-notes">0</span></button></li>
        </ul>
      </div>

      <div>
        <div class="rail-label">Reports</div>
        <ul class="rail-nav">
          <li><a class="rail-link" href="agent_handoff.json"><span>Agent Handoff</span></a></li>
          <li><a class="rail-link" href="GENEL_TEARDOWN_RAPORU.md"><span>Teardown</span></a></li>
          <li><a class="rail-link" href="TASARIM_BLUEPRINT.md"><span>Blueprint</span></a></li>
          <li><a class="rail-link" href="PROTOTIP_VE_TAM_SURUM_PLANI.md"><span>Prototype Plan</span></a></li>
        </ul>
      </div>

      <div class="rail-foot">
        <span class="status-dot"></span>
        <span id="rail-status">Local MCP ready</span>
      </div>
    </aside>

    <div class="workspace">
      <header class="topbar">
        <div class="top-left">
          <h1 id="hero-title">Teardown</h1>
          <span class="top-meta" id="top-meta">US/EN</span>
        </div>
        <div class="top-actions">
          <button type="button" class="btn" id="theme-toggle">Light</button>
          <button type="button" class="btn" id="notes-toggle">Notes (0)</button>
          <a class="btn btn-primary" href="PROTOTIP_VE_TAM_SURUM_PLANI.md">Prototype Gate</a>
        </div>
      </header>

      <main class="canvas" id="overview">
        <section class="kpi-grid" id="kpi-grid"></section>

        <section class="alert-banner hidden" id="low-evidence-banner"></section>

        <section class="panel hidden" id="spike-questions-panel">
          <div class="panel-hd">
            <h2>Spike Questions</h2>
            <span class="panel-meta">Spike-First Mode</span>
          </div>
          <ul class="spike-list" id="spike-questions-list"></ul>
        </section>

        <section class="panel hidden" id="idea-panel">
          <div class="panel-hd">
            <h2>Deliverables</h2>
            <span class="panel-meta">Local Markdown</span>
          </div>
          <div class="links-row" id="idea-links"></div>
        </section>

        <section class="panel hidden" id="matrix-panel">
          <div class="panel-hd">
            <h2>Competitors</h2>
            <span class="panel-meta">Evidence score</span>
          </div>
          <div class="rows" id="matrix-rows"></div>
        </section>

        <section class="panel hidden" id="domain-refs-panel">
          <div class="panel-hd">
            <h2>Subject References</h2>
            <div class="controls">
              <select id="ref-cat-filter" aria-label="Category">
                <option value="all">All</option>
                <option value="anatomy_layers">Anatomy</option>
                <option value="how_its_made">Process</option>
                <option value="real_world_equivalent">Real-world</option>
                <option value="famous_brand">Brands</option>
              </select>
            </div>
          </div>
          <div class="ref-overview" id="domain-refs-overview"></div>
          <div class="ref-grid" id="domain-refs-grid"></div>
        </section>

        <section class="panel hidden" id="domain-panel">
          <div class="panel-hd">
            <h2>Subject Sources</h2>
            <span class="panel-meta">Wikipedia &amp; Web</span>
          </div>
          <ul class="web-list" id="domain-list"></ul>
        </section>

        <section class="panel hidden" id="kits-panel">
          <div class="panel-hd">
            <h2>Free Asset Kits</h2>
            <div class="controls">
              <select id="kit-cat-filter" aria-label="Kit Category">
                <option value="all">All</option>
                <option value="ui_ux">UI / UX</option>
                <option value="models_sprites">3D / 2D</option>
                <option value="audio_sfx">Audio</option>
                <option value="fonts">Fonts</option>
                <option value="engine_sdk">SDK</option>
              </select>
            </div>
          </div>
          <div class="kits-grid" id="kits-grid"></div>
        </section>

        <section id="competitors-section">
          <div class="panel-hd">
            <h2>Gameplay Keyframes</h2>
            <div class="controls">
              <select id="store-filter" aria-label="Store">
                <option value="all">All stores</option>
                <option value="google_play">Google Play</option>
                <option value="apple_app_store">App Store</option>
              </select>
              <select id="sort-by" aria-label="Sort">
                <option value="popularity">Popularity</option>
                <option value="evidence">Evidence</option>
                <option value="rating">Rating</option>
              </select>
              <input id="search-box" type="search" placeholder="Filter...">
            </div>
          </div>
          <div id="apps-container"></div>
        </section>
      </main>
    </div>
  </div>

  <div class="drawer-backdrop" id="drawer-backdrop"></div>
  <aside class="notes-drawer" id="notes-drawer" role="dialog" aria-label="Agent Steering Notes" aria-hidden="true">
    <div class="drawer-hd">
      <h2>Agent Steering Notes</h2>
      <button type="button" class="btn" id="drawer-close">Close</button>
    </div>
    <div class="drawer-body">
      <div>
        <label class="drawer-label" for="general-note-input">Overall Direction / Blueprint Note</label>
        <textarea class="drawer-textarea" id="general-note-input" maxlength="2000" placeholder="Add constraints, HUD preferences, or ideas to steer your AI agent..."></textarea>
      </div>
      <div>
        <span class="drawer-label">Pinned Findings (Evidence IDs)</span>
        <div class="notes-list" id="notes-list"></div>
      </div>
    </div>
    <div class="drawer-foot">
      <div class="drawer-actions">
        <button type="button" class="btn btn-primary" id="copy-brief-btn">Copy Agent Brief</button>
        <button type="button" class="btn" id="export-notes-btn">Export user_notes.json</button>
        <button type="button" class="btn" id="clear-notes-btn">Clear</button>
      </div>
      <div class="drawer-status" id="drawer-status" aria-live="polite"></div>
    </div>
  </aside>

  <div class="lightbox" id="lightbox" role="dialog" aria-modal="true">
    <img id="lightbox-img" alt="Preview">
    <div class="lightbox-caption" id="lightbox-caption"></div>
  </div>

  <script id="teardown-data" type="application/json">{safe_payload}</script>
  <script src="dashboard.js"></script>
</body>
</html>
"""
    html_path.write_text(html_doc, encoding="utf-8")
    return html_path
