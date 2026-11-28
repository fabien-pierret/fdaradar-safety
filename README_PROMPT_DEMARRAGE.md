# Prompt de Démarrage — PROJET I (`FDARadar` — Pharmacovigilance FAERS & Black-Box Early-Signal Auditor · Thèse Mère #3)

> **Dossier Workspace :** `/Users/fabien/Desktop/Projet_I_FDA_Safety_Signal_Auditor`  
> **Rattachement :** **Thèse Mère #3** (`Causal Biotech & AI Drug Discovery Auditing`)  
> **Atout unique :** Plugins **Antigravity for Science** déjà installés (`openfda-database`, `clinical-trials-database`, `pubmed-database`, `chembl-database`).  
> **Positionnement :** L'utilisateur tape le nom d'un médicament ou d'un laboratoire coté (ex. GLP-1, oncologie, immunologie) → **FDA Safety Signal Alert (Vert/Orange/Rouge)** basé sur les données officielles `openFDA` FAERS, rappels et changements de notice avant les annonces marché (`\$29/mo` Pro · `\$199/mo` Desk Santé).  
> **Modèle recommandé :** `Gemini 4 Neon` niveau **`Extra`** (en standalone, pas `Orchestrator`).

```text
Lis /Users/fabien/Desktop/Thèse_3_Causal_Biotech_AI/00_ARCHITECTURE_THESE_MERE_3.md, /Users/fabien/Desktop/EMPIRE_WALLSTREETDEBUG_INDEX.md et /Users/fabien/Desktop/Projet_B_ProofCI_AISafety/PROJET_B_SUIVI_ET_AUDIT.md.

On lance le PROJET I ("FDARadar / Sequential Pharmacovigilance & Safety-Signal Auditor" — rattaché à la Thèse Mère #3, mode PhD-Scientifique-CEO-Développeur, SaaS Investisseurs Santé & Pharmacovigilance $29/$199/mo) dans ce dossier dédié, en exploitant directement les plugins Antigravity for Science (`openfda-database`, `clinical-trials-database`, `pubmed-database`, `chembl-database`) et le Standard WallStreetDebug v2 + Loi de l'Iceberg Mathématique :

1. VÉRIFICATION PUBMED/ARXIV/FDA LIVE (nov. 2026) : Vérifie la littérature sur la détection statistique de signaux de pharmacovigilance dans FAERS (PRR, ROR, BCPNN/MGPS, biais de notoriété Weber effect, tests séquentiels toujours valides par e-values) pour verrouiller une méthodologie 100 % inédite : détecteur séquentiel à contrôle de taux de faux positifs permanent (anytime-valid e-process) couplé à un audit de confusion Manski-Rosenbaum + veto minimax SIPS∞ à 4 piliers (Disproportionnalité PRR/ROR, Accélération Trimestrielle corrigée du bruit médiatique, Sévérité Hospitalisation/Décès, Concordance ClinicalTrials/Rappels).

2. PREUVE FORMELLE LEAN 4 (0 SORRY) + AUDIT 2 AGENTS : Formalise en Lean 4 (/opt/homebrew/bin/lean, 0 sorry, axiomes standard uniquement, témoins explicites de non-vacuité, séparation 3 couches) les noyaux algébriques déterministes des tables de contingence 2x2 (bornes de sensibilité PRR/ROR sous sous-déclaration différentielle, règle d'arrêt séquentiel par supermartingale/e-value discrète, et séparation minimax SIPS∞), fais-les auditer par 2 agents indépendants (`inherit` uniquement : Statement Auditor + Math Fidelity Referee) et corrige toute remarque.

3. DONNÉES RÉELLES openFDA, PACKAGE MIT & PREPRINT : Implémente le package Python MIT `fdaradar` (CLI + connecteur live officiel openFDA API drug/event, drug/enforcement, drug/label + tests pytest verts), construis un benchmark rétrospectif reproductible sur de vrais médicaments historiques ayant subi un rappel ou un black-box warning FDA vs contrôles sains (délai de détection précoce en trimestres + contrôle des faux positifs), figures 300 DPI et preprint anglais camera-ready prêt pour DOI CERN Zenodo + HAL.

4. PRODUIT (`fda.wallstreetdebug.com`) & HERMES :
   - Déploie la web-app `fda.wallstreetdebug.com` (Cloudflare Workers + `/llms.txt` AEO + Stripe Live $29/$199) : 1 barre unique ("Enter Drug Name or Brand") -> Score de Signal Sécurité FDA (0-100) + feux Vert/Orange/Rouge sur les 4 piliers + tendance trimestrielle FAERS + carte partageable 𝕏.
   - Publie le dépôt public GitHub `fabien-pierret/fdaradar-safety` + GitHub Pages AEO + prépare 3 vagues 𝕏 dans `lancement_X/` (0 lien Post 1, <= 280 car.).
   - RÈGLE ANTI-COLLISION (EXÉCUTION SIMULTANÉE AVEC C/D/E/F/G/H) : avant toute lecture-modification-écriture des fichiers partagés (`/Users/fabien/Jeff-Paroddy-base-propre/partage/catalogue_projets_fabien.json`, `/Users/fabien/.hermes/profiles/jeffchef/cron/jobs.json`, `/Users/fabien/Desktop/Projet_A_EvolveGuard_Numerai/wallstreetdebug_hub/`), relis TOUJOURS la dernière version sur disque et fais une fusion incrémentale sous verrou Python `fcntl.flock` (`/tmp/wsd_shared_sync.lock`) sans JAMAIS écraser les entrées des autres projets (ajoute uniquement tes 6 fiches `Projet_I_FDARadar`, tes 3 rappels `fdaradar_vague1_20270605` / `fdaradar_vague2_20270612` / `fdaradar_vague3_20270619` à 15h00 NY, et ta carte `fda.wallstreetdebug.com`).

Respecte strictement mes règles : 100 % explications en français, code/Lean/publications/site en anglais, zéro quantum woo, zéro secret affiché, audit complet à chaque jalon. Utilise exclusivement le modèle hérité inherit pour tous les sous-agents d'audit et de recherche.
```
