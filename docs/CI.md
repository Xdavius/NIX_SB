# CI par branche et par canal GLF-OS

Chaque branche de version (main pour Rising actuellement) est traitée avec deux profils :

| Profil | Dépôt channels | Sorties internes NIX_SB |
| --- | --- | --- |
| `current` | `glf-os-channels` | `kernel`, `ci`, `checks.…packages` |
| `testing` | `testing-channels` | `testing-kernel`, `testing-ci`, `checks.…testing-packages` |

Chaque dépôt channels fournit son propre couple `nixpkgs` / `nixpkgs-unstable`.
Le socle noyau est le `nixpkgs` du profil. **Testing n’est pas l’entrée unstable
du canal current.** Les deux sources et leurs pins sont enregistrés séparément
dans un `flake.lock` temporaire ; aucun rafraîchissement implicite n’a lieu pendant un build.

Le workflow `secureboot-release.yml` exécute les deux profils via `channel.yml`.
Chaque profil vérifie et construit les variantes `default` et `latest`.
Le statut obligatoire `validate` exige la réussite des deux profils.
Sur une PR, la CI s'arrête aux contrôles sans compilation du noyau.

La signature exige une branche protégée autorisée dans l’environnement
`glf-signing-production` et `GLF_SIGNING_ENABLED=true`. Cette restriction vaut
pour les deux profils. Le job de publication a contents:write sans clé privée.
Le shim Rocky est conservé intact ; seuls noyau et systemd-boot sont signés GLF.

Le tag `secureboot-bundle-HASH_BRANCHE-COMMIT-HASH_CHANNELS` identifie une release
commune aux deux profils. Chaque descripteur indique son profil, sa variante, son
URL et ses hashes. Son manifeste indique le dépôt channels et les pins résolus.
La release est marquée « Latest » après l'upload complet des quatre archives et
de leurs métadonnées. Les descripteurs stables conservent leurs noms pour
`glf-update`. Les fichiers testing utilisent le suffixe `testing-default` ou
`testing-latest`.
Les artefacts Actions expirent après sept jours.

Apres chaque publication reussie, `ci/prune_releases.py` conserve au maximum
**7 releases Secure Boot publiees au total**, tous profils et branches confondus.
Le tri utilise la date de publication puis l’identifiant GitHub. La release du run
est toujours conservée. Les releases excédentaires, leurs fichiers et leurs
tags sont supprimes. Les brouillons et les releases dont le tag ne correspond
pas au format Secure Boot restent intacts. Une erreur API interrompt le nettoyage.
Les exécutions du workflow sur `main` sont sérialisées pour éviter des
nettoyages concurrents. Aucun nettoyage n'est lance si la publication echoue.

Un ancien descripteur peut donc devenir inutilisable pour un nouveau telechargement.
Les fichiers deja installes sur les postes ne sont pas supprimes par ce nettoyage.

## Channels mouvants, sans lock versionne

Le workflow `secureboot-release.yml` tourne chaque jour a **05:23 UTC** (06:23 en hiver,
07:23 en ete a Paris), sur push, sur PR et sur lancement manuel. Le cron devient
actif apres fusion sur la branche par defaut ; GitHub peut retarder son execution.

NIX_SB ne versionne plus `flake.lock`. Les branches `main` des deux channels GLF
sont les autorites sur les versions. Le job `resolve` genere un lock temporaire,
verifie les liens `follows` et transmet exactement ce lock aux jobs de validation,
construction et signature. Les commandes utilisent `path:$PWD` afin que Nix
inclue ce fichier ignore par Git. Aucun rafraichissement entre ces etapes.

L'identité d'une release comprend la branche, le commit NIX_SB et une empreinte
des révisions des deux channels et de leurs pins nixpkgs. Si cette release publique existe deja,
les controles sont executes mais le build, la signature et la publication sont
omis. Une erreur de l'API GitHub fait echouer le controle. Un changement du channel
peut donc produire une nouvelle release au meme commit NIX_SB, sans PR ni commit
automatique. Les definitions locales des pilotes restent maintenues dans le depot.

