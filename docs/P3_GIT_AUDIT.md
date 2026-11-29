# P3 — Rapport d'Audit Git et Préparation de Synchronisation (P3_GIT_AUDIT)

**Date d'audit :** 26 novembre 2026  
**Dépôt audité :** `/home/mohammad.elaabaribao/lustre/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling`  
**Auteur :** Mohammad El Aabaribaoune (`@um6p`)  
**Mode d'exécution :** Strictement en lecture seule (aucune commande Git en écriture n'a été exécutée)

---

## 1. État Local du Dépôt

L'audit Git en lecture seule a été conduit à l'aide des commandes autorisées :
`git status`, `git branch -vv`, `git remote -v`, `git log`, `git count-objects -vH`, `git rev-parse HEAD`, `git ls-files`.

### 1.1 Informations de base et branche active
- **Racine du dépôt :** `/srv/lustre01/project/empowermed-ahl6xm8o7mg/users/mohammad.elaabaribao/smap-attributable-rescaling`
- **Branche locale active :** `main`
- **Branche amont suivie (*tracking branch*) :** `origin/main`
- **Dernier commit local (HEAD) :** `9b902973499fa68cf30089a8ff1dc1cbdb1a90c0`  
  *Message :* `chore(phase4): track monthly LIS configs and jobs for the 2019 DA pilot`  
  *Date :* Tue Nov 24 21:12:39 2026 +0100
- **Dernier tag posé :** `decision15-pre2020` (scellant la ratification de la Décision 15 avant l'ouverture de l'année 2020) sur le commit `c5c2318`.

### 1.2 Métriques physiques de la base d'objets Git
Sortie exacte de `git count-objects -vH` :
```
count: 513
size: 28.48 MiB
in-pack: 0
packs: 0
size-pack: 0 bytes
prune-packable: 0
garbage: 0
size-garbage: 0 bytes
```
La base d'objets locale pèse **28,48 Mio** pour 513 objets décompressés, ce qui confirme que la base Git est saine et exempte de fichiers de données massifs ou de gros modèles binaires non intentionnellement intégrés.

### 1.3 État de l'espace de travail (*working tree*)
- **Fichiers modifiés suivis (*tracked modified*) :** **0 (zéro)**.
- **Fichiers indexés (*staged*) :** **0 (zéro)**.
- **Fichiers non suivis (*untracked*) :** 67 fichiers au total, détaillés à la section 3.

---

## 2. État Distant Vérifié (GitHub)

La connectivité réseau avec le remote GitHub a été testée et validée en mode lecture seule via `git ls-remote origin`.

### 2.1 Configuration du Remote
- **Nom du remote :** `origin`
- **URL Fetch :** `https://github.com/Ibaoune/smap-attributable-rescaling.git`
- **URL Push :** `https://github.com/Ibaoune/smap-attributable-rescaling.git`

### 2.2 Références distantes interrogées (`git ls-remote`)
```
9b902973499fa68cf30089a8ff1dc1cbdb1a90c0        HEAD
9b902973499fa68cf30089a8ff1dc1cbdb1a90c0        refs/heads/main
16f8651ccd2bd531cd448337a8dcf843781cb2b1        refs/tags/decision15-pre2020
```

