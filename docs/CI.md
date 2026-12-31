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
Sur une PR, les quatre combinaisons profil/variante passent les contrôles légers,
sans compilation du noyau. Les builds complets restent exécutés au push de la
branche si une nouvelle release est nécessaire. La signature et la publication
restent désactivées sur les PR.

La signature exige une branche protégée autorisée dans l’environnement
`glf-signing-production` et `GLF_SIGNING_ENABLED=true`. Cette restriction vaut
pour les deux profils. Le job de publication a contents:write sans clé privée.
Le shim Rocky est conservé intact ; noyau, systemd-boot et rEFInd sont signés GLF.

Le tag `secureboot-bundle-HASH_BRANCHE-COMMIT-HASH_ARCHIVES` identifie une release
commune aux deux profils. Le commit du tag identifie la tentative de publication ;
chaque archive conserve son propre commit de construction. L’empreinte porte sur
les commits, channels et hashes des quatre archives effectivement publiées.
Chaque descripteur indique son profil, sa variante, son URL et ses hashes. Son manifeste indique le dépôt channels et les pins résolus.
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

Le candidat CI comprend le commit NIX_SB et les révisions résolues des deux
channels. `publication.json` enregistre ce candidat et l’état de chaque variante.
Si la dernière publication correspond au candidat et que ses quatre variantes
ont été actualisées, les contrôles sont exécutés mais les builds, signatures et
publication sont omis. Une publication partielle est toujours réessayée : la
présence de l’ancienne archive ne doit pas masquer l’échec de son remplacement. Une erreur de l'API GitHub fait echouer le controle. Un changement du channel
peut donc produire une nouvelle release au meme commit NIX_SB, sans PR ni commit
automatique. Les definitions locales des pilotes restent maintenues dans le depot.

Le lock utilise est conserve dans chaque archive signee ; les quatre manifestes `build-*.json` tracent les
revisions. Pour reproduire une release, utiliser son commit NIX_SB et extraire
son `flake.lock` a la racine avant d'executer les commandes avec `path:$PWD`.
GLF-OS utilise les sources et pins propres à chaque archive, même lorsqu’une
variante conservée provient d’une publication antérieure.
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

`current/default` et `current/latest` utilisent la famille Linux 7.3.
`testing/default` utilise aussi Linux 7.3, tandis que `testing/latest` suit
`linuxPackages_latest`. Les quatre builds alimentent la release commune.

Le workflow de diagnostic `kernel-regressions.yml` construit aussi
`testing-latest-kernel` et `testing-latest-certificates`. Il conserve les
logs, les versions Linux et NVIDIA et le lock résolu. Il tourne chaque jour
à 05:53 UTC, sur demande et lors des changements concernés. Ce parcours de diagnostic est consacré à la compilation.

## Une release commune aux quatre archives

Le job `resolve` fournit le même lock aux quatre combinaisons. Chaque parcours
valide, construit, signe et prépare son archive. Le job `publish` utilise
`contents:write` et attend la fin des quatre parcours, y compris leurs échecs.
Il assemble les sorties signées réussies et reprend dans la précédente Latest
les variantes sans nouvel artefact signé. Chaque reprise recopie l’archive et
son manifeste sans les modifier ; seul le descripteur externe est réadressé
vers la nouvelle release. Le marqueur `bundleVersion = 3` autorise des commits
et des pins différents entre variantes, tout en conservant le descripteur v2
consommé par NIX_SB. L’empreinte du tag couvre ces quatre identités complètes.
Tous les hashes et couples descripteur/manifeste sont vérifiés avant publication.

| Profil / noyau | Archive | Descripteur | Manifeste |
| --- | --- | --- | --- |
| Stable / default | `glf-secureboot-default.tar.gz` | `release-default.json` | `build-default.json` |
| Stable / latest | `glf-secureboot-latest.tar.gz` | `release-latest.json` | `build-latest.json` |
| Testing / default | `glf-secureboot-testing-default.tar.gz` | `release-testing-default.json` | `build-testing-default.json` |
| Testing / latest | `glf-secureboot-testing-latest.tar.gz` | `release-testing-latest.json` | `build-testing-latest.json` |

La release devient publique après les douze uploads et celui de `publication.json`.
Ce dernier et les notes de release distinguent les archives actualisées et
conservées, avec leurs commits. Le résumé du job reprend ce tableau. Une variante
en échec reste rouge et le statut global obligatoire `validate` reste en échec,
même si `publish` réussit. Les protections de branche et conditions de signature
restent exigées.

Sans aucune nouvelle sortie signée, Latest ne change pas. Une première publication
exige quatre variantes réussies. Un téléchargement précédent impossible, un
artefact frais incomplet ou corrompu, un mauvais profil ou de mauvais pins font
échouer l’assemblage ; ils ne sont pas remplacés silencieusement. Réessayer une
composition déjà publiée ne la modifie pas. Les archives conservées sont hébergées
dans la nouvelle release : la rétention des anciennes releases ne les casse pas.
La détection refuse une release publique incomplète. Les anciens formats de tags restent reconnus par
la rétention globale de sept releases.

## Sélection NVIDIA par canal et variante

`current/default`, `current/latest` et `testing/default` épinglent NVIDIA
620.85.02. `testing/latest` suit `kernelPackages.nvidiaPackages.latest` du
nixpkgs testing. Les contrôles vérifient que `sb.nvidia.open` correspond aux
modules du catalogue approuvé. Le manifeste conserve la famille de noyau
sélectionnée et la version NVIDIA évaluée.
