# Rapport d'Évaluation de l'Hypothèse H4 sous XGBoost

## 1. Cadre Méthodologique et Alignement des Hyperparamètres

| Hyperparamètre | LightGBM (Décision 13) | XGBoost (Complément H4) | Commentaire / Alignement |
| :--- | :--- | :--- | :--- |
| Moteur d'exécution | LightGBM C++ API | XGBoost C++ API (`tree_method='hist'`) | CPU natif multithread |
| Fonction d'objectif | `regression` (MSE) | `reg:squarederror` (MSE) | Objectifs mathématiquement identiques |
| Métrique d'évaluation | `rmse` | `rmse` | Identique |
| Nombre d'estimateurs | 300 boost rounds | 300 boost rounds | Identique |
| Taux d'apprentissage | 0.05 | 0.05 | Identique |
| Complexité des arbres | `num_leaves=63` (`max_depth=-1`) | `max_depth=6` ($2^6=64$ feuilles) | Alignement optimal $63 \approx 64$ feuilles |
| Sous-échantillonnage lignes | 0.80 (`subsample`) | 0.80 (`subsample`) | Identique |
| Sous-échantillonnage colonnes | 0.80 (`colsample_bytree`) | 0.80 (`colsample_bytree`) | Identique |
| Graines aléatoires | 42 + fold | 42 + fold | Identique pli par pli |
| Données d'entraînement | 2016–2018 (stratifié 100 obs/px) | 2016–2018 (stratifié 100 obs/px) | Matrice identique (1 425 000 obs) |
| Validation croisée | 5 blocs spatiaux (`spatial_fold` 0 à 4) | 5 blocs spatiaux (`spatial_fold` 0 à 4) | Partition spatiale identique |
| Méthode SHAP | TreeSHAP exact (`pred_contrib=True`) | TreeSHAP exact (`pred_contribs=True`) | Algorithme de Lundberg exact |

## 2. Comparaison de l'Ordre des 4 Groupes Bloc par Bloc face à LightGBM

| Bloc Spatial | Ordre XGBoost | Ordre LightGBM (chargé dynamiquement) | Concordance |
| :---: | :--- | :--- | :---: |
| Fold 0 | context_representation > removable > context_process > retained | context_representation > removable > context_process > retained | Identique |
| Fold 1 | context_representation > removable > context_process > retained | context_representation > removable > context_process > retained | Identique |
| Fold 2 | context_representation > removable > context_process > retained | context_representation > removable > context_process > retained | Identique |
| Fold 3 | context_representation > removable > context_process > retained | context_representation > removable > context_process > retained | Identique |
| Fold 4 | context_representation > removable > context_process > retained | context_representation > removable > context_process > retained | Identique |

## 3. Ordre Historique Random Forest (Décision 10)

> Mention méthodologique : historique, 20 obs/pixel, SHAP approché.

| Bloc Spatial | Ordre Random Forest (3 groupes historiques) |
| :---: | :--- |
| Fold 0 | context > removable > retained |
| Fold 1 | context > removable > retained |
| Fold 2 | context > removable > retained |
| Fold 3 | context > removable > retained |
| Fold 4 | context > removable > retained |

## 4. Corrélation de Rang de Spearman face à LightGBM

- **Corrélation de rang de Spearman (Top 15 variables de LightGBM)** : 0.9866
- **Corrélation de rang de Spearman (Ensemble des 66 variables)** : 0.9981

## 5. Bilan du Critère Formel H4 (Version Courte)

| Critère | Condition | Valeur Observée | Statut |
| :--- | :--- | :---: | :---: |
| Ordre des 4 groupes | Identique bloc par bloc dans 5/5 blocs | 5/5 blocs | Validé |
| Spearman Top 15 | $\ge 0.80$ | 0.9866 | Validé |
| **Verdict Global H4** | Deux critères satisfaits | **Validé (H4 soutenue)** | **Validé (H4 soutenue)** |
