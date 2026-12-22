# Mémoire Éternelle

> **Mem-Forever · Entre sessions · Entre modèles · Entre outils**
> Couche de mémoire persistante pour agents IA, construite sur le protocole iLang.

[![License](https://img.shields.io/badge/license-MIT-d4a858?style=flat-square)](../LICENSE)
[![Protocol](https://img.shields.io/badge/protocol-iLang_v5.0-d4a858?style=flat-square)](https://ilang.ai)

[English](../README.md) | [中文](README.zh.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Deutsch](README.de.md) | [Português](README.pt.md) | [Русский](README.ru.md)

> Cette page ne couvre que le premier écran. Le livre d'ingénierie — comment installer, ce que fait l'agent, ce qui a été mesuré — est [README.md](../README.md) (anglais) et [README.zh.md](README.zh.md) (chinois). Copiez l'un ou l'autre dans n'importe quel agent d'IA et il pourra l'exécuter.

---

## Résumé

Tous les outils d'IA vous oublient après chaque session. **Mem-Forever** est une couche de mémoire basée sur Git qui permet à n'importe quel outil d'IA de se souvenir de vous en permanence.

Là où les fenêtres de contexte oublient, **Mem-Forever persiste**.

| | |
|---|---|
| **Persistant** | Une mémoire qui survit à chaque session et chaque changement de modèle. |
| **Portable** | Markdown brut dans `soul/`, `memory/`, `handoff/`. Compatible avec `git diff`, aucun verrouillage fournisseur. |
| **Automatique** | L'IA construit votre profil à partir de la conversation. Aucun formulaire. |
| **Privé** | Votre dépôt, vos données. Pas de serveur, pas de compte, pas de télémétrie. |

**Créer un site.** Ce dépôt est aussi la boîte à outils iLang DSH pour DeepSeek Harness. Les plugins officiels n'y sont pas intégrés : ils s'installent depuis npm, et DSH vous demande d'abord votre accord. Le cinquième plugin officiel s'appelle Template Copy (paquet npm `tplcopy`). Dites « 建站 » (« créer un site » en chinois) et précisez le site que vous voulez : le plugin choisit l'un de ses trente-six modèles Astro originaux (de l'annuaire d'outils d'IA, du site vitrine SaaS, du blog ou magazine, du cours en ligne, de la documentation produit et du site e-commerce jusqu'au cabinet d'avocats, à l'usine, à la clinique, à l'hôtel, au musée, au podcast, à l'association et au CV), vous dit lequel et pourquoi, et vous montre la démo en ligne ; il ne le récupère qu'après votre feu vert. Il le copie ensuite dans le dossier de votre choix, y met le nom de votre site et vos vrais contenus, puis vous en montre un aperçu sur votre machine ; polices, scripts et images ne sont pas chargés depuis des services tiers. Quand vous avez vu l'aperçu et souhaitez mettre le site en ligne, vous créez vous-même un jeton dans Cloudflare, vous l'enregistrez comme variable d'environnement et vous le lui signalez. C'est seulement alors qu'il publie le site sur votre propre compte Cloudflare ; le jeton ne passe jamais entre ses mains. Modèles et démos : https://templatecopy.com/

---

## Installation (quelques secondes)

**Étape 1** &ensp; Cliquez sur **"Use this template"** → **Private**.

**Étape 2** &ensp; Il n'y a pas d'étape 2.

---

## Licence

MIT

---

<sub><a href="https://ilang.ai">iLang Protocol</a> · Le langage natif de l'intelligence artificielle</sub>
