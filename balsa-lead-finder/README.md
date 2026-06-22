# Balsa° Lead Finder

Pipeline de prospection : trouve des entreprises québécoises sans site web
(ou avec un site web faible/dépassé), les scorne, et les exporte vers un
Google Sheet structuré comme mini-CRM pour la prise de rendez-vous / cold
call.

## Installation

```bash
cd balsa-lead-finder
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Remplir `.env` :

- `GOOGLE_MAPS_API_KEY` : clé Google Cloud avec "Places API" activée.
- `PAGESPEED_API_KEY` (optionnel) : pour le score PageSpeed Insights — peut
  être la même clé si "PageSpeed Insights API" est activée sur le projet.
- `YELP_API_KEY` (optionnel) : créer une app sur https://www.yelp.com/developers.
- `GOOGLE_SHEETS_ID` : laisser vide pour qu'une nouvelle feuille soit créée
  automatiquement au premier run (l'URL s'affiche dans les logs).
- `GOOGLE_SERVICE_ACCOUNT_FILE` : voir section "Auth Google Sheets" ci-dessous.
- `REQ_QUEBEC_CSV_PATH` (optionnel) : voir section "Registre des entreprises".

### Auth Google Sheets (compte de service)

1. Dans Google Cloud Console : créer un projet (ou réutiliser celui des Maps).
2. Activer "Google Sheets API" et "Google Drive API".
3. IAM > Comptes de service > créer un compte de service, générer une clé
   JSON, la sauvegarder comme `service_account.json` dans ce dossier.
4. Si vous utilisez une feuille existante (`GOOGLE_SHEETS_ID`), la partager
   en édition avec l'adresse e-mail du compte de service.

### Registre des entreprises du Québec (REQ)

Le REQ n'a pas d'API de recherche publique. Données Québec publie des
extraits CSV téléchargeables ici :
https://www.donneesquebec.ca/recherche/dataset/registre-des-entreprises
Téléchargez l'extrait pertinent, indiquez son chemin dans
`REQ_QUEBEC_CSV_PATH`, et ajustez si besoin `REQ_COLUMN_MAP` dans
`scrapers/req_quebec.py` selon les en-têtes réels du fichier (le schéma de
Données Québec évolue de temps en temps). Cette source ne contient aucune
information sur la présence web d'une entreprise — ces leads sont donc
classés 🔴 par défaut, à valider manuellement.

## Utilisation

```bash
# run complet (écrit dans Google Sheets)
python main.py --assigne "Fabrice"

# test sans toucher à Google Sheets (écrit seulement data/leads_backup_*.json)
python main.py --dry-run

# reprendre après une interruption (crash, rate limit...)
python main.py --resume

# cibler une zone/catégorie précise
python main.py --regions "Alma QC" --categories plombier électricien
```

À chaque run :
- Les leads collectés sont scorés (`🔴` aucun site / `🟠` site faible /
  `🟡` site moyen / `🟢` site correct) et filtrés selon
  `config.MIN_LEAD_SCORE_TO_EXPORT`.
- Une sauvegarde locale `data/leads_backup_YYYYMMDD.json` est créée.
- Les nouveaux leads sont ajoutés au Google Sheet (les doublons existants,
  par téléphone ou nom+ville, sont ignorés automatiquement).

## Structure du Google Sheet généré

- **Leads** : toutes les données collectées + colonnes CRM (Statut,
  Priorité, Assigné à, dates de suivi, notes d'appel, lien devis). Les
  colonnes Statut et Priorité ont une validation de liste déroulante.
- **Dashboard** : compteurs totaux, répartition par statut (avec
  graphique donut), par priorité, par région, leads à rappeler aujourd'hui,
  taux de conversion.
- **Script de cold call** : scripts d'appel par contexte (🔴/🟠/🟡), sans
  jargon technique, orientés résultats concrets (visibilité Google,
  site qui travaille 24/7).

## Sources de données — limites et conformité légale

⚠️ **À lire avant un usage en production.** Ce projet automatise la
collecte de coordonnées d'entreprises à des fins de démarchage
téléphonique. Vérifiez la conformité avec la LCAP (Loi canadienne
anti-pourriel) pour tout contact par courriel, et avec les conditions
d'utilisation de chaque source avant de scraper à grande échelle :

| Source | Méthode | Statut |
|---|---|---|
| Google Maps (Places API) | API officielle | ✅ Conforme aux ToS Google si la clé est utilisée dans les limites de quota |
| Yelp | API Fusion officielle | ✅ Conforme — ne fournit pas l'URL du site propre au commerce, seulement la fiche Yelp |
| Pages Jaunes (pagesjaunes.ca) | Scraping HTML, robots.txt vérifié à l'exécution | ⚠️ Les CGU de Pages Jaunes limitent l'extraction automatisée. Le script respecte robots.txt et un délai entre requêtes, mais la conformité légale reste à valider par vous avant un usage à grande échelle. |
| 411.ca (ex-Canada411) | Scraping HTML, robots.txt vérifié à l'exécution | ⚠️ Même réserve que Pages Jaunes. |
| Registre des entreprises du Québec | Extrait CSV en données ouvertes | ✅ Données ouvertes publiques |
| Facebook Business | — | ❌ **Non implémenté.** Les CGU de Meta interdisent le scraping automatisé des Pages, et l'application a déjà engagé des poursuites contre des scrapers tiers. Si besoin, utilisez l'API Graph officielle avec les permissions appropriées. |

Les sélecteurs HTML des scrapers Pages Jaunes / 411.ca sont fournis comme
point de départ : ces sites changent régulièrement leur balisage, il faudra
probablement les ajuster avant un run réel (inspecter le HTML actuel des
pages de résultats et mettre à jour les sélecteurs CSS dans
`scrapers/pages_jaunes.py` et `scrapers/canada411.py`).

## Structure du projet

```
balsa-lead-finder/
├── main.py                 # orchestrateur
├── config.py                # régions, catégories, seuils
├── scrapers/                # une source = un module avec search(region, category)
├── analyzers/                # qualité du site, CMS, scoring
├── exporters/google_sheets.py
└── utils/                   # robots.txt, dédoublonnage, checkpoint
```
