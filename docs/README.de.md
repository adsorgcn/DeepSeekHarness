# Ewiger Speicher

> **Mem-Forever · Sitzungsübergreifend · Modellübergreifend · Werkzeugübergreifend**
> Persistente Speicherschicht für KI-Agenten, gebaut auf dem iLang-Protokoll.

[![License](https://img.shields.io/badge/license-MIT-d4a858?style=flat-square)](../LICENSE)
[![Protocol](https://img.shields.io/badge/protocol-iLang_v5.0-d4a858?style=flat-square)](https://ilang.ai)

[English](../README.md) | [中文](README.zh.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Português](README.pt.md) | [Русский](README.ru.md)

> Diese Seite deckt nur den ersten Bildschirm ab. Das Engineering-Buch – wie man installiert, was der Agent tut, was gemessen wurde – ist [README.md](../README.md) (Englisch) und [README.zh.md](README.zh.md) (Chinesisch). Kopiere eine der beiden in einen beliebigen KI-Agenten, und er kann sie umsetzen.

---

## Zusammenfassung

Jedes KI-Tool vergisst dich nach jeder Sitzung. **Mem-Forever** ist eine Git-basierte Speicherschicht, die jedem KI-Tool ermöglicht, sich dauerhaft an dich zu erinnern.

Wo Kontextfenster vergessen, **besteht Mem-Forever**.

| | |
|---|---|
| **Persistent** | Ein Speicher, der jede Sitzung und jeden Modellwechsel überlebt. |
| **Portabel** | Reines Markdown in `soul/`, `memory/`, `handoff/`. Mit `git diff` nachvollziehbar, kein Vendor-Lock-in. |
| **Automatisch** | KI erstellt dein Profil aus dem Gespräch. Keine Formulare. |
| **Privat** | Dein Repository, deine Daten. Kein Server, kein Konto, keine Telemetrie. |

**Websites bauen.** Dieses Repository ist zugleich das iLang-DSH-Toolkit für DeepSeek Harness. Offizielle Plugins sind nicht eingebaut, sondern kommen von npm; DSH fragt vorher nach und installiert erst, wenn du zustimmst. Das fünfte offizielle Plugin ist Template Copy (npm-Paket `tplcopy`). Sag „建站“ (Chinesisch für „Website bauen“) und beschreib, was für eine Website du brauchst. Das Plugin wählt eine von sechsunddreißig eigens entworfenen Astro-Vorlagen aus (vom KI-Tool-Verzeichnis, der SaaS-Website, Blog und Magazin, Onlinekurs, Produktdokumentation und Onlineshop bis zu Kanzlei, Fabrik, Praxis, Hotel, Museum, Podcast, gemeinnütziger Organisation und Lebenslauf), sagt dir, welche und warum, und zeigt dir die Live-Demo; geholt wird sie erst nach deinem Okay. Dann kopiert es sie in einen Ordner deiner Wahl, setzt den Namen deiner Website und deine echten Inhalte ein und zeigt dir eine Vorschau auf deinem Rechner; Schriften, Skripte und Bilder werden dabei nicht von Drittanbietern geladen. Hast du die Vorschau gesehen und soll die Website online gehen, legst du bei Cloudflare selbst ein Token an, hinterlegst es als Umgebungsvariable und sagst Bescheid. Erst dann veröffentlicht das Plugin die Website in deinem eigenen Cloudflare-Konto; das Token bekommt es nie in die Hand. Vorlagen und Live-Demos: https://templatecopy.com/

---

## Einrichtung (Sekunden)

**Schritt 1** &ensp; Klicke auf **"Use this template"** → **Private**.

**Schritt 2** &ensp; Es gibt keinen Schritt 2.

---

## Lizenz

MIT

---

<sub><a href="https://ilang.ai">iLang Protocol</a> · Die native Sprache der künstlichen Intelligenz</sub>