Le lock utilise est conserve dans chaque archive signee ; les quatre manifestes `build-*.json` tracent les
revisions. Pour reproduire une release, utiliser son commit NIX_SB et extraire
son `flake.lock` a la racine avant d'executer les commandes avec `path:$PWD`.
GLF-OS doit utiliser les memes revisions de channels pour consommer cette release.
La surveillance ne modifie aucun fichier GLF-OS.

Pour resoudre les channels manuellement puis lancer les controles :

```sh
nix flake update --flake "path:$PWD" --refresh
python3 ci/channels.py --profile current
python3 ci/channels.py --profile testing
GLF_CHANNEL=testing nix develop "path:$PWD#testing-ci" --no-update-lock-file --command bash ci/check.sh
```

`--glfos-lock /chemin/flake.lock` permet de comparer les revisions resolues a
celles du checkout GLF-OS correspondant. Les commandes sans rafraichissement
reutilisent le lock local ignore ; relancer la commande update pour suivre les
nouveautes des channels.


## Suivi du vrai dernier noyau

La variante publiée `latest` reste sur `linuxPackages_7_3`, à côté de
`default` (`linuxPackages_6_18`). `pkgs/kernel/kernel.json` déclare aussi
`upstream-latest = linuxPackages_latest` pour les tests uniquement.

`kernel-regressions.yml` résout les channels testing une fois, puis construit
`testing-upstream-latest-kernel` et `testing-upstream-latest-certificates`.
Ces sorties dépendent de tous les drivers du catalogue. `--keep-going` permet
de continuer les constructions indépendantes après un premier échec, et
`--print-build-logs` conserve les erreurs de compilation dans l'artefact
avec les versions noyau et NVIDIA (`kernel-version.txt` et `nvidia-version.txt`),
les pins channels et le lock résolu. Les deux versions sont affichées dans le
résumé Actions avant la compilation et restent consultables si elle échoue.

Exécution quotidienne à 05:53 UTC, manuelle, ou sur push main/PR touchant
les définitions concernées. Aucun secret de signature, aucune release.
Le job échoue visiblement en cas de régression, mais n'est pas une dépendance
du workflow de publication ni du contrôle obligatoire `validate`.
Il vérifie la compilation ; il ne valide pas le chargement sur matériel.


## Une release commune aux quatre archives

Le job `resolve` fournit le même lock aux quatre combinaisons. Chaque parcours
valide, construit, signe et prépare son archive. Le job `publish` utilise
`contents:write` et attend les quatre signatures. Il vérifie l'identité des builds,
les pins, les URLs et les hashes avant de créer le brouillon.

| Profil / noyau | Archive | Descripteur | Manifeste |
| --- | --- | --- | --- |
| Stable / default | `glf-secureboot-default.tar.gz` | `release-default.json` | `build-default.json` |
| Stable / latest | `glf-secureboot-latest.tar.gz` | `release-latest.json` | `build-latest.json` |
| Testing / default | `glf-secureboot-testing-default.tar.gz` | `release-testing-default.json` | `build-testing-default.json` |
| Testing / latest | `glf-secureboot-testing-latest.tar.gz` | `release-testing-latest.json` | `build-testing-latest.json` |

La release devient publique après les douze uploads. La détection refuse une
release publique incomplète. Les anciens formats de tags restent reconnus par
la rétention globale de sept releases.

## Sélection NVIDIA par variante

`default` et `latest` utilisent chacun leur entrée de `pkgs/drivers/nvidia/version.json`
(version et hashes choisis manuellement), toutes deux alignées sur NVIDIA 620.85.02 ;
`upstream-latest` utilise `kernelPackages.nvidiaPackages.latest` du channel
résolu. Le lock commun fixe aussi cette version NVIDIA : aucun téléchargement
d'un nouveau Nixpkgs n'est nécessaire entre validation, build et signature.
Les contrôles de chaque variante vérifient le choix du pilote et l'identité
entre `sb.nvidia.open` et les modules NVIDIA du catalogue approuvé.
`ci/build.sh` évalue la version de la sortie `nvidia` de la variante construite
pour renseigner le champ `nvidia` du manifeste, conservé après signature.