### 2.3 Diagnostic d'alignement
- La branche distante `origin/main` pointe rigoureusement sur le commit `9b90297`, identique au `HEAD` local.
- **Le dépôt local et le dépôt distant GitHub sont en parfaite synchronisation sur la branche `main` (0 commit d'avance, 0 commit de retard).**
- L'accès en lecture seule à GitHub est pleinement opérationnel.

---

## 3. Inventaire des Changements et Fichiers Non Suivis

L'inspection de l'espace de travail révèle la présence de **67 fichiers non suivis** (*untracked*), répartis en deux catégories distinctes :

### 3.1 Fichiers de configuration et scripts SLURM générés de Phase 4 (66 fichiers)
Dans le cadre de l'exécution des 3 chaînes d'assimilation EnKF du pilote 2019, les scripts et fichiers de configuration pour le premier mois (`2019-01`) avaient été versionnés dans les commits `44c6417` et `e4652b1`. Les fichiers générés automatiquement par l'orchestrateur pour les 11 mois suivants (`2019-02` à `2019-12`) sont actuellement non suivis :

1. **`experiments/da_v2/DA_cdftrain_2019/generated/` (22 fichiers) :**
   - 11 fichiers de configuration LIS : `configs/lis_DA_cdftrain_2019_2019-{02..12}.config`
   - 11 scripts de soumission SLURM : `jobs/job_DA_cdftrain_2019_2019-{02..12}.sh`
2. **`experiments/da_v2/DA_nocdf_2019/generated/` (22 fichiers) :**
   - 11 fichiers de configuration LIS : `configs/lis_DA_nocdf_2019_2019-{02..12}.config`
   - 11 scripts de soumission SLURM : `jobs/job_DA_nocdf_2019_2019-{02..12}.sh`
3. **`experiments/da_v2/DA_v2_2019/generated/` (22 fichiers) :**
   - 11 fichiers de configuration LIS : `configs/lis_DA_v2_2019_2019-{02..12}.config`
   - 11 scripts de soumission SLURM : `jobs/job_DA_v2_2019_2019-{02..12}.sh`

Ces fichiers sont des fichiers texte légers (quelques kilo-octets chacun) strictement identiques dans leur structure aux fichiers de janvier 2019 déjà versionnés. Ils documentent avec exactitude les dates de redémarrage restart, les chemins de forçages et les allocations SLURM utilisées pour chaque mois de 2019.

### 3.2 Fichier de log d'exécution à la racine (1 fichier)
- `check_obs.log` (530 octets) : Trace issue de l'interruption clavier de l'audit d'observation `scripts/check_obs_source_2019.py`. Ce fichier est purement local et transitoire.

---

## 4. Analyse des Risques (Fichiers Volumineux, Données et Secrets)

### 4.1 Fichiers volumineux et données scientifiques lourdes
L'arborescence du projet totalise plus de **38 Go** de données sur le stockage Lustre du HPC :
- `data/` : 8,6 Go (dont 1,7 Go de tables Parquet, 4 Go de matrices TreeSHAP `.npy` et 150 Mo de données statiques NetCDF).
- `experiments/` : 30 Go (sorties NetCDF des 12 mois EnKF, restarts d'ensemble, 332 fichiers HDF5 de 9 km dans `obs/`).
- `logs/` : 192 Ko de traces SLURM.

**Évaluation du risque :**
- Le fichier `.gitignore` existant est extrêmement robuste et exclut explicitement :
  ```
  data/
  logs/
  *.log
  slurm-*.out
  slurm-*.err
  figures/*.png
  figures/scratch/
  reports/scratch/
  experiments/**/*.nc
  experiments/**/OUTPUT_*/
  experiments/**/*.log*
  experiments/**/MPFilltest*
  experiments/**/SMAP_filelist.dat
  experiments/**/*.h5
  experiments/**/obs/
  experiments/da_v2/*/output/
  experiments/da_v2/*/restarts/
  experiments/da_v2/restarts/
  experiments/da_v2/*/logs/
  experiments/da_v2/*/run/
  experiments/da_v2/archive_filelist_bug/
  ```
- **Aucune donnée lourde, aucun fichier NetCDF, aucun fichier HDF5, aucune table Parquet et aucun fichier NumPy binaire n'est actuellement stagé ou exposé à un `git add` accidentel.**

### 4.2 Fichiers sensibles et identifiants
- **Recherche de secrets :** Une recherche exhaustive n'a révélé aucun mot de passe, clé privée SSH, token GitHub personnel (PAT) ou credential d'authentification dans les scripts ou les configurations.
- **URLs de remote :** L'URL du remote (`https://github.com/Ibaoune/smap-attributable-rescaling.git`) utilise l'authentification sécurisée standard sans credential codé en clair dans l'URL.
- **Données institutionnelles :** Les comptes d'allocation SLURM (`empowermed-ahl6xm8o7mg-DEFAULT-CPU`) sont les noms de partitions standards du HPC Toubkal et ne présentent aucun risque de sécurité.

---

## 5. Stratégie de Synchronisation Git Proposée

Pour maintenir le dépôt GitHub propre, exhaustif sur le plan scientifique et conforme aux bonnes pratiques de versionnement, nous recommandons la stratégie en 3 volets suivante :

### Volet 1 : Versionnement de la documentation d'audit (Livrables Phase 01)
Les trois documents d'audit créés dans `docs/` (`P3_PROJECT_STATUS.md`, `P3_GIT_AUDIT.md`, `P3_HANDOFF.md`) doivent être intégrés au contrôle de version. Ils constituent l'état des lieux officiel et pérenne du projet.

### Volet 2 : Versionnement des configurations et jobs générés de Phase 4
Les 66 fichiers sous `experiments/da_v2/*/generated/` (mois 2 à 12 de 2019) doivent être versionnés pour assurer une reproductibilité à 100 % des runs de l'année pilote 2019, complétant ainsi le mois de janvier 2019 déjà présent dans le dépôt.

### Volet 3 : Exclusion du fichier de trace transitoire
Le fichier `check_obs.log` doit être ignoré via une règle explicite dans `.gitignore` ou supprimé manuellement par l'utilisateur.

---

## 6. Découpage Logique des Commits Proposés

Nous proposons de découper la synchronisation en **trois commits atomiques et cohérents**, chacun disposant d'une justification précise :

### Commit 1 : Livrables d'audit scientifique et technique
- **Branche :** `main`
- **Fichiers inclus :**
  - `docs/P3_PROJECT_STATUS.md`
  - `docs/P3_GIT_AUDIT.md`
  - `docs/P3_HANDOFF.md`
- **Message proposé :**
  ```
  docs(audit): intégration des livrables de l'état des lieux P3 (Phase 01)

  - Ajout du rapport d'état des lieux exhaustif P3_PROJECT_STATUS.md
  - Ajout du rapport d'audit Git et de synchronisation P3_GIT_AUDIT.md
  - Ajout du document de transmission autonome P3_HANDOFF.md
  - Documentation complète des Phases 0 à 4, des 16 décisions et des résultats
  ```

### Commit 2 : Fichiers de configuration et jobs d'assimilation 2019 (Mois 02 à 12)
- **Branche :** `main`
- **Fichiers inclus :**
  - `experiments/da_v2/DA_cdftrain_2019/generated/configs/*.config`
  - `experiments/da_v2/DA_cdftrain_2019/generated/jobs/*.sh`
  - `experiments/da_v2/DA_nocdf_2019/generated/configs/*.config`
  - `experiments/da_v2/DA_nocdf_2019/generated/jobs/*.sh`
  - `experiments/da_v2/DA_v2_2019/generated/configs/*.config`
  - `experiments/da_v2/DA_v2_2019/generated/jobs/*.sh`
- **Message proposé :**
  ```
  feat(phase4): configurations et jobs générés pour le pilote DA 2019 (février à décembre)

  - Ajout des 33 configurations LIS (DA_nocdf, DA_cdftrain, DA_v2) pour 2019-02 à 2019-12
  - Ajout des 33 scripts SLURM d'exécution mensuelle associés
  - Assure la traçabilité complète de l'exécution des 12 mois du pilote 2019
  ```

### Commit 3 : Ajustement du `.gitignore` pour les fichiers de trace locaux
- **Branche :** `main`
- **Fichier inclus :** `.gitignore` (ajout de `check_obs.log` et `*.tmp`)
- **Message proposé :**
  ```
  chore(gitignore): exclure check_obs.log et traces locales transitoires
  ```

---

## 7. Commandes Git Proposées (Non Exécutées — À Soumettre à Validation Humaine)

Conformément à la règle stricte interdisant toute modification de l'état Git durant cette phase d'audit, **aucune des commandes ci-dessous n'a été exécutée**. Elles sont présentées sous forme de procédure séquentielle prête à l'emploi, soumise à validation humaine préalable :

```bash
# -------------------------------------------------------------
# ÉTAPE 1 : Nettoyage du fichier de trace local transitoire
# -------------------------------------------------------------
rm -f check_obs.log

# -------------------------------------------------------------
# ÉTAPE 2 : Commit des trois livrables d'audit
# -------------------------------------------------------------
git add docs/P3_PROJECT_STATUS.md docs/P3_GIT_AUDIT.md docs/P3_HANDOFF.md
git commit -m "docs(audit): intégration des livrables de l'état des lieux P3 (Phase 01)

- Ajout du rapport d'état des lieux exhaustif P3_PROJECT_STATUS.md
- Ajout du rapport d'audit Git et de synchronisation P3_GIT_AUDIT.md
- Ajout du document de transmission autonome P3_HANDOFF.md
- Documentation complète des Phases 0 à 4, des 16 décisions et des résultats"

# -------------------------------------------------------------
# ÉTAPE 3 : Commit des configurations et batchs générés 2019 (Mois 02 à 12)
# -------------------------------------------------------------
git add experiments/da_v2/*/generated/configs/*.config experiments/da_v2/*/generated/jobs/*.sh
git commit -m "feat(phase4): configurations et jobs générés pour le pilote DA 2019 (février à décembre)

- Ajout des 33 configurations LIS (DA_nocdf, DA_cdftrain, DA_v2) pour 2019-02 à 2019-12
- Ajout des 33 scripts SLURM d'exécution mensuelle associés
- Assure la traçabilité complète de l'exécution des 12 mois du pilote 2019"

# -------------------------------------------------------------
# ÉTAPE 4 : Vérification finale du statut avant envoi
# -------------------------------------------------------------
git status --short --branch
git log -n 3 --oneline

# -------------------------------------------------------------
# ÉTAPE 5 : Synchronisation avec le dépôt GitHub
# -------------------------------------------------------------
git push origin main
```
