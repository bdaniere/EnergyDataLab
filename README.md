# EnergyDataLab

Laboratoire d'apprentissage du Data Engineering appliqué aux données
énergétiques européennes. Cette première étape utilise Airbyte, BigQuery
et dbt Core ; Kafka et les autres composants viendront plus tard.

## Démarrer

1. Disposer de Docker et d'Airbyte local. La méthode officielle utilise
   `abctl` et un cluster Kubernetes dans Docker, pas Docker Compose.
2. Créer un projet BigQuery **Sandbox sans facturation** et un dataset.
3. Importer le manifeste dans le Connector Builder, créer la destination et
   lancer une synchronisation manuelle.
4. Suivre les vérifications et les limites dans le
   [guide de démarrage](docs/demarrage.md).

Airbyte et BigQuery sont des services distincts : Docker héberge Airbyte
localement, pas BigQuery. La configuration et les identifiants du projet
Google restent propres à chaque utilisateur et ne doivent pas être
commités.

## dbt Core et BigQuery

Le service `dbt` de [Docker Compose](infra/docker-compose.yml) est exécuté
à la demande ; il ne remplace ni ne démarre Airbyte. Le projet dbt est dans
[dbt/](dbt/) : les vues Silver ciblent le dataset configuré dans
`DBT_BIGQUERY_DATASET`, tandis que les données chargées par Airbyte restent
dans le dataset Bronze.

L'image locale installe dbt Core et l'adaptateur BigQuery avec `uv`, sans
installer dbt sur la machine. Leurs versions et dépendances sont verrouillées
dans [uv.lock](infra/dbt/uv.lock).

Si `infra/.env` n'existe pas, copier le modèle
[infra/.env.example](infra/.env.example) vers `infra/.env`. Indiquer dans ce
fichier **le chemin absolu** de la clé JSON du compte de service BigQuery
existant, conservée hors du dépôt. Ne pas copier le contenu de la clé dans
un fichier versionné, la partager, ni l'afficher dans les logs. La clé est
montée en lecture seule uniquement dans le conteneur dbt.

Renseigner `DBT_BIGQUERY_PROJECT`, `DBT_BIGQUERY_DATASET` et
`DBT_BIGQUERY_RAW_DATASET` dans `infra/.env` : ces valeurs sont obligatoires
et propres à chaque utilisateur. Le paramètre `DBT_BIGQUERY_LOCATION` est
également configurable. Adapter aussi
`DBT_UID` et `DBT_GID` aux résultats de `id -u` et `id -g` : ces identifiants
évitent que les fichiers générés par dbt appartiennent à root. Le fichier
`infra/.env` est ignoré par Git ; le modèle est destiné à être versionné.
Pour l'interpolation Compose, une variable déjà exportée dans le terminal
prend priorité sur le fichier.

Depuis la racine du dépôt :

```bash
./scripts/dbt-compose.sh build dbt
```

Le script [dbt-compose.sh](scripts/dbt-compose.sh) vérifie que `infra/.env`
existe avant d'exécuter Docker Compose. Il transmet les arguments à Compose
et fonctionne aussi depuis un autre répertoire. Une commande Compose directe
contourne cette vérification lors de la construction de l'image.

Après modification de [pyproject.toml](infra/dbt/pyproject.toml), mettre à
jour le verrou avec `uv lock --project infra/dbt`, puis reconstruire l'image.
La construction vérifie que le verrou correspond au manifeste.

```bash
./scripts/dbt-compose.sh run --rm dbt --version
./scripts/dbt-compose.sh run --rm dbt debug
```

`--version` vérifie l'installation ; `debug` teste aussi la connexion Google
et lance un petit job BigQuery. Vérifier les permissions du compte de service
et les limites Sandbox avant de l'exécuter. Ne pas activer la facturation.
Lors de la construction des modèles, dbt peut créer le dataset cible dans la
région configurée si le compte de service en a le droit ; sinon, le créer
manuellement. Aucune ressource BigQuery n'est créée à l'installation.

Après synchronisation Airbyte, construire les vues Silver et exécuter les
tests des sources et des modèles :

```bash
./scripts/dbt-compose.sh run --rm dbt build
```

Pour relancer les tests sans reconstruire les vues :

```bash
./scripts/dbt-compose.sh run --rm dbt test
```

Les tests SQL sont organisés dans [tests/bronze](dbt/tests/bronze/) et
[tests/silver](dbt/tests/silver/). Pour ne lancer que les fichiers SQL Bronze :

```bash
./scripts/dbt-compose.sh run --rm dbt test --select path:tests/bronze
```

La sélection par dossier n'inclut pas les tests déclarés dans les fichiers
YAML des sources et des modèles ; `dbt test` sans sélection les inclut.

Les tests vérifient notamment que la table éCO2mix n'est pas vide et que
l'instantané météo contient 720 heures UTC distinctes et des tableaux de
même longueur. Les mesures météo manquantes restent autorisées. Les tests
exécutent des requêtes BigQuery et consomment du quota.

Le dossier [dbt/models/silver](dbt/models/silver/) contient trois modèles :
éCO2mix dédupliqué sur les 30 derniers jours UTC complets, éCO2mix horaire
et météo horaire pour une maille proche de Lyon. Les vues restent séparées.
La vue éCO2mix horaire conserve les 720 heures : chaque moyenne est nulle si
les quatre quarts d'heure attendus ou les quatre valeurs de la mesure sont
absents. Les colonnes `nb_quarts_heure`, `nb_quarts_heure_valides` et
`nb_mesures_<mesure>` permettent de repérer ces cas. Le taux de CO₂ est une
moyenne temporelle, pas une intensité pondérée par la production.

La fenêtre éCO2mix évolue selon la date UTC courante ; la météo couvre les
30 jours complets précédant sa dernière synchronisation. Les deux fenêtres
peuvent donc différer si les synchronisations ne sont pas à jour.

Les modèles Silver sont matérialisés en vues. Le Sandbox impose une expiration
aux ressources : vérifier celle des vues créées dans BigQuery. Il interdit
notamment les opérations DML comme `MERGE` et `DELETE` : la compatibilité
des matérialisations et de leur SQL généré devra être vérifiée avant usage.
Les dossiers générés `dbt/target`, `dbt/logs` et `dbt/dbt_packages` ne sont
pas à commiter.

## Tests et intégration continue

Le [workflow GitHub Actions](.github/workflows/airbyte-tests.yml) exécute
les tests des connecteurs à chaque push et pull request, ainsi que sur
déclenchement manuel. Il utilise l'image Airbyte `7.28.2` épinglée et
simule les API sans accès réseau pendant les tests ; aucun secret Google
n'est nécessaire.

Pour lancer la même suite localement depuis la racine du dépôt :

```bash
docker run --rm --network none --entrypoint python \
  -v "$PWD:/workspace:ro" -w /workspace \
  airbyte/source-declarative-manifest:7.28.2@sha256:f30cf2745046c06dd1e903742d835d13faea085354690679d06cab083d5a63c7 \
  -m unittest discover -s tests -p 'test_*.py' -v
```

La CI ne teste ni les API réelles, ni l'interface Airbyte, ni l'écriture ou
les vues SQL dans BigQuery. Le téléchargement initial de l'image Docker
nécessite un accès réseau.
