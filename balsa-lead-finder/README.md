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
playwright install chromium   # navigateur headless pour le scraper Google Maps
cp .env.example .env
```

Aucune clé API n'est nécessaire pour collecter des leads (Google Maps,
Pages Jaunes et 411.ca sont scrapés en simulation navigateur, voir section
conformité ci-dessous). Remplir `.env` :

- `PAGESPEED_API_KEY` (optionnel, gratuit) : pour le score PageSpeed
  Insights dans `analyzers/` — n'a rien à voir avec la collecte de leads.
- `GOOGLE_SHEETS_ID` : laisser vide pour qu'une nouvelle feuille soit créée
  automatiquement au premier run (l'URL s'affiche dans les logs).
- `GOOGLE_SERVICE_ACCOUNT_FILE` : voir section "Auth Google Sheets" ci-dessous
  (seule étape qui reste nécessaire — l'export vers Sheets en a besoin).
- `REQ_QUEBEC_CSV_PATH` (optionnel) : voir section "Registre des entreprises".
- `RESPECT_ROBOTS_TXT` : `true` par défaut, vérifie robots.txt avant de
  scraper Pages Jaunes/411.ca. Passer à `false` est réservé à un usage
  perso ponctuel — jamais pour un usage à grande échelle.
- `PLAYWRIGHT_IGNORE_HTTPS_ERRORS` : à laisser `false` sauf si un proxy
  réseau local casse la validation TLS de Chromium.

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

⚠️ **À lire avant un usage en production — usage personnel/local visé.**
Ce projet automatise la collecte de coordonnées d'entreprises à des fins
de démarchage téléphonique. Vérifiez la conformité avec la LCAP (Loi
canadienne anti-pourriel) pour tout contact par courriel, et avec les
conditions d'utilisation de chaque source avant de scraper à grande
échelle :

| Source | Méthode | Statut |
|---|---|---|
| Google Maps | Scraping navigateur headless (Playwright/Chromium) de google.com/maps, sans clé API | ❌ **Viole explicitement les ToS de Google Maps Platform**, qui interdisent l'extraction de données de Maps hors de l'API officielle. Volontairement limité à rotation de User-Agent + délais aléatoires — aucun contournement de CAPTCHA ni rotation de proxy/IP. Validé en conditions réelles pendant le développement (sélecteurs vérifiés juin 2026, cassent si Google change son balisage). |
| Yelp | — | ❌ **Non implémenté.** Yelp bloque les requêtes non-navigateur derrière un défi CAPTCHA actif (DataDome, `captcha-delivery.com`) — contourner ça demande un service de résolution de CAPTCHA, ce qui sort du cadre (pas de contournement de CAPTCHA dans ce projet). Possibilité : repasser par l'API Fusion officielle si besoin de cette source. |
| Pages Jaunes (pagesjaunes.ca) | Scraping HTML (requests + BeautifulSoup), rotation UA + délais aléatoires, robots.txt vérifié sauf si désactivé | ⚠️ Les CGU de Pages Jaunes limitent l'extraction automatisée. Sélecteurs validés contre le site réel (juin 2026). |
| 411.ca | Scraping HTML, même approche que Pages Jaunes | ⚠️ Même réserve ToS. **Non validé en conditions réelles** : a renvoyé un 403 Forbidden constant pendant le développement (probable blocage par réputation d'IP datacenter, testé aussi avec un vrai navigateur Playwright — pas un simple défi JS). Les sélecteurs sont une estimation à vérifier toi-même. Note : la marque "Canada411" fait aujourd'hui de la recherche de particuliers ; sa recherche d'entreprises redirige vers yellowpages.ca, le même moteur que Pages Jaunes — pas de scraper séparé à construire pour ça. |
| Registre des entreprises du Québec | Extrait CSV en données ouvertes | ✅ Données ouvertes publiques, aucun souci ToS |
| Facebook Business | — | ❌ **Non implémenté.** Les CGU de Meta interdisent le scraping automatisé des Pages, et l'entreprise a déjà engagé des poursuites contre des scrapers tiers. |

**Sur le choix de scraper Maps malgré le ToS :** ce projet le fait à la
demande explicite de l'utilisateur, pour un usage personnel/local à faible
volume. Si Google bloque ou affiche un CAPTCHA pendant un run, le scraper
s'arrête et le signale dans les logs au lieu d'essayer de contourner —
c'est un signal pour ralentir, pas pour pousser plus loin. Ne pas faire
tourner ça à grande échelle ni à des fins commerciales sans revoir cette
décision : risques réels = blocage d'IP, et le ToS prévoit la possibilité
de poursuites en cas d'usage abusif répété.

Les sélecteurs HTML/DOM (Pages Jaunes, Google Maps) sont fournis comme
point de départ vérifié à une date donnée : ces sites changent leur
balisage régulièrement, il faudra les ajuster de temps en temps (inspecter
le HTML actuel via F12 et mettre à jour les sélecteurs CSS dans
`scrapers/`).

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
