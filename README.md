# Hadir — Suivi des présences par reconnaissance faciale

**Hadir** est un prototype web développé par cinq élèves ingénieurs de l’ENSA de Fès. L’étudiant se place devant une caméra, cligne des yeux et suit une consigne à l’écran. Si les contrôles réussissent et que le visage correspond à une identité inscrite, Hadir enregistre la présence dans Google Sheets.

[Parcours de scan](#parcours-de-scan) · [Architecture](#architecture) · [Installation](#installation) · [Évaluation](#évaluation) · [Équipe](#équipe)

![Accueil de Hadir](docs/images/accueil.webp)

## Parcours de scan

Ouvrir **Scan**, puis sélectionner **Lancer Scan**. Le flux vidéo affiche le cadre de détection et la progression des trois contrôles de vivacité.

| Étape | Ce que fait l’étudiant | Ce que vérifie Hadir |
|---|---|---|
| 1. Images | Garder le visage dans le cadre | Les variations entre plusieurs images successives |
| 2. Clignement | Cligner des yeux à la demande | La détection du clignement |
| 3. Défi | Suivre la flèche, par exemple en tournant la tête à gauche | La correspondance entre le mouvement et la consigne |

| Défi de vivacité | Confirmation du pointage |
|---|---|
| ![Consigne de tourner la tête](docs/images/defi.webp) | ![Contrôles réussis et présence enregistrée](docs/images/presence.webp) |

Le panneau **Attendance session** indique l’état de la caméra et le résultat du passage. **Attendance recorded** confirme le pointage et affiche le nom, la date et l’heure. Si le message **Face not recognized** apparaît, recentrer le visage et sélectionner **Try again**.

**Stop scan** interrompt la capture. **Reset** réinitialise l’état de la session pour permettre un nouveau passage. Pour compter les présences, vérifier les doublons par étudiant et par séance, surtout après une réinitialisation. Un identifiant de scan unique distingue les tentatives, y compris lorsqu’elles concernent le même étudiant.

## Architecture

OpenCV utilise la caméra de la machine qui exécute FastAPI. L’interface React reçoit le flux vidéo annoté au format MJPEG. Si le navigateur et le serveur tournent sur deux ordinateurs différents, c’est donc la caméra du serveur qui fournit les images.

```mermaid
flowchart TD
    subgraph E["Enrôlement hors ligne"]
        A["Photos des inscrits"] --> B["Contrôle qualité et recadrage MTCNN"]
        B --> C["FaceNet · 512 dimensions"]
        C --> D[("Références biométriques")]
    end
    subgraph S["Pointage en direct"]
        U["Interface React"] -->|Lancer le scan| F["FastAPI et OpenCV"]
        F -->|Flux MJPEG| U
        F --> L{"Trois contrôles réussis ?"}
        L -->|Non| X["Nouvelle tentative"]
        L -->|Oui| V["Extraction et comparaison du visage"]
        V --> T{"Distance minimale ≤ 0,34 ?"}
        T -->|Non| I["Visage inconnu"]
        T -->|Oui| P{"Déjà enregistré dans la session ?"}
        P -->|Oui| J["Présence déjà signalée"]
        P -->|Non| G[("Registre Google Sheets")]
    end
    D --> V
```

### Enrôlement et identification

1. **Préparer les références.** Contrôler le flou, l’exposition et les doublons. Réserver des images distinctes pour les tests. MTCNN localise le visage, qui est recadré et redimensionné à 160 × 160 pixels.
2. **Encoder le visage.** Le réseau préentraîné InceptionResnetV1 de FaceNet produit un vecteur de 512 valeurs, appelé *embedding*. L’enrôlement associe ces références à l’identifiant de l’étudiant.
3. **Identifier la personne.** Hadir compare le vecteur du scan aux références disponibles et retient la distance cosinus minimale. Une distance plus faible indique une plus grande ressemblance.

La distance vaut `1 − (A · B) / (‖A‖ × ‖B‖)`. Avec le seuil retenu de **0,34**, une distance de 0,21 satisfait le critère de proximité, tandis qu’une distance de 0,52 entraîne un rejet. Ces deux valeurs illustrent la règle de décision.

| Composant | Technologies |
|---|---|
| Interface web | React, TypeScript |
| API et diffusion vidéo | Python 3.11, FastAPI, Uvicorn, OpenCV |
| Analyse des visages | MediaPipe, PyTorch, facenet-pytorch, MTCNN, InceptionResnetV1 |
| Préparation et évaluation | NumPy, Pillow, pandas, Matplotlib |
| Registre de présence | Google Sheets API, google-auth |

## Installation

Prévoir Git, Python 3.11, Node.js avec npm, une webcam accessible au serveur et un compte de service Google autorisé à écrire dans le registre. Les commandes suivantes utilisent PowerShell.

```powershell
git clone https://github.com/achraf-0109/Hadir.git
Set-Location Hadir
```

### 1. Préparer le serveur

Depuis le dossier contenant le fichier `requirements.txt` du serveur, exécuter les commandes suivantes.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Avant de tester la reconnaissance, préparer les références faciales avec le processus d’enrôlement du projet. Les poids préentraînés de FaceNet permettent d’encoder un visage. Pour lui associer un nom, le serveur doit aussi avoir accès aux références des inscrits.

### 2. Configurer Google Sheets

1. Activer l’API Google Sheets dans le projet Google Cloud et créer un compte de service.
2. Pour le développement local, placer sa clé JSON dans `credentials/google-credentials.json` côté serveur.
3. Partager le classeur avec l’adresse `client_email` du compte de service en lui donnant le rôle **Éditeur**.
4. Créer un onglet nommé `Scans` et renseigner les colonnes A à F dans l’ordre ci-dessous.

| Scan ID | Session ID | Student ID | Student name | Status | Scanned at |
|---|---|---|---|---|---|
| demo-001 | 2026-12-15 | demo_01 | Étudiant démo | recorded | 2026-12-15T09:00:00 |

Cette ligne est fictive. Le registre contient les informations de pointage. Les images et vecteurs faciaux restent séparés du classeur.

Exemple de fichier `.env` à adapter aux noms de variables lus par le serveur.

```dotenv
GOOGLE_APPLICATION_CREDENTIALS=credentials/google-credentials.json
GOOGLE_SHEET_ID=remplacer_par_identifiant_du_classeur
```

L’identifiant du classeur se trouve entre `/d/` et `/edit` dans son URL. Dans `Scans!A:F`, le mot `Scans` désigne l’onglet. Le classeur lui-même peut s’appeler `Hadir`.

### 3. Démarrer l’application

Dans le dossier du serveur, si l’instance FastAPI s’appelle `app` dans `main.py`, utiliser la commande suivante. Adapter `main:app` au module et à l’objet du projet si nécessaire.

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --env-file .env --port 8000
```

L’option `--env-file` nécessite `python-dotenv`. Si cette dépendance manque, exécuter `.\.venv\Scripts\python.exe -m pip install python-dotenv`. Vérifier ensuite les routes exposées dans [la documentation FastAPI](http://127.0.0.1:8000/docs) si elle est activée.

Dans un second terminal, ouvrir le dossier de l’interface contenant `package.json`.

```powershell
npm install
npm run
```

La deuxième commande liste les scripts disponibles. Exécuter `npm start` si le projet déclare `start`, ou `npm run dev` s’il déclare `dev`. Ouvrir l’adresse indiquée par le terminal et vérifier que l’interface contacte le serveur sur le bon port.

### Vérifier le premier pointage

- Lancer le scan avec un étudiant inscrit et terminer les trois contrôles.
- Comparer le nom et l’heure affichés avec la nouvelle ligne de l’onglet `Scans`.
- Repasser sans réinitialiser la session et vérifier qu’aucune ligne supplémentaire n’est créée.
- Tester un volontaire non inscrit et vérifier qu’aucune présence ne lui est attribuée.

## Évaluation

Le prototype a été évalué avec un seuil de distance cosinus de **0,34**. Les essais hors ligne portent sur cinq identités inscrites. Les deux séries sont présentées séparément, car elles peuvent partager les mêmes observations.

| Série | Inscrits correctement identifiés | Tentatives d’inconnus acceptées à tort |
|---|---:|---:|
| Hors ligne · 28 essais d’inconnus simulés | 28 / 28 | 0 / 28 |
| Hors ligne · 97 essais d’inconnus simulés | 28 / 28 | 0 / 97 |
| Caméra · 20 tentatives | 10 / 10 | 0 / 10 |

Sur les dix tentatives d’inconnus devant la caméra, huit ont produit le résultat « inconnu » et deux ont été bloquées par le contrôle de vivacité. Les dix essais légitimes concernent **un seul étudiant**. Ces mesures décrivent le prototype dans les conditions testées.

<details>
<summary>Comment interpréter les métriques et le seuil ?</summary>

- Le **FAR** mesure la proportion de tentatives d’inconnus acceptées. Le **FRR** mesure la proportion de tentatives d’inscrits rejetées. Les deux taux observés sont nuls au seuil retenu sur les séries présentées.
- La **courbe ROC** représente le taux d’acceptation des inscrits (1 − FRR) en fonction du FAR. L’**AUC** résume la capacité de séparation sur l’ensemble des seuils.
- L’**EER** correspond au taux auquel FAR et FRR sont égaux. La courbe exploratoire montre une zone où les deux taux semblent nuls, approximativement entre 0,28 et 0,49. Plusieurs seuils y donnent la même décision.
- La **matrice de confusion** vérifie aussi les identités attribuées. Accepter un étudiant sous le nom d’un autre reste une erreur, même si le système a bien détecté qu’il était inscrit.

</details>

<details>
<summary>Voir les courbes et les matrices de confusion</summary>

![Taux de fausse acceptation et de faux rejet selon le seuil](docs/images/seuil.webp)

| Essais simulés | Essais devant la caméra |
|---|---|
| ![Matrice sur les 97 essais d’inconnus simulés et les 28 essais d’inscrits](docs/images/simulation.webp) | ![Matrice des 20 essais en direct](docs/images/camera.webp) |

</details>

## Dépannage

| Symptôme | Vérification |
|---|---|
| Caméra indisponible | Fermer les autres applications qui utilisent la webcam et vérifier son accès sur la machine du serveur. |
| Erreur de chargement des identifiants Google | Vérifier que le chemin JSON existe depuis le dossier où Uvicorn a été lancé et que le serveur charge le fichier `.env`. |
| Erreur Google Sheets 403 | Vérifier l’activation de l’API et les droits d’écriture du compte de service sur le classeur. |
| `Unable to parse range: Scans!A:F` | Vérifier le nom exact de l’onglet et l’identifiant du classeur. |
| Étudiant déjà présent | Vérifier la séance active avant de sélectionner **Reset**. Une réinitialisation peut autoriser un nouveau pointage. |

## Protection des données

Conserver la clé Google côté serveur. Exclure du dépôt les secrets, photos d’enrôlement, vecteurs biométriques et exports de présence. Adapter ces exemples de règles aux chemins du projet.

```gitignore
.env
.env.*
!.env.example
credentials/
dataset/
embeddings/
.venv/
node_modules/
__pycache__/
```

Avant une publication, vérifier également les fichiers déjà suivis par Git. Restreindre l’accès au registre, informer les participants, fixer une durée de conservation et prévoir une procédure de pointage manuel en cas de refus ou d’erreur.

## Équipe

| Membre | Contribution |
|---|---|
| Achraf Hendkias | Pilotage du projet, coordination et intégration |
| M'hammad Abdelkrimi | Configuration du modèle et enrôlement |
| Abdallah El Ghennami | Préparation et contrôle de qualité des images |
| Mohammed Amine Outaleb | Évaluation et calibration du seuil |
| Mohamed El Mazyouni | Développement de l’interface Web |

## Perspectives

La prochaine campagne de tests devra inclure davantage d’étudiants, de nouvelles personnes non inscrites et plusieurs conditions d’éclairage. Elle permettra de mesurer le temps complet d’un passage, contrôles de vivacité compris. Une autre piste consiste à comparer l’exécution locale sur Raspberry Pi 5 et NVIDIA Jetson Orin Nano, avec synchronisation différée du registre en cas de coupure réseau.
